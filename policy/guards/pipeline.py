"""Pipeline gates of an orchestration session.

The parent coordinates and children implement. Where the host identifies a
child call, only implementer children may change source. Each stage leaves its
document before the next one starts, and a commit needs a Watcher PASS for the
exact content being committed.
"""
from __future__ import annotations

import hashlib
import os
import time
from pathlib import Path
from types import ModuleType

_path = Path(__file__).with_name("runtime_loader.py")
_loader = ModuleType("pipeline_loader")
_loader.__file__ = str(_path)
exec(compile(_path.read_bytes(), str(_path), "exec"), _loader.__dict__)
board = _loader.load("work_board")
relations = board.relations
config = relations.config
git, state = relations.git, relations.state
paths = _loader.load("tool_paths")

ORCHESTRATION = board.ORCHESTRATION
CONTRACT = ORCHESTRATION.get("pipeline") or {}
ROLES = frozenset(ORCHESTRATION.get("roles") or ())
RUNNER_ACTIONS = frozenset(ORCHESTRATION.get("runner_actions") or ())
TASK_DIRECTORY = (ORCHESTRATION.get("artifacts") or {}).get("task_directory") or ""
IMPLEMENTERS = frozenset(CONTRACT.get("implementers") or ())
REVIEWER = CONTRACT.get("reviewer") or ""
IDENTIFYING_HOSTS = frozenset(CONTRACT.get("child_identifying_hosts") or ())
DIRECT_EDIT_PHRASE = CONTRACT.get("direct_edit_phrase") or ""
FIGMA = CONTRACT.get("figma") or {}
ARTIFACT_WRITERS: dict[str, list[str]] = CONTRACT.get("artifact_writers") or {}
PLAN_EDIT_PHRASE = CONTRACT.get("plan_edit_phrase") or ""
DOCUMENTS: dict[str, list[str]] = CONTRACT.get("documents") or {}
TOKEN_ANALYSIS = ORCHESTRATION.get("token_analysis") or {}
PARENT_DENIAL = ("오케스트레이션 세션의 부모는 source를 직접 수정하지 않습니다. 계획의 배정대로 Publisher·Generator·Refactorer를 "
                 f"호출하세요. 사용자가 `{DIRECT_EDIT_PHRASE}`을 입력하면 다음 사용자 입력 전까지만 직접 수정할 수 있습니다.")


def active() -> bool:
    return os.environ.get(config.INJECT_ROLE_ENV, "") in ROLES


def agent(event: dict) -> tuple[str, str]:
    """(agent id, role name). The id exists only inside a child call on identifying hosts."""
    identifier = event.get("agent_id")
    kind = str(event.get("agent_type") or "").rsplit(":", 1)[-1].casefold()
    return (identifier if isinstance(identifier, str) else ""), kind


def state_path(event: dict, root: Path, host: str) -> Path | None:
    return state.session_path(git.git_common_directory(root), host, paths.event_session_id(event), "pipeline")


def record_prompt(event: dict, root: Path, host: str) -> None:
    """The direct-edit exception lasts for one response: any next user input ends it.

    A token analysis request lasts for the session until it is cancelled.
    """
    prompt = event.get("prompt")
    if not active() or not isinstance(prompt, str):
        return
    normalize = _loader.load("approval_policy").normalize_prompt
    allowed = normalize(prompt) == normalize(DIRECT_EDIT_PHRASE)
    path = state_path(event, root, host)
    record = state.read(path)
    changed = allowed or bool(record.get("direct_edit"))
    record.update(direct_edit=allowed, at=time.time())
    if TOKEN_ANALYSIS and normalize(prompt) == normalize(TOKEN_ANALYSIS["phrase"]):
        record["token_analysis"] = {"requested_at": time.time()}
        changed = True
        print(f"토큰 분석을 요청했습니다. 작업의 병합을 마친 뒤 branch·worktree를 정리하기 전에 `{TOKEN_ANALYSIS['skill']}`에 따라 "
              f"세션 산출물 폴더의 `{TOKEN_ANALYSIS['report']}`를 작성합니다. 병합과 정리는 나누어 실행합니다. "
              f"취소하려면 `{TOKEN_ANALYSIS['cancel_phrase']}`을 입력하세요.")
    elif TOKEN_ANALYSIS and normalize(prompt) == normalize(TOKEN_ANALYSIS["cancel_phrase"]) and record.pop("token_analysis", None):
        changed = True
        print("토큰 분석 요청을 취소했습니다. 정리 전 보고서 확인을 하지 않습니다.")
    elif FIGMA and normalize(prompt) == normalize(FIGMA["phrase"]):
        record["figma"] = {"connected_at": time.time()}
        changed = True
        print(f"이 세션에서 Figma 대조 항목을 `{FIGMA['agent']}`에 맡길 수 있습니다. 세션이 끝나거나 "
              f"`{FIGMA['cancel_phrase']}`을 입력할 때까지 유지됩니다. Figma 대조가 필요 없는 UI 항목은 계속 `publisher`에 맡깁니다.")
    elif FIGMA and normalize(prompt) == normalize(FIGMA["cancel_phrase"]) and record.pop("figma", None):
        changed = True
        print(f"Figma 연결을 해제했습니다. `{FIGMA['agent']}`를 다시 쓰려면 `{FIGMA['phrase']}`을 입력하세요.")
    if changed:
        state.write(path, record)
    if allowed:
        print("이번 응답 동안 부모 세션의 source 직접 수정을 허용합니다. 다음 사용자 입력에서 다시 막힙니다. "
              "계획 승인, 단계별 문서와 커밋 전 Watcher 검토는 그대로 적용합니다.")


