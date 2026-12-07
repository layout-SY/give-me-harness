"""작업 범위별 승인·탐색 근거와 구현 gate."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import sys
import time
import unicodedata
from pathlib import Path
from types import ModuleType
from typing import Any


_loader_path = Path(__file__).resolve().with_name("runtime_loader.py")
_loader = ModuleType("asan_runtime_loader")
_loader.__file__ = str(_loader_path)
exec(compile(_loader_path.read_bytes(), str(_loader_path), "exec"), _loader.__dict__)
load_runtime_module = _loader.load

_runtime_config = load_runtime_module("runtime_config")
APPROVAL_WORD_PATTERN = _runtime_config.APPROVAL_WORD_PATTERN
ARTIFACT_SESSIONS_PREFIXES = _runtime_config.ARTIFACT_SESSIONS_PREFIXES
COMMAND_APPROVAL_PHRASE = _runtime_config.COMMAND_APPROVAL_PHRASE
CONTRACT_SHA256_PATTERN = _runtime_config.CONTRACT_SHA256_PATTERN
DENIAL_WORD_PATTERN = _runtime_config.DENIAL_WORD_PATTERN
EMBEDDED_IMPLEMENTATION_APPROVAL_PHRASES = _runtime_config.EMBEDDED_IMPLEMENTATION_APPROVAL_PHRASES
IMPLEMENTATION_APPROVAL_PHRASES = _runtime_config.IMPLEMENTATION_APPROVAL_PHRASES
INJECT_ROLE_ENV = _runtime_config.INJECT_ROLE_ENV
READ_EVIDENCE_TOOLS = _runtime_config.READ_EVIDENCE_TOOLS
SHELL_TOOLS = _runtime_config.SHELL_TOOLS
STRUCTURED_MUTATION_TOOLS = _runtime_config.STRUCTURED_MUTATION_TOOLS
branch_guard = _runtime_config.branch_guard
event_protocol = _runtime_config.event_protocol
load_json_state = _runtime_config.load_json_state
write_json_state = _runtime_config.write_json_state

_artifact_policy = load_runtime_module("artifact_policy")
active_assignment_branch = _artifact_policy.active_assignment_branch
transient_state_path = _artifact_policy.transient_state_path

_tool_paths = load_runtime_module("tool_paths")
branch_workflow_option = _tool_paths.branch_workflow_option
git_command_mutates = _tool_paths.git_command_mutates
has_non_redirect_shell_mutation = _tool_paths.has_non_redirect_shell_mutation
injected_policy_roots = _tool_paths.injected_policy_roots
normalized_tool_name = _tool_paths.normalized_tool_name
patch_targets = _tool_paths.patch_targets
protected_operation_categories = _tool_paths.protected_operation_categories
relative_target = _tool_paths.relative_target
repository_target = _tool_paths.repository_target
resolved_shell_target = _tool_paths.resolved_shell_target
shell_redirect_targets = _tool_paths.shell_redirect_targets
structured_targets = _tool_paths.structured_targets
shell_working_directory = _tool_paths.shell_working_directory
target_in_injected_policy = _tool_paths.target_in_injected_policy
trusted_branch_workflow_action = _tool_paths.trusted_branch_workflow_action
trusted_branch_workflow_arguments = _tool_paths.trusted_branch_workflow_arguments

def approval_state_path(event: dict[str, Any], root: Path, host: str) -> Path | None:
    return transient_state_path(event, root, host, "command-approvals")


def harness_state_path(event: dict[str, Any], root: Path, host: str) -> Path | None:
    return transient_state_path(event, root, host, "harness-state-v3")


PREPARATION_FLAGS = ("skill_confirmed", "exploration_completed", "ui_exploration_completed")


def preparation_path(event: dict[str, Any], root: Path, host: str) -> Path | None:
    key = hashlib.sha256(str(root.resolve()).encode()).hexdigest()
    return transient_state_path(event, root, host, "readiness-worktree-" + key)


def load_preparation(event: dict[str, Any], root: Path, host: str) -> dict[str, Any]:
    scope = {"worktree": str(root.resolve()), "branch": branch_guard.current_branch(root),
             "head": branch_guard.head(root), "role": os.environ.get(INJECT_ROLE_ENV, "")}
    record = load_json_state(preparation_path(event, root, host))
    return record if record.get("scope") == scope else {"scope": scope}


def record_preparation(event: dict[str, Any], root: Path, host: str) -> None:
    """승인과 별도로 실제 탐색 위치를 기록한다. 다른 worktree 읽기는 참조다."""
    cwd = shell_working_directory(Path(str(event.get("cwd") or root)), event.get("tool_input") or {})
    context = repository_target(root, str(cwd))
    execution_root = context[0] if context else root
    reads = evidence_reads(event, cwd, root)
    locations = {execution_root}
    for location, target, _ in reads:
        locations.add(location)
        candidate = repository_target(root, str(target))
        if candidate:
            locations.add(candidate[0])
    skill_call = normalized_tool_name(event) == "skill" and is_skill_evidence(event, execution_root)
    for location in locations:
        record = load_preparation(event, location, host)
        call = event_protocol.tool_call_id(event)
        if call and call in record.get("processed_calls", []):
            continue
        if skill_call and location == execution_root or any(
                place == location and skill_read and is_skill_document(target, location) for place, target, skill_read in reads):
            record["skill_confirmed"] = True
        if normalized_tool_name(event) in READ_EVIDENCE_TOOLS | SHELL_TOOLS:
            for place, target, _ in reads:
                candidate = repository_target(root, str(target))
                relative = candidate[1] if candidate and candidate[0] == location else ""
                if relative == "src" or relative.startswith("src/"):
                    record["exploration_completed"] = True
                if relative == "src/shared/ui" or relative.startswith("src/shared/ui/"):
                    record["ui_exploration_completed"] = True
                if location == place and target_in_injected_policy(target) and "reference/" in target.as_posix():
                    record["exploration_completed"] = True
                    if "reference/components" in target.as_posix():
                        record["ui_exploration_completed"] = True
        if call:
            record["processed_calls"] = (record.get("processed_calls", []) + [call])[-256:]
        write_json_state(preparation_path(event, location, host), record)


def load_approval_state(path: Path | None) -> dict[str, Any]:
    # Command approval is consumed or revoked by events, never by elapsed time.
    return load_json_state(path)


def write_approval_state(path: Path | None, state: dict[str, Any]) -> None:
    write_json_state(path, state)


def normalize_prompt(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    normalized = re.sub(r"[.,!?。！？]+", " ", normalized)
    return " ".join(normalized.split())


def prompt_contract_sha256(text: str) -> str:
    matches = tuple(dict.fromkeys(match.casefold() for match in CONTRACT_SHA256_PATTERN.findall(text)))
    if len(matches) != 1 or DENIAL_WORD_PATTERN.search(text):
        return ""
    return matches[0] if APPROVAL_WORD_PATTERN.search(text) else ""


def is_implementation_approval(text: str) -> bool:
    normalized = normalize_prompt(text)
    if DENIAL_WORD_PATTERN.search(normalized):
        return False
    if normalized in IMPLEMENTATION_APPROVAL_PHRASES:
        return True
    padded = f" {normalized} "
    return any(f" {phrase} " in padded for phrase in EMBEDDED_IMPLEMENTATION_APPROVAL_PHRASES)


def event_output_text(event: dict[str, Any]) -> str:
    values: list[str] = []
    for key in ("tool_output", "tool_response", "result", "output", "stdout"):
        value = event.get(key)
        if isinstance(value, str):
            values.append(value)
        elif isinstance(value, dict):
            values.extend(item for item in value.values() if isinstance(item, str))
    return "\n".join(values)


def resolved_evidence_targets(
    event: dict[str, Any],
    root: Path,
) -> tuple[Path, ...]:
    raw_input = event.get("tool_input")
    tool_input = raw_input if isinstance(raw_input, dict) else {}
    targets: list[Path] = []
    execution_root = shell_working_directory(root, tool_input)
    for raw_path in structured_targets(tool_input):
        candidate = Path(raw_path).expanduser()
        try:
            target = (candidate if candidate.is_absolute() else execution_root / candidate).resolve()
        except (OSError, RuntimeError):
            continue
        targets.append(target)
    if normalized_tool_name(event) in SHELL_TOOLS:
        command_value = tool_input.get("command")
        command = command_value if isinstance(command_value, str) else ""
        try:
            tokens = shlex.split(command, posix=True)
        except ValueError:
            tokens = []
        if not tokens or Path(tokens[0]).name not in EVIDENCE_COMMANDS or any(token in {";", "&&", "||", "|"} for token in tokens):
            return tuple(targets)
        targets.extend(word_targets(tokens, execution_root))
    return tuple(dict.fromkeys(targets))


EVIDENCE_COMMANDS = frozenset({"cat", "sed", "head", "tail", "rg", "grep", "ls", "find"})
SKILL_READ_COMMANDS = frozenset({"cat", "sed", "head", "tail"})


def chained_reads(command: str, cwd: Path) -> tuple[tuple[Path, tuple[str, ...]], ...]:
    """`cd <worktree> && cat <파일>`처럼 &&로만 이은 명령의 구간별 실행 위치.

    &&로만 이어야 종료 코드 하나로 모든 구간의 성공이 확인된다. `;`·`|`·`||`·개행·백그라운드가
    섞이면 앞 구간이 실패해도 성공으로 보일 수 있어 근거로 쓰지 않는다.
    """
    try:
        lexer = shlex.shlex(command.strip(), posix=True, punctuation_chars=";&|()<>\n")
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        lexer.commenters = ""
        separators = {word for word in lexer if word and all(char in ";&|()<>\n" for char in word)}
    except ValueError:
        return ()
    return branch_guard.shell_command_contexts(command, cwd) or () if separators == {"&&"} else ()


def evidence_reads(event: dict[str, Any], cwd: Path, root: Path) -> list[tuple[Path, Path, bool]]:
    """(읽은 순간의 작업 위치가 속한 worktree, 읽은 파일, 스킬 읽기로 인정하는 도구인지)."""
    def worktree(location: Path) -> Path:
        context = repository_target(root, str(location))
        return context[0] if context else root

    raw_input = event.get("tool_input")
    tool_input = raw_input if isinstance(raw_input, dict) else {}
    command = str(tool_input.get("command") or "")
    shell = normalized_tool_name(event) in SHELL_TOOLS
    chained = chained_reads(command, cwd) if shell else ()
    if not chained:
        reader = normalized_tool_name(event) in READ_EVIDENCE_TOOLS
        if shell:
            try:
                tokens = shlex.split(command)
            except ValueError:
                tokens = []
            reader = bool(tokens) and Path(tokens[0]).name in SKILL_READ_COMMANDS
        return [(worktree(cwd), target, reader) for target in resolved_evidence_targets(event, cwd)]
    reads = []
    for location, words in chained:
        executable = Path(words[0]).name
        if executable in EVIDENCE_COMMANDS:
            reads.extend((worktree(location), target, executable in SKILL_READ_COMMANDS)
                         for target in word_targets(words, location))
    return reads


def word_targets(words, location: Path) -> list[Path]:
    targets = []
    for word in words:
        if word.startswith("-") or not ("/" in word or word in {"src", ".agents", ".agent-policy"}):
            continue
        candidate = Path(word).expanduser()
        try:
            targets.append((candidate if candidate.is_absolute() else location / candidate).resolve())
        except (OSError, RuntimeError):
            continue
    return targets


def is_skill_document(target: Path, root: Path) -> bool:
    if target.name != "SKILL.md":
        return False
    allowed_roots = (
        root / ".agent-policy/common/skills",
        root / ".agents/skills",
        root / ".claude/skills",
        root / ".codex/skills",
        root / ".opencode/skills",
        *injected_policy_roots(),
    )
    return any(target == allowed.resolve() or target.is_relative_to(allowed.resolve()) for allowed in allowed_roots)


def is_skill_evidence(event: dict[str, Any], root: Path) -> bool:
    tool_name = normalized_tool_name(event)
    raw_input = event.get("tool_input")
    tool_input = raw_input if isinstance(raw_input, dict) else {}
    if tool_name == "skill":
        skill = tool_input.get("skill") or tool_input.get("name")
        return isinstance(skill, str) and bool(skill.strip())
    if tool_name not in READ_EVIDENCE_TOOLS | SHELL_TOOLS:
        return False
    if tool_name in SHELL_TOOLS:
        tokens = shlex.split(str(tool_input.get("command") or ""))
        if not tokens or Path(tokens[0]).name not in SKILL_READ_COMMANDS:
            return False
    return any(is_skill_document(target, root) for target in resolved_evidence_targets(event, root))


def is_exploration_evidence(event: dict[str, Any], root: Path) -> bool:
    tool_name = normalized_tool_name(event)
    if tool_name not in READ_EVIDENCE_TOOLS | SHELL_TOOLS:
        return False
    for target in resolved_evidence_targets(event, root):
        try:
            context = repository_target(root, str(target))
            relative = context[1] if context else target.relative_to(root.resolve()).as_posix()
        except ValueError:
            relative = ""
        if relative == "src" or relative.startswith("src/"):
            return True
        if "reference/" in target.as_posix():
            return True
    return False


def is_ui_exploration_evidence(event: dict[str, Any], root: Path) -> bool:
    tool_name = normalized_tool_name(event)
    if tool_name not in READ_EVIDENCE_TOOLS | SHELL_TOOLS:
        return False
    for target in resolved_evidence_targets(event, root):
        try:
            context = repository_target(root, str(target))
            relative = context[1] if context else target.relative_to(root.resolve()).as_posix()
        except ValueError:
            relative = ""
        if relative == "src/shared/ui" or relative.startswith("src/shared/ui/"):
            return True
        if "reference/components" in target.as_posix():
            return True
    return False


def task_context(event: dict[str, Any], root: Path, host: str) -> dict[str, Any]:
    """아직 쓰지 않은 기존 task도 식별하되 종료된 branch의 문맥은 제외한다."""
    if branch_guard.SHARED_GIT_ACCESS:
        return {"task": os.environ.get("ASAN_AGENT_POLICY_TASK", ""),
                "branch": branch_guard.current_branch(root), "task_values": {}, "values": {}}
    binding = _artifact_policy.session_binding_record(event, root, host)
    task = active_assignment_branch(event, root, host)
    if binding.get("_action") == "create":
        # 생성 예약은 아직 branch 계약이 아니다. 생성 전 승인의 범위는 확정된
        # 초점에 두고, 성공 PostTool 이후 처음 생성된 task에 연결한다.
        binding = load_json_state(_artifact_policy.session_binding_path(event, root, host))
    focus = binding.get("branch") or branch_guard.current_branch(root)

    def active_values(branch: str) -> dict[str, Any]:
        values = branch_guard.metadata(root, branch) if branch else {}
        if values.get("contract-version") != branch_guard.CONTRACT_VERSION or values.get("state") == "CLOSED":
            return {}
        return values

    focus_values = active_values(focus)
    task_values = active_values(task)
    if not task_values:
        task = focus if focus_values else ""
        task_values = focus_values
    return {"task": task, "branch": focus if focus_values else "",
            "task_values": task_values, "values": focus_values}


def requires_ui_exploration(event: dict[str, Any], root: Path, host: str) -> bool:
    if os.environ.get(INJECT_ROLE_ENV, "").strip().casefold() == "ui":
        return True
    if branch_guard.SHARED_GIT_ACCESS:
        return False
    tool_input = event.get("tool_input") or {}
    command = str(tool_input.get("command") or "")
    if trusted_branch_workflow_action(command, root) == "create":
        arguments = trusted_branch_workflow_arguments(command, root)
        contract = _tool_paths.branch_workflow_contract(event, root, arguments)
        if branch_guard.contract_sha256(contract) == branch_workflow_option(arguments, "--proposal-sha256"):
            return "ui" in contract.get("roles", [])
    return "ui" in task_context(event, root, host)["values"].get("roles", ())


PLAN_START, PLAN_END = "<!-- asan-plan:approval:start:v1 -->", "<!-- asan-plan:approval:end:v1 -->"


def plan_fingerprint(plan: Path | None) -> tuple[str, str]:
    if plan is None or not plan.is_file() or plan.is_symlink():
        return "", "현재 세션의 plan.md 작성"
    return content_fingerprint(plan.read_bytes())


def content_fingerprint(data: bytes) -> tuple[str, str]:
    start, end = PLAN_START, PLAN_END
    content = data.decode("utf-8")
    if "asan-plan:approval:" in content:
        lines = content.splitlines()
        if (lines.count(start) != 1 or lines.count(end) != 1
                or content.count("asan-plan:approval:") != 2 or lines.index(start) >= lines.index(end)):
            return "", "plan.md 승인 영역의 시작·종료 표식을 각각 한 줄에 한 번씩 작성"
        selected = "\n".join(line.rstrip() for line in lines[lines.index(start) + 1:lines.index(end)]).strip()
        if not selected:
            return "", "plan.md 승인 영역의 목표·범위·계약·검증 기준 작성"
        return hashlib.sha256(("asan-plan-approval-v1\n" + selected).encode("utf-8")).hexdigest(), ""
    # 기존 계획은 기존 승인과 호환되는 전체 파일 비교를 유지한다.
    return (hashlib.sha256(data).hexdigest(), "") if content.strip() else ("", "현재 세션의 plan.md 작성")


def board_tasks(root: Path, approvals: dict[str, str]) -> list[dict[str, Any]]:
    """이 worktree의 source 변경을 관장하는 현황판 작업. 없으면 세션 계획을 쓴다.

    후보가 둘 이상이면 현재 세션이 승인한 작업이 하나일 때만 그 작업으로 좁힌다. 좁히지 못하면 후보를 그대로 돌려준다.
    후보가 하나면 다른 세션의 작업이어도 빼지 않는다. 그 작업 공간의 변경에는 그 작업의 승인이 필요하다.
    """
    try:
        if not load_runtime_module("pipeline").active():
            return []
        found = load_runtime_module("work_board").tasks_for(root, root)
    except Exception:
        return []
    if len(found) > 1:
        approved = [task for task in found if approvals.get(task["id"])
                    and approvals[task["id"]] == plan_fingerprint(Path(task["plan"]))[0]]
        # 승인한 계획이 바뀐 작업도 이 세션의 작업이다. 재승인을 안내할 수 있게 그 작업으로 판정한다.
        known = approved or [task for task in found if task["id"] in approvals]
        if len(known) == 1:
            return known
    return found


def event_board_tasks(event: dict[str, Any], root: Path, host: str) -> list[dict[str, Any]]:
    return board_tasks(root, load_json_state(harness_state_path(event, root, host)).get("task_approvals", {}))


def ambiguous_tasks_message(root: Path, tasks: list[dict[str, Any]]) -> str:
    names = ", ".join(task["id"] for task in tasks)
    return (f"이 worktree({root.resolve()})를 작업 위치로 쓰는 열린 작업이 둘 이상이라 어느 계획으로 판정할지 정할 수 없습니다: {names}. "
            "이 세션이 맡은 작업 하나만 `<작업 ID> 진행`으로 승인받으세요. 여럿을 승인했다면 끝난 작업을 board-set으로 닫거나, "
            "작업마다 worktree를 나누거나, `<작업 ID> 구현 승인 취소`로 하나만 남기세요. 세션 계획의 승인으로 대신하지 않습니다.")


def task_scope(event: dict[str, Any], root: Path, host: str) -> dict[str, Any]:
    found = event_board_tasks(event, root, host)
    if not found:
        return {}
    if len(found) > 1:
        return {"task_ambiguous": ambiguous_tasks_message(root, found)}
    task = found[0]
    digest, error = plan_fingerprint(Path(task["plan"]))
    return {"board_task": task["id"], "task_plan": digest,
            "task_plan_error": f"작업 {task['id']}: {error}" if error else ""}


def task_approved(state: dict[str, Any]) -> bool | None:
    """작업 계획은 그 작업 ID를 지정한 승인만 인정한다. 같은 계획 문서의 세션 승인은 동일 승인이다."""
    scope = state["assignment_scope"]
    task, digest = scope.get("board_task"), scope.get("task_plan")
    if not task:
        return None
    return bool(digest) and (state.get("task_approvals", {}).get(task) == digest
                             or state.get("implementation_approved") is True and scope.get("plan") == digest)


TASK_CANCEL_PHRASES = frozenset({"구현 승인 취소", "구현 중단", "cancel implementation"})


def plan_edit_phrase() -> str:
    try:
        return load_runtime_module("pipeline").PLAN_EDIT_PHRASE
    except Exception:
        return ""


def proposed_content(event: dict[str, Any], current: str) -> str | None:
    """구조화된 쓰기가 성공했을 때의 내용. 계산할 수 없으면 None이다."""
    tool, data = normalized_tool_name(event), event.get("tool_input") or {}
    if tool == "write":
        value = data.get("content")
        return value if isinstance(value, str) else None
    edits = [data] if tool == "edit" else data.get("edits") if tool == "multiedit" else None
    if not isinstance(edits, list):
        return None
    content = current
    for item in edits:
        old, new = (item or {}).get("old_string"), (item or {}).get("new_string")
        if not isinstance(old, str) or not isinstance(new, str) or not old or old not in content:
            return None  # 도구가 스스로 실패한다.
        content = content.replace(old, new) if item.get("replace_all") else content.replace(old, new, 1)
    return content


def plan_lock_denial(event: dict[str, Any], root: Path, host: str, target: Path) -> str | None:
    """이 세션이 승인한 계획의 승인 영역은 사용자가 수정을 허락한 뒤에만 바뀐다.

    승인 해시는 내용에 묶이므로 Write든 Edit든 승인 영역이 바뀌면 승인이 무효가 된다. 그 전에 막아
    하위 에이전트가 줄줄이 막히지 않게 한다. 표식이 없는 이전 계획과 계산할 수 없는 patch는 대상이 아니다.
    """
    try:
        if not load_runtime_module("pipeline").active() or target.name != "plan.md":
            return None
        if not target.is_file() or target.is_symlink():
            return None
        current = target.read_bytes()
        digest, _ = content_fingerprint(current)
        if not digest or b"asan-plan:approval:" not in current:
            return None
        harness = load_json_state(harness_state_path(event, root, host))
        key = next((task["id"] for task in load_runtime_module("work_board").open_tasks(root)
                    if task["plan"] and Path(task["plan"]).resolve() == target.resolve()
                    and harness.get("task_approvals", {}).get(task["id"]) == digest), None)
        scope = harness.get("implementation_scope") or {}
        if key is None and harness.get("implementation_approved") is True and scope.get("plan") == digest \
                and scope.get("plan_path") and Path(scope["plan_path"]).resolve() == target.resolve():
            key = "session"
        if key is None or (harness.get("plan_edit") or {}).get(key):
            return None
        proposed = proposed_content(event, current.decode("utf-8"))
        if proposed is None or content_fingerprint(proposed.encode("utf-8"))[0] == digest:
            return None
    except (OSError, UnicodeDecodeError):
        return None
    phrase = plan_edit_phrase()
    unlock, approve = (f"`{phrase}`", "`진행`") if key == "session" else (f"`{key} {phrase}`", f"`{key} 진행`")
    return (f"승인된 계획의 승인 영역은 바꾸지 않습니다({target}). 진행 상황은 같은 폴더의 `progress.md`에 덧붙이세요. "
            f"계획을 바꿔야 하면 수정안을 사용자에게 보여 주고, 사용자가 {unlock}을 입력한 뒤 고친 다음 {approve}으로 다시 승인받습니다. "
            "하위 에이전트는 수정안을 부모에게 반환합니다.")


TASK_LIST_MARKER = re.compile(r"^\s*[-*•]\s*")


def task_line(line: str, names: list[tuple[str, dict[str, Any]]]) -> tuple[list[dict[str, Any]], str]:
    rest, found = normalize_prompt(TASK_LIST_MARKER.sub("", line)).removeprefix("작업 "), []
    while True:
        match = next(((name, task) for name, task in names
                      if name and task not in found and (rest == name or rest.startswith(name + " "))), None)
        if match is None:
            break
        found.append(match[1])
        rest = rest[len(match[0]):].strip()
    if not found:
        return [], ""
    if rest in TASK_CANCEL_PHRASES:
        return found, "cancel"
    if plan_edit_phrase() and rest == normalize_prompt(plan_edit_phrase()):
        return found, "edit"
    if rest in IMPLEMENTATION_APPROVAL_PHRASES:
        return found, "approve"
    return [], ""


def task_prompt(prompt: str, root: Path) -> tuple[list[dict[str, Any]], str]:
    """`<작업 ID> [<작업 ID> ...] 진행` 형식만 작업 승인으로 읽는다. 여러 줄이면 줄마다 이 형식이어야 한다."""
    try:
        tasks = load_runtime_module("work_board").open_tasks(root) if load_runtime_module("pipeline").active() else []
    except Exception:
        return [], ""
    names = sorted(((normalize_prompt(task["id"]), task) for task in tasks), key=lambda item: -len(item[0]))
    found, actions = [], set()
    # 한 줄이라도 형식이 아니거나 승인·취소가 섞이면 어떤 작업도 바꾸지 않는다.
    for line in [line for line in prompt.splitlines() if line.strip()] or [prompt]:
        selected, action = task_line(line, names)
        if not selected:
            return [], ""
        found.extend(task for task in selected if task not in found)
        actions.add(action)
    return (found, actions.pop()) if len(actions) == 1 else ([], "")


def unrecorded_task_notice(prompt: str, root: Path) -> str:
    """작업 ID와 승인 단어가 있는데 승인으로 읽지 못한 입력을 알린다. 알리지 않으면 부모가 승인된 줄 알고 호출한다."""
    if not APPROVAL_WORD_PATTERN.search(prompt):
        return ""
    try:
        tasks = load_runtime_module("work_board").open_tasks(root) if load_runtime_module("pipeline").active() else []
    except Exception:
        return ""
    text = normalize_prompt(prompt)
    mentioned = [task["id"] for task in tasks
                 if re.search(r"(?<![\w-])" + re.escape(normalize_prompt(task["id"])) + r"(?![\w-])", text)]
    if not mentioned:
        return ""
    return (f"작업 승인으로 기록하지 않았습니다: {', '.join(mentioned)}. 작업 계획 승인은 `<작업 ID> 진행` 형식만 받습니다. "
            "여러 작업은 `<ID> <ID> 진행`으로 쓰거나 한 줄에 하나씩(앞의 `- ` 허용) 씁니다. "
            "기록된 승인은 보호 실행기 `board`의 작업별 `approval`로 확인합니다.")


def record_task_prompt(event: dict[str, Any], root: Path, host: str, tasks: list[dict[str, Any]], action: str) -> None:
    harness = load_harness_state(event, root, host)
    approvals, messages = harness.setdefault("task_approvals", {}), []
    unlocked = harness.setdefault("plan_edit", {})
    for task in tasks:
        if action == "edit":
            unlocked[task["id"]] = True
            messages.append(f"작업 {task['id']}의 계획을 고칠 수 있습니다. 승인 영역을 고치면 `{task['id']} 진행`으로 다시 승인받습니다.")
            continue
        unlocked.pop(task["id"], None)
        if action == "cancel":
            approvals.pop(task["id"], None)
            messages.append(f"작업 {task['id']}의 계획 승인을 취소했습니다.")
            continue
        digest, error = plan_fingerprint(Path(task["plan"]) if task["plan"] else None)
        if digest:
            approvals[task["id"]] = digest
            messages.append(f"작업 {task['id']}의 계획을 승인했습니다. 계획의 승인 영역이 바뀌면 다시 승인받습니다.")
        else:
            messages.append(f"작업 {task['id']}: {error.replace('현재 세션의 ', '작업의 ')} 후 현황판에 --plan으로 등록하고 다시 승인받으세요.")
    write_json_state(harness_state_path(event, root, host), harness)
    print("\n".join(messages))


TASK_APPROVAL_LABELS = {"approved": "승인됨", "unapproved": "승인 기록 없음", "plan-changed": "승인 후 계획이 바뀌어 재승인 필요",
                        "no-plan": "계획 미등록 또는 승인 영역 오류", "unknown": "실행 중인 세션을 확인할 수 없음"}


def runner_session(host: str) -> str:
    """보호 실행기는 hook 이벤트가 없다. 호스트가 셸에 넘기는 현재 대화 ID를 쓴다."""
    name = {"claude": "CLAUDE_CODE_SESSION_ID", "codex": "CODEX_THREAD_ID"}.get(host, "")
    return os.environ.get(name, "").strip() if name else ""


def task_approval_status(root: Path, host: str, tasks: list[dict[str, Any]]) -> dict[str, dict[str, str]]:
    """조회만 한다. 판정은 구현 gate의 task_approved와 같은 기준이다."""
    session = runner_session(host)
    common = branch_guard.git_common_directory(root) or root.resolve()
    path = load_runtime_module("runtime_state").session_path(common, host, session, "harness-state-v3", create=False) if session else None
    harness = load_json_state(path) if path else {}
    approvals = harness.get("task_approvals", {})
    session_plan = (harness.get("implementation_scope") or {}).get("plan") if harness.get("implementation_approved") is True else None
    result = {}
    for task in tasks:
        digest, error = plan_fingerprint(Path(task["plan"]) if task.get("plan") else None)
        if not session:
            status = "unknown"
        elif not digest:
            status = "no-plan"
        elif approvals.get(task["id"]) == digest or session_plan == digest:
            status = "approved"
        else:
            status = "plan-changed" if task["id"] in approvals else "unapproved"
        result[task["id"]] = {"status": status, "label": TASK_APPROVAL_LABELS[status],
                              **({"input": f"{task['id']} 진행"} if status in {"unapproved", "plan-changed"} else {}),
                              **({"plan_error": error.replace("현재 세션의 ", "작업의 ") if task.get("plan")
                                  else f"board-set --task {task['id']} --plan <plan.md 경로>로 계획 등록"} if status == "no-plan" else {})}
    return result


def approval_scope(event: dict[str, Any], root: Path, host: str) -> dict[str, Any]:
    context = task_context(event, root, host)
    directory = _artifact_policy.bound_session_directory(event, root, host)
    plan = directory / "plan.md" if directory else None
    if branch_guard.SHARED_GIT_ACCESS and (plan is None or not plan.is_file()):
        # 다른 worktree에 결과 로그를 쓰더라도 승인한 원래 계획은 유지한다.
        # 그 위치에 새 plan.md를 작성하거나 원래 계획을 바꾸면 내용 비교로
        # 정상적으로 구현 재승인을 요구한다.
        previous = load_json_state(harness_state_path(event, root, host)).get("implementation_scope", {})
        raw = previous.get("plan_path", "")
        context = _tool_paths.repository_target(root, raw) if raw else None
        if context and context[1].startswith(_artifact_policy.artifact_sessions_prefix(host)):
            plan = Path(raw)
    plan_digest, plan_error = plan_fingerprint(plan)
    if branch_guard.SHARED_GIT_ACCESS:
        return {"task": "session", "role": os.environ.get(INJECT_ROLE_ENV, ""),
                "contract": "", "plan": plan_digest, "plan_path": str(plan) if plan else "",
                "plan_error": plan_error, "source_scopes": [], **task_scope(event, root, host)}
    return {"task": context["task"], "role": os.environ.get(INJECT_ROLE_ENV, ""),
            "contract": str(context["task_values"].get("contract-sha256") or ""), "plan": plan_digest,
            "source_scopes": list(context["values"].get("scope") or context["task_values"].get("scope") or ())}


def load_harness_state(event: dict[str, Any], root: Path, host: str) -> dict[str, Any]:
    state = load_json_state(harness_state_path(event, root, host))
    scope = approval_scope(event, root, host)
    previous = state.get("assignment_scope")
    if isinstance(previous, dict) and previous.get("task"):
        changed = previous.get("task") != scope["task"] or previous.get("role") != scope["role"]
        changed = changed or bool(previous.get("contract") and scope["contract"] and previous["contract"] != scope["contract"])
        if changed:
            state = {}
    state["assignment_scope"] = scope
    approved_scope = state.get("implementation_scope", {})
    if (approved_scope.get("plan") or branch_guard.SHARED_GIT_ACCESS) and approved_scope.get("plan") != scope["plan"]:
        state["implementation_approved"] = False
    approved_sources = approved_scope.get("source_scopes", [])
    if state.get("implementation_approved") and not approved_sources and scope["source_scopes"]:
        # 최초 branch 생성 전에 받은 구현 승인을 첫 승인 branch 범위에 연결한다.
        approved_scope["source_scopes"] = scope["source_scopes"]
        state["implementation_scope"] = approved_scope
    elif approved_sources and any(not any(
        parent == "." or candidate == parent or (not any(token in parent for token in "*?[") and candidate.startswith(parent.rstrip("/") + "/"))
        for parent in approved_sources) for candidate in scope["source_scopes"]):
        state["implementation_approved"] = False
    if branch_guard.SHARED_GIT_ACCESS:
        preparation = load_preparation(event, root, host)
        state.update({key: preparation.get(key, False) for key in PREPARATION_FLAGS})
    return state


def readiness_requirements(event: dict[str, Any], root: Path, host: str) -> dict[str, str]:
    exploration = ("ui_exploration_completed", "src/shared/ui 재사용 자산 탐색") if requires_ui_exploration(event, root, host) else (
        "exploration_completed", "역할별 재사용 자산·인접 구현 탐색")
    return {"implementation_approved": "사용자 구현 승인", "skill_confirmed": "관련 SKILL.md 확인",
            exploration[0]: exploration[1]}


def gate_missing(state: dict[str, Any], requirements: dict[str, str]) -> list[str]:
    """세션 계획 또는 이 worktree를 관장하는 작업 계획 기준의 미충족 조건."""
    scope = state["assignment_scope"]
    if scope.get("task_ambiguous"):
        return [scope["task_ambiguous"], *(label for key, label in requirements.items()
                                           if key != "implementation_approved" and state.get(key) is not True)]
    task, approved = scope.get("board_task"), task_approved(state)
    values = state if approved is None else {**state, "implementation_approved": approved}
    missing = [f"작업 {task}의 계획 승인(사용자 입력: `{task} 진행`)" if task and key == "implementation_approved" else label
               for key, label in requirements.items() if values.get(key) is not True]
    error = scope.get("task_plan_error") if task else scope.get("plan_error")
    if branch_guard.SHARED_GIT_ACCESS and error:
        missing.append(error)
    return missing


def readiness_context(event: dict[str, Any], root: Path, host: str) -> str:
    """조회용 상태와 다음 조치. 읽기나 사용자 승인을 생성하지 않는다."""
    state = load_harness_state(event, root, host)
    context = task_context(event, root, host)
    requirements = readiness_requirements(event, root, host)
    missing = gate_missing(state, requirements)
    if branch_guard.SHARED_GIT_ACCESS:
        task = state["assignment_scope"].get("board_task")
        return "\n".join([
            "[SESSION_READINESS]", "- git_access: shared-project",
            "- branch_creation_required: false",
            f"- role: {os.environ.get(INJECT_ROLE_ENV, '') or '미지정'}",
            f"- preparation_worktree: {root.resolve()}",
            *([f"- board_task: {task} (이 worktree의 구현 승인은 `{task} 진행`으로 받습니다)"] if task else []),
            *(f"- {key}: {str(state.get(key) is True).lower()}" for key in requirements),
            f"- 소스 구현 준비: {', '.join(missing) or '완료'}",
            "- 모든 branch/worktree에서 Git 변경은 사용자 승인, 조회는 자유입니다.",
            "- Git에는 구현 준비·branch 계약·소유권·CLOSED 검사를 적용하지 않습니다.",
        ])
    lines = ["[SESSION_READINESS]", f"- task: {context['task'] or '미지정'}",
             f"- role: {os.environ.get(INJECT_ROLE_ENV, '') or '미지정'}",
             f"- branch_creation_required: {str(not bool(context['branch'])).lower()}"]
    lines.extend(f"- {key}: {str(state.get(key) is True).lower()}" for key in requirements)
    lines.extend((f"- approved_contracts: {json.dumps(state.get('approved_contracts', {}), ensure_ascii=False)}",
                  f"- pending_contracts: {json.dumps(state.get('pending_contracts', {}), ensure_ascii=False)}",
                  f"- 미충족: {', '.join(missing) or '없음'}"))
    if context["branch"]:
        lines.append("- 기존 V3 task를 이어갈 때 branch 생성 승인은 필요하지 않습니다. 현재 계약·경로·소유권 검사는 적용됩니다.")
        if context["values"].get("state") == "PRESERVED":
            lines.append("- PRESERVED task는 준비 조건 확인 후 명시적 resume으로 ACTIVE를 복원하세요.")
    else:
        lines.append("- 변경 작업이면 계획·구현 승인 뒤 새 branch proposal의 SHA 승인을 별도로 확인하세요.")
    if missing:
        lines.append("- 첫 변경 전에 위 미충족 조건을 확인하세요. 구현 승인은 계획·역할 보고 후 Proceed로 기록하며, SHA 승인과 별개입니다.")
        if state.get("pending_contracts"):
            lines.append("- 이미 대기 중인 계약은 전체 SHA로 먼저 승인한 뒤 구현 승인을 별도로 기록하세요.")
    lines.append("- 읽기 전용 조사는 가능합니다. 이 상태는 명령 실행 승인이나 변경 권한을 대신하지 않습니다.")
    return "\n".join(lines)


def record_post_tool(event: dict[str, Any], root: Path, host: str) -> None:
    path = harness_state_path(event, root, host)
    if path is None:
        return
    if not event_protocol.tool_succeeded(event):
        return
    if branch_guard.SHARED_GIT_ACCESS:
        record_preparation(event, root, host)
        return
    state = load_harness_state(event, root, host)
    call = event_protocol.tool_call_id(event)
    processed = state.setdefault("processed_calls", [])
    if call and call in processed:
        return
    if call:
        state["processed_calls"] = (processed + [call])[-256:]
    if is_skill_evidence(event, root):
        state["skill_confirmed"] = True
    if is_exploration_evidence(event, root):
        state["exploration_completed"] = True
    if is_ui_exploration_evidence(event, root):
        state["ui_exploration_completed"] = True

    raw_input = event.get("tool_input")
    tool_input = raw_input if isinstance(raw_input, dict) else {}
    command_value = tool_input.get("command")
    command = command_value if isinstance(command_value, str) else ""
    if trusted_branch_workflow_action(command, root) in {
        "proposal",
        "scope-proposal",
        "finish-proposal",
    }:
        digests = tuple(
            dict.fromkeys(
                match.casefold()
                for match in CONTRACT_SHA256_PATTERN.findall(event_output_text(event))
            )
        )
        if len(digests) == 1:
            state["pending_contract_sha256"] = digests[0]
            state["pending_contract_kind"] = trusted_branch_workflow_action(command, root)
            state.setdefault("pending_contracts", {})[digests[0]] = state["pending_contract_kind"]
            state.pop("approved_contract_sha256", None)
    if state:
        write_json_state(path, state)


def command_digest(command: str) -> str:
    return hashlib.sha256(command.encode()).hexdigest()


def operation_fingerprint(root: Path, command: str) -> str:
    """사용자가 확인한 작업 위치, 명령, ref와 실제 변경 내용을 함께 고정한다."""
    if branch_guard.SHARED_GIT_ACCESS and "git_operations.py" in command:
        operations = load_runtime_module("git_operations")
        arguments = operations.invocation(command, root)
        if arguments and len(arguments) == 2 and arguments[0] == "execute":
            operation = operations.load(root, arguments[1])
            operations.validate(root, operation)
            return command_digest(json.dumps([str(root.resolve()), command, operation["fingerprint"]]))
    invocations = branch_guard.git_invocations(root, command, root) or ()
    snapshots = []
    for invocation in invocations:
        target, args = invocation.root, invocation.arguments
        if not args or branch_guard.git_arguments_are_read_only(args):
            continue
        snapshots.append([str(target), branch_guard.current_branch(target), branch_guard.head(target)])
        selected: tuple[str, ...] = ()
        if args[0] == "add":
            files = branch_guard._git(invocation.working_directory or target, "ls-files", "--full-name", "-c", "-o", "--exclude-standard", "-z", "--",
                                      *branch_guard._pathspecs_after_separator(args))
            if files.returncode:
                raise RuntimeError("승인할 stage 경로를 확인할 수 없습니다.")
            selected = tuple(sorted(set(filter(None, files.stdout.split("\0")))))
        elif args[0] == "commit":
            # commit은 index의 실제 내용을 고정한다. 타 세션의 unstaged
            # 로그 갱신은 이 작업의 재승인 사유가 아니다.
            snapshots.append(["index", branch_guard._output(target, "diff", "--cached", "--binary")])
            specs = load_runtime_module("shared_git").commit_paths(args) if branch_guard.SHARED_GIT_ACCESS else ()
            if specs:
                files = branch_guard._git(invocation.working_directory or target, "ls-files", "--full-name", "-z", "--", *specs)
                if files.returncode:
                    raise RuntimeError("commit 승인 경로를 확인할 수 없습니다.")
                selected = tuple(filter(None, files.stdout.split("\0")))
            elif any(value in {"--all", "--only", "--include"} or re.fullmatch(r"-[A-Za-z]*[aio][A-Za-z]*", value)
                   for value in args[1:]):
                selected = branch_guard.changed_paths(target)
        else:
            selected = tuple(name for name in branch_guard.changed_paths(target)
                             if not name.startswith(ARTIFACT_SESSIONS_PREFIXES))
            for value in args[1:]:
                if not value.startswith("-"):
                    if args[0] == "push" and ":" in value:
                        # source:destination is a refspec, not a revision. Bind
                        # the pushed source even when HEAD is another branch.
                        value = value.lstrip("+").split(":", 1)[0]
                    resolved = branch_guard._output(target, "rev-parse", "--verify", "--end-of-options", value + "^{object}")
                    if resolved:
                        snapshots.append([value, resolved])
            if args[0] in {"push", "pull", "fetch", "remote"}:
                snapshots.append(["remotes", branch_guard._output(target, "remote", "-v")])
        for relative in selected:
            file = target / relative
            content = (os.readlink(file).encode() if file.is_symlink() else
                       file.read_bytes() if file.is_file() else b"<absent>")
            snapshots.append([relative, hashlib.sha256(content).hexdigest()])
    return command_digest(json.dumps([str(root.resolve()), command, snapshots], ensure_ascii=False))


def operation_allowed(event: dict[str, Any], root: Path, host: str, command: str) -> bool:
    path = approval_state_path(event, root, host)
    if path is None:
        return False
    current = operation_fingerprint(root, command)
    previous = load_approval_state(path)
    if previous.get("approved") is True and previous.get("command_sha256") == current:
        path.unlink(missing_ok=True)
        return True
    write_approval_state(path, {"approved": False, "command_sha256": current,
                              "command": command, "worktree": str(root.resolve()),
                              "created_at": time.time()})
    return False


def codex_operation_allowed(event: dict[str, Any], root: Path, command: str) -> bool:
    path = approval_state_path(event, root, "codex")
    if path is None:
        return False
    state = load_approval_state(path)
    digest = command_digest(str(root.resolve()) + "\0" + command)
    if state.get("approved") is True and state.get("command_sha256") == digest:
        path.unlink(missing_ok=True)
        return True

    write_approval_state(
        path,
        {
            "approved": False,
            "categories": list(protected_operation_categories(command)),
            "command_sha256": digest,
            "created_at": time.time(),
        },
    )
    return False


def record_user_prompt(event: dict[str, Any], root: Path, host: str) -> None:
    prompt = event.get("prompt")
    if not isinstance(prompt, str):
        return

    if branch_guard.SHARED_GIT_ACCESS:
        path = approval_state_path(event, root, host)
        pending = load_approval_state(path)
        explicit = is_implementation_approval(prompt)
        cancel_git = normalize_prompt(prompt) in {
            "명령 실행 승인 취소", "git 승인 취소", "revoke git approval", "cancel git approval"}
        if cancel_git or (pending and DENIAL_WORD_PATTERN.search(prompt)):
            load_runtime_module("git_operations").revoke_consent(root, host, event)
            if path:
                path.unlink(missing_ok=True)
            pending = {}
        if pending and prompt.strip() == COMMAND_APPROVAL_PHRASE and not DENIAL_WORD_PATTERN.search(prompt):
            pending["approved"] = True
            pending["created_at"] = time.time()
            write_approval_state(path, pending)
            print("보고한 동일 Git 작업 단위를 한 번 실행하도록 승인했습니다.")
            return
        if pending and DENIAL_WORD_PATTERN.search(prompt):
            path.unlink(missing_ok=True)
        tasks, action = task_prompt(prompt, root)
        if tasks:
            # 작업 ID를 지정한 승인은 그 작업의 계획만 승인한다. 세션 계획이나 다른 작업으로 번지지 않는다.
            record_task_prompt(event, root, host, tasks, action)
            return
        notice = unrecorded_task_notice(prompt, root)
        if notice:
            print(notice)
        harness_path = harness_state_path(event, root, host)
        harness = load_harness_state(event, root, host)
        if plan_edit_phrase() and normalize_prompt(prompt) == normalize_prompt(plan_edit_phrase()):
            harness.setdefault("plan_edit", {})["session"] = True
            print("세션 계획을 고칠 수 있습니다. 승인 영역을 고치면 다시 구현 승인을 받습니다.")
        elif explicit and prompt.strip() != COMMAND_APPROVAL_PHRASE:
            harness["implementation_approved"] = True
            harness.setdefault("plan_edit", {}).pop("session", None)
            harness["implementation_scope"] = approval_scope(event, root, host)
        elif normalize_prompt(prompt) in {"구현 승인 취소", "구현 중단", "cancel implementation"}:
            harness["implementation_approved"] = False
        write_json_state(harness_path, harness)
        return

    harness_path = harness_state_path(event, root, host)
    harness_state = load_harness_state(event, root, host)
    if prompt.strip() != COMMAND_APPROVAL_PHRASE:
        approved_digest = prompt_contract_sha256(prompt)
        approved = is_implementation_approval(prompt)
        pending = harness_state.get("pending_contract_sha256")
        pending_contracts = harness_state.setdefault("pending_contracts", {})
        if pending and pending not in pending_contracts:
            pending_contracts[pending] = str(harness_state.get("pending_contract_kind") or "explicit")
        if normalize_prompt(prompt) in {"구현 승인 취소", "구현 중단", "cancel implementation", "revoke implementation approval"}:
            harness_state["implementation_approved"] = False
        elif approved and not approved_digest and len(pending_contracts) > 1:
            print("승인 대기 계약이 여러 개입니다. 승인할 전체 SHA-256을 명시해야 합니다.")
        elif approved_digest or (approved and pending_contracts):
            digest = approved_digest or next(iter(pending_contracts))
            harness_state["approved_contract_sha256"] = digest
            kind = pending_contracts.pop(digest, "explicit")
            contracts = harness_state.setdefault("approved_contracts", {})
            contracts[kind] = digest
            harness_state.pop("pending_contract_sha256", None)
            harness_state.pop("pending_contract_kind", None)
        elif approved:
            harness_state["implementation_approved"] = True
            scope = approval_scope(event, root, host)
            previous = harness_state.get("implementation_scope", {}).get("source_scopes", [])
            scope["source_scopes"] = sorted(set(previous + scope["source_scopes"]))
            harness_state["implementation_scope"] = scope
        write_json_state(harness_path, harness_state)
        return

    if host != "codex":
        return

    path = approval_state_path(event, root, host)
    state = load_approval_state(path)
    if not state or state.get("approved") is not False:
        return
    state["approved"] = True
    state["created_at"] = time.time()
    write_approval_state(path, state)
    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": "직전에 차단된 동일 명령을 1회 실행할 수 있습니다. 명령을 변경하면 다시 승인을 요청하세요.",
            }
        },
        sys.stdout,
        ensure_ascii=False,
    )


def implementation_gate_required(event: dict[str, Any], root: Path) -> bool:
    tool_name = normalized_tool_name(event)
    raw_input = event.get("tool_input")
    tool_input = raw_input if isinstance(raw_input, dict) else {}
    command_value = tool_input.get("command")
    command = command_value if isinstance(command_value, str) else ""
    if tool_name in STRUCTURED_MUTATION_TOOLS:
        raw_targets = structured_targets(tool_input)
        if tool_name in {"apply_patch", "patch"}:
            raw_targets.extend(patch_targets(command))
        if not raw_targets:
            return True
        relatives = tuple(
            context[1] if (context := repository_target(root, raw_path)) is not None else None
            for raw_path in raw_targets
        )
        return any(
            relative is None or not relative.startswith(ARTIFACT_SESSIONS_PREFIXES)
            for relative in relatives
        )
    if tool_name not in SHELL_TOOLS or not command:
        return False
    action = trusted_branch_workflow_action(command, root)
    if action:
        return action in {
            "create",
            "update-scope",
            "finish",
            "verify",
            "close",
            "preserve",
            "resume",
        }
    if git_command_mutates(command) or has_non_redirect_shell_mutation(command):
        return True
    for raw_target in shell_redirect_targets(command):
        target = resolved_shell_target(root, tool_input, raw_target)
        if target is None or target_in_injected_policy(target) is not None:
            return True
        context = repository_target(root, str(target))
        relative = context[1] if context is not None else relative_target(root, target)
        if relative is not None and not relative.startswith(ARTIFACT_SESSIONS_PREFIXES):
            return True
    return False


def implementation_gate_denial(
    event: dict[str, Any],
    root: Path,
    host: str,
) -> str | None:
    if not implementation_gate_required(event, root):
        return None
    state = load_harness_state(event, root, host)
    missing = gate_missing(state, readiness_requirements(event, root, host))

    raw_input = event.get("tool_input")
    tool_input = raw_input if isinstance(raw_input, dict) else {}
    command_value = tool_input.get("command")
    command = command_value if isinstance(command_value, str) else ""
    action = trusted_branch_workflow_action(command, root)
    if action in {"create", "update-scope", "finish", "verify", "close"}:
        arguments = trusted_branch_workflow_arguments(command, root)
        proposed_digest = branch_workflow_option(arguments, "--proposal-sha256").casefold()
        kind = {"create": "proposal", "update-scope": "scope-proposal", "finish": "finish-proposal", "verify": "finish-proposal", "close": "finish-proposal"}[action]
        contracts = state.get("approved_contracts", {})
        approved_digest = str(contracts.get(kind) or contracts.get("explicit") or "").casefold()
        if CONTRACT_SHA256_PATTERN.fullmatch(proposed_digest) is None:
            missing.append("64자리 proposal SHA-256")
        elif approved_digest != proposed_digest:
            missing.append("현재 proposal SHA-256에 대한 사용자 승인")
    if not missing:
        return None
    if branch_guard.SHARED_GIT_ACCESS:
        return (f"소스 구현 준비가 필요합니다 ({root.resolve()}): " + ", ".join(dict.fromkeys(missing))
                + ". 승인한 계획과 성공한 스킬·탐색 근거를 확인하세요. Git 변경 승인은 별도로 처리합니다.\n"
                "스킬·탐색 근거는 이 worktree를 작업 위치로 둔 상태에서 읽어야 기록됩니다. 다른 worktree에서 읽은 근거는 인정하지 않습니다. "
                f"`cd {root.resolve()} && cat <SKILL.md 경로> && sed -n 1,80p <대상 코드>`처럼 한 명령에서 &&로만 이어 읽으세요. "
                "`;`·`|`·`||`가 섞인 읽기는 성공을 확인할 수 없어 근거로 인정하지 않습니다. branch나 HEAD가 바뀌면 다시 확인합니다.")
    return (
        "공통 구현 gate의 필수 조건이 누락되었습니다: "
        + ", ".join(dict.fromkeys(missing))
        + ". 미충족 구현 승인은 계획·역할 보고 후 Proceed로 기록하고, 관련 스킬과 "
        "재사용 자산·인접 구현은 실제 성공한 읽기로 확인하세요. SHA 승인은 구현 승인을 대신하지 않습니다."
    )