def governing_tasks(event: dict, tree: Path, host: str) -> list[dict]:
    return _loader.load("approval_policy").event_board_tasks(event, tree, host)


def ambiguous_denial(event: dict, tree: Path, host: str) -> str | None:
    tasks = governing_tasks(event, tree, host)
    return _loader.load("approval_policy").ambiguous_tasks_message(tree, tasks) if len(tasks) > 1 else None


def artifact_name(target: Path, relative: str, host: str) -> str:
    """세션 또는 작업 폴더 기준 문서 이름. 예: plan.md, unknown/notes.md."""
    directory = _loader.load("artifact_policy").artifact_session_directory(target, relative, host)
    if directory is None:
        return ""
    parts = Path(relative).relative_to(directory.relative_to(target)).parts
    if TASK_DIRECTORY and len(parts) >= 3 and parts[0] == TASK_DIRECTORY:
        parts = parts[2:]
    return "/".join(parts)


def artifact_write_denial(event: dict, host: str, target: Path, relative: str) -> str | None:
    """하위 에이전트는 자기 역할의 문서만 쓴다. 부모는 제한하지 않는다."""
    if not active() or host not in IDENTIFYING_HOSTS or not ARTIFACT_WRITERS:
        return None
    identifier, kind = agent(event)
    name = artifact_name(target, relative, host)
    if not identifier or not name:
        return None
    allowed = ARTIFACT_WRITERS.get(kind, [])
    if any(name == item or item.endswith("/") and name.startswith(item) for item in allowed):
        return None
    return (f"{kind or '이'} 하위 에이전트는 `{name}`을 쓰지 않습니다. 쓸 수 있는 문서: {', '.join(allowed) or '없음'}. "
            "다른 문서의 변경이 필요하면 내용을 부모에게 반환하세요. 진행 상황은 `progress.md`에 덧붙입니다.")


def agent_call_denial(event: dict, root: Path, host: str) -> str | None:
    """Figma 도구가 있는 하위 에이전트는 사용자가 이 세션에서 연결을 요청한 뒤에만 부른다."""
    if not active() or not FIGMA or paths.normalized_tool_name(event) not in {"agent", "task"}:
        return None
    data = event.get("tool_input") or {}
    kind = str(data.get("subagent_type") or "").rsplit(":", 1)[-1].casefold()
    if kind != FIGMA["agent"] or state.read(state_path(event, root, host)).get("figma"):
        return None
    return (f"`{FIGMA['agent']}`는 Figma 도구 정의(호출마다 약 17~19K 토큰)를 함께 불러옵니다. 사용자가 이 세션에서 "
            f"`{FIGMA['phrase']}`을 입력한 뒤에만 호출합니다. Figma 대조가 꼭 필요한 항목과 이유를 사용자에게 알리고 입력을 요청하세요. "
            "그 밖의 UI 항목은 `publisher`에 맡깁니다.")


def document_directory(event: dict, root: Path, host: str, tree: Path) -> Path | None:
    tasks = governing_tasks(event, tree, host)
    if len(tasks) == 1:
        return Path(tasks[0]["plan"]).parent
    return _loader.load("artifact_policy").bound_session_directory(event, root, host)


def missing_documents(directory: Path | None, stage: str) -> list[str]:
    names = DOCUMENTS[stage]
    if directory is None:
        return list(names)
    return [name for name in names
            if not ((path := directory / name).is_file() and not path.is_symlink()
                    and path.read_text(encoding="utf-8", errors="ignore").strip())]


def source_denial(event: dict, root: Path, host: str, trees) -> str | None:
    if not active():
        return None
    identifier, kind = agent(event)
    if host in IDENTIFYING_HOSTS:
        if identifier and kind not in IMPLEMENTERS:
            return (f"{kind or '이'} 하위 에이전트는 source를 수정하지 않습니다. 구현은 Publisher·Generator·Refactorer가 맡습니다. "
                    "필요한 변경은 부모에게 반환하세요.")
        if not identifier and not state.read(state_path(event, root, host)).get("direct_edit"):
            return PARENT_DENIAL
    for tree in trees:
        ambiguous = ambiguous_denial(event, tree, host)
        if ambiguous:
            return ambiguous
        directory = document_directory(event, root, host, tree)
        missing = missing_documents(directory, "source")
        if missing:
            return (f"source를 수정하기 전에 Planner의 문서가 필요합니다: {', '.join(missing)} "
                    f"(위치: {directory or '세션 산출물 폴더 미정'}). Planner를 호출해 작성하세요.")
    return None


def review_path(root: Path, tree: Path) -> Path:
    return board.directory(root) / "reviews" / (hashlib.sha256(str(tree.resolve()).encode()).hexdigest() + ".json")


def record_verdict(root: Path, cwd: Path, result: str, start: str) -> dict:
    current = board.fingerprint(root, cwd)
    if start != current["fingerprint"]:
        raise RuntimeError("검토 시작 지문과 현재 지문이 다릅니다. 검토 중 대상이 바뀌었으므로 바뀐 부분을 다시 검토한 뒤 "
                           f"현재 지문을 시작 지문으로 기록하세요: {current['fingerprint']}")
    record = {**current, "result": result, "session": board.session(), "at": time.time()}
    state.write(review_path(root, Path(current["worktree"])), record)
    return {"verdict": record}


def verdict_denial(event: dict, root: Path, host: str, cwd: Path) -> str | None:
    if not active():
        return None
    if host in IDENTIFYING_HOSTS and agent(event)[1] != REVIEWER:
        return "검토 판정은 Watcher 하위 에이전트만 기록합니다. Watcher를 호출해 검토하세요."
    tree = paths.git_top_level(cwd)
    if tree is None:
        return "검토한 worktree에서 판정을 기록하세요."
    ambiguous = ambiguous_denial(event, tree, host)
    if ambiguous:
        return ambiguous
    directory = document_directory(event, root, host, tree)
    missing = missing_documents(directory, "verdict")
    if missing:
        return (f"판정을 기록하기 전에 필요한 문서가 없습니다: {', '.join(missing)} (위치: {directory or '세션 산출물 폴더 미정'}). "
                "implementation-log.md는 구현 에이전트가, review-log.md는 Watcher가 작성합니다.")
    return None


def commit_denial(root: Path, invocations) -> str | None:
    """invocations: (worktree, git arguments). Only content that is not a session log needs review."""
    if not active():
        return None
    for tree, arguments in invocations:
        if not arguments or arguments[0] != "commit":
            continue
        tree = Path(tree)
        changed = [name for name in git.changed_paths(tree) if not name.startswith(config.ARTIFACT_SESSIONS_PREFIXES)]
        if not changed:
            continue
        record = state.read(review_path(root, tree))
        if record.get("result") != "PASS":
            return (f"커밋 전에 Watcher의 PASS 판정이 필요합니다 ({tree}). 포맷과 검증을 마친 뒤 Watcher를 호출해 검토하고 "
                    "판정을 기록하세요." + (" 마지막 판정은 FAIL입니다. 수정 요구를 반영한 뒤 다시 검토받으세요."
                                           if record.get("result") == "FAIL" else ""))
        if record.get("fingerprint") != board.fingerprint(root, tree)["fingerprint"]:
            return (f"Watcher가 검토한 뒤 내용이 바뀌었습니다 ({tree}). 포맷이나 수정을 한 뒤에는 다시 검토받아야 커밋할 수 있습니다.")
    return None


SEARCH_COMMANDS = frozenset({"rg", "grep", "egrep", "fgrep"})
SEARCH_OUTPUT_LIMIT = 8000


def search_notice(event: dict, host: str) -> str:
    """큰 검색 결과를 받은 뒤 다음 검색을 좁히게 하는 안내. 읽기를 막지 않는다."""
    # 실패한 호출은 PostToolUseFailure로 오며 이 안내의 출력 형식을 받지 않는다.
    if not active() or host != "claude" or event.get("hook_event_name", "PostToolUse") != "PostToolUse":
        return ""
    tool, data = paths.normalized_tool_name(event), event.get("tool_input") or {}
    if tool in config.SHELL_TOOLS:
        commands = git.shell_command_contexts(str(data.get("command") or ""), Path(str(event.get("cwd") or "."))) or ()
        if not any(Path(words[0]).name in SEARCH_COMMANDS or Path(words[0]).name == "git" and "grep" in words[1:4]
                   for _, words in commands):
            return ""
    elif tool != "grep":
        return ""
    size = len(_loader.load("approval_policy").event_output_text(event))
    if size <= SEARCH_OUTPUT_LIMIT:
        return ""
    return (f"검색 출력이 {size:,}자입니다. 다음 검색은 파일 목록부터 좁히세요: `grep -l`(Grep 도구는 files_with_matches)로 대상 파일을 "
            "확인하고, 패턴과 범위를 좁혀 다시 검색하거나 필요한 줄만 Read의 offset·limit로 읽습니다. 이미 받은 결과를 다시 출력하지 않습니다.")


def token_report_path(event: dict, root: Path, host: str) -> Path | None:
    directory = _loader.load("artifact_policy").bound_session_directory(event, root, host)
    return directory / TOKEN_ANALYSIS["report"] if directory is not None else None


def token_report_denial(event: dict, root: Path, host: str, merges_with_cleanup: bool, cleanup_target: str = "") -> str | None:
    """With a token analysis request, merge first, write the report, then clean up."""
    if not active() or not TOKEN_ANALYSIS or not state.read(state_path(event, root, host)).get("token_analysis"):
        return None
    if merges_with_cleanup:
        return ("토큰 분석 요청이 있어 병합과 branch·worktree 정리를 나누어 실행합니다. `review`를 `--cleanup` 없이 다시 준비해 "
                "병합만 완료하세요. 병합 뒤에 보고서를 작성하고 `cleanup --source <branch> --target <직접 부모>`로 정리합니다.")
    if not cleanup_target:
        return None
    report = token_report_path(event, root, host)
    guide = f"`{TOKEN_ANALYSIS['skill']}`에 따라 작성하세요."
    if report is None or not report.is_file() or report.is_symlink() or not report.read_text(encoding="utf-8", errors="ignore").strip():
        return (f"토큰 분석 요청이 있어 정리 전에 보고서가 필요합니다: {report or TOKEN_ANALYSIS['report']}. " + guide
                + f" 요청을 거두려면 사용자가 `{TOKEN_ANALYSIS['cancel_phrase']}`을 입력합니다.")
    merged = git._git(root, "log", "-1", "--format=%ct", cleanup_target)
    merged_at = int(merged.stdout.strip() or 0) if merged.returncode == 0 else 0
    if report.stat().st_mtime <= merged_at:
        return (f"토큰 분석 보고서가 `{cleanup_target}`의 마지막 commit보다 먼저 작성됐습니다({report}). "
                "병합까지 포함하도록 다시 분석해 갱신하세요. " + guide)
    return None


def merge_denial(event: dict, root: Path, host: str, review_id: str) -> str | None:
    if not active():
        return None
    evidence = state.read(relations.directory(root) / "reviews" / (review_id + ".json"))
    source = evidence.get("source") or ""
    trees = relations.branch_worktrees(root, source) if source else []
    for tree in trees:
        ambiguous = ambiguous_denial(event, tree, host)
        if ambiguous:
            return ambiguous
    directories = [document_directory(event, root, host, tree) for tree in trees] or [
        _loader.load("artifact_policy").bound_session_directory(event, root, host)]
    for directory in directories:
        missing = missing_documents(directory, "merge")
        if missing:
            return (f"병합을 준비하기 전에 작업 결과 문서가 필요합니다: {', '.join(missing)} "
                    f"(위치: {directory or '세션 산출물 폴더 미정'}).")
    return None
