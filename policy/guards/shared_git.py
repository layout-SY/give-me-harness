"""V4: 프로젝트 전체 접근, Git 변경 승인, host/session 기록 보호.

이 모듈은 branch 계약, Git claim, 완료 예약을 권한으로 읽거나 쓰지 않는다.
과거 V3 실행·복구 코드는 별도 경로에 남으며 새 세션에서는 사용하지 않는다.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from types import ModuleType

_loader_path = Path(__file__).resolve().with_name("runtime_loader.py")
_loader = ModuleType("asan_shared_loader")
_loader.__file__ = str(_loader_path)
exec(compile(_loader_path.read_bytes(), str(_loader_path), "exec"), _loader.__dict__)
config = _loader.load("runtime_config")
paths = _loader.load("tool_paths")
artifacts = _loader.load("artifact_policy")
approval = _loader.load("approval_policy")
protocol = _loader.load("event_protocol")
boundary = _loader.load("project_boundary")
branch = config.branch_guard
state = config.runtime_state
names = _loader.load("artifact_names")


def commit_paths(args: tuple[str, ...]) -> tuple[str, ...]:
    if "--" in args:
        return branch._pathspecs_after_separator(args)
    options = {"-m", "--message", "-F", "--file", "--author", "--date", "--cleanup", "--trailer",
               "-C", "--reuse-message", "-c", "--reedit-message", "--fixup", "--squash", "-t", "--template", "--untracked-files"}
    result, index = [], 1
    while index < len(args):
        value = args[index]
        if value in options:
            index += 2
        elif not value.startswith("-"):
            result.append(value)
            index += 1
        elif value.startswith("-") and not value.startswith("--") and len(value) > 1 and value[-1] in "mFCct" and not any(char in "mFCct" for char in value[1:-1]):
            index += 2
        else:
            index += 1
    return tuple(result)


def protected_path(root: Path, relative: str, host: str, event: dict, *, selecting: bool = False) -> str | None:
    """소스 위치와 독립된 host/session 경계. Git 병합은 기존 기록 전달만 허용한다."""
    parts = Path(relative).parts
    if not parts:
        return None
    if parts[0] == ".git":
        return ".git 내부 파일은 직접 편집하지 않고 승인된 Git 명령으로 관리하세요."
    for other in branch.KNOWN_HOSTS:
        if parts[0] == f".{other}" and other != host:
            return f"다른 host({other})의 설정·세션 산출물은 읽기 전용입니다: {relative}"
    prefix = artifacts.artifact_sessions_prefix(host)
    if relative.startswith(prefix):
        record = artifacts.session_binding_record(event, root, host)
        directory = record.get("directory")
        if not directory and not (selecting and os.environ.get(config.SESSION_DIR_MODE_ENV) == "suggested"):
            directory = os.environ.get(config.SESSION_DIR_ENV, "").strip("/")
        if directory and relative != directory and not relative.startswith(directory.rstrip("/") + "/"):
            return f"다른 세션의 산출물은 읽기 전용입니다: {relative}"
    return None


def artifact_name_denial(root: Path, host: str, logical: str, event: dict) -> str | None:
    """첫 선택에만 기존 claim·worktree·중앙 기록과 이름 충돌을 검사한다."""
    common = branch.git_common_directory(root) or root
    owner = state.owner_id(host, paths.event_session_id(event))
    resource = "artifact:" + host + ":" + logical
    owned = False
    for path in (state.repository_state(common) / "claims").glob("*.json"):
        record = state.read(path)
        if names.name_key(record.get("resource", "")) != names.name_key(resource):
            continue
        if record.get("owner") != owner:
            return f"다른 세션에서 사용 중인 산출물 이름입니다: {logical}. 다른 이름을 선택하세요."
        owned = True
    # 실패한 쓰기의 일부 파일이나 같은 assignment의 기존 예약은 계속 복구할 수 있다.
    if owned:
        return None
    prefix = artifacts.artifact_sessions_prefix(host)
    roots = [Path(item["worktree"]) / prefix for item in _loader.load("branch_relations").worktrees(root)]
    project = os.environ.get(config.INJECT_PROJECT_ENV)
    if project:
        roots.append(config.CENTRAL_ROOT / "logs/projects" / project / host / "sessions")
    key = names.name_key(Path(logical).name)
    for parent in roots:
        if parent.exists():
            for child in parent.iterdir():
                if names.name_key(child.name) == key:
                    return f"이미 기록이 있는 산출물 이름입니다: {child}. 기존 기록을 보존하고 다른 이름을 선택하세요."
    return None


def bind_artifacts(event: dict, root: Path, host: str, contexts: list) -> str | None:
    """동일 세션의 논리적 로그 경로만 유지하고 branch/worktree 이동은 허용한다."""
    selected = [(target, relative) for target, relative in contexts
                if relative.startswith(artifacts.artifact_sessions_prefix(host))]
    if not selected:
        return None
    target, relative = selected[0]
    directory = artifacts.artifact_session_directory(target, relative, host)
    if directory is None:
        return "세션 산출물 경로를 확인할 수 없습니다."
    logical = directory.relative_to(target).as_posix()
    if any(artifacts.artifact_session_directory(other, name, host) != directory for other, name in selected):
        return "한 번의 쓰기에서는 한 세션 산출물 위치를 사용하세요."
    binding_path = artifacts.session_binding_path(event, root, host)
    if binding_path is None:
        return "세션 산출물을 기록하려면 실제 session ID가 필요합니다."
    common = branch.git_common_directory(root) or root
    resource = "artifact:" + host + ":" + logical
    existing = state.read(state.repository_state(common) / "claims" / (state.digest(resource) + ".json"))
    if existing and existing.get("owner") != state.owner_id(host, paths.event_session_id(event)):
        return f"다른 세션의 산출물은 읽기 전용입니다: {logical}"
    if (not artifacts.session_binding_record(event, root, host).get("directory")
            and os.environ.get(config.SESSION_DIR_MODE_ENV) in {"suggested", "explicit"}):
        denial = artifact_name_denial(root, host, logical, event)
        if denial:
            return denial
    artifacts._BINDING_DRAFT[binding_path] = {
        "directory": logical, "worktree": str(target), "branch": "", "task": "",
        "contract_version": "4", "merge_target": "",
        "responsibility": os.environ.get(config.ARTIFACT_RESPONSIBILITY_ENV, "owner"),
    }
    return None


def git_denial(event: dict, root: Path, host: str, command: str, cwd: Path) -> str | None:
    invocations = branch.git_invocations(root, command, cwd)
    if invocations is None:
        return "프로젝트 Git 대상과 변경 범위를 확인할 수 없습니다. 실제 Git 명령과 workdir 또는 git -C를 명시하세요."
    for invocation in invocations:
        if not branch.same_git_repository(root, invocation.root):
            return f"현재 프로젝트와 다른 Git 저장소입니다: {invocation.root}"
        if invocation.unsafe_repository_options:
            return "프로젝트 Git 대상 경로가 모호합니다. 실제 worktree를 workdir 또는 git -C로 지정하세요."
        denial = boundary.git_arguments_denial(root, invocation)
        if denial:
            return denial
        args = invocation.arguments
        if not args:
            continue
        try:
            _loader.load("worktree_storage").git_destination(root, invocation.working_directory or invocation.root, args)
        except RuntimeError as error:
            return str(error)
        formatting = _loader.load("formatting")
        recovering = args[0] in {"merge", "rebase"} and args[1:] in {("--abort",), ("--quit",)}
        if formatting.enabled() and args[0] in {"add", "commit", "merge", "rebase"} and not recovering:
            message = formatting.check(root, event, host, invocation.root)
            if message:
                return message
        # Git의 --output/--file 역시 파일 쓰기다. 명령 이름이 조회형이어도
        # 다른 host 기록·중앙 정책·.git을 출력 대상으로 삼을 수 없다.
        for index, arg in enumerate(args):
            raw = args[index + 1] if arg in {"--output", "--file", "-f"} and index + 1 < len(args) and (
                arg != "-f" or args[0] == "config") else (
                    arg.split("=", 1)[1] if arg.startswith(("--output=", "--file=")) else "")
            if raw:
                base = invocation.working_directory or invocation.root
                target = (base / raw).resolve()
                if paths.target_in_injected_policy(target):
                    return "중앙 정책 스냅샷을 Git의 파일 출력 대상으로 사용할 수 없습니다."
                context = paths.repository_target(root, raw, base)
                if context is None:
                    return boundary.denial(target)
                if context and not branch.git_arguments_are_read_only(args):
                    denial = protected_path(*context, host, event)
                    if denial:
                        return denial
                    if paths.is_managed(context[1], set(), config.MANAGED_POLICY_ROOTS):
                        return "관리 정책 파일은 중앙 원본에서 수정하세요."
        if branch.git_arguments_are_read_only(args):
            continue
        denial = _loader.load("branch_relations").integration_denial(invocation.root, args)
        if denial:
            return denial
        # stage/commit은 실제 포함할 변경만 검사한다. 다른 host의 dirty 파일이
        # worktree에 있다는 이유만으로 관련 없는 source commit을 막지 않는다.
        affected: tuple[str, ...] = ()
        if args[0] == "add":
            explicit = branch._pathspecs_after_separator(args)
            if not explicit:
                return "commit할 파일을 확인할 수 있도록 git add -- <경로>를 명시하세요."
            changed = branch.changed_paths(invocation.root)
            matching = branch._git(invocation.working_directory or invocation.root, "ls-files", "--full-name", "-c", "-o", "--exclude-standard", "-z", "--", *explicit)
            if matching.returncode:
                return "stage할 Git 경로를 확인할 수 없습니다."
            selected = set(matching.stdout.split("\0"))
            # 삭제한 파일도 ls-files의 cached 목록에 남으므로 검증한다.
            affected = tuple(name for name in changed if name in selected)
            for value in explicit:
                context = paths.repository_target(root, value, invocation.working_directory or invocation.root)
                if context:
                    denial = protected_path(*context, host, event)
                    if denial:
                        return denial
        elif args[0] == "commit":
            affected = branch.staged_paths(invocation.root)
            specs = commit_paths(args)
            if specs:
                selected = branch._git(invocation.working_directory or invocation.root, "ls-files", "--full-name", "-z", "--", *specs)
                if selected.returncode:
                    return "commit에 포함할 파일을 확인할 수 없습니다."
                affected = tuple(filter(None, selected.stdout.split("\0")))
                if "--include" in args or "-i" in args:
                    affected = tuple(set(affected) | set(branch.staged_paths(invocation.root)))
            elif any(value in {"--all", "--only", "--include"} or re.fullmatch(r"-[A-Za-z]*[aio][A-Za-z]*", value)
                   for value in args[1:]):
                affected = tuple(set(affected) | set(branch.changed_paths(invocation.root)))
        elif args[0] == "restore" or args[0] == "checkout" and "--" in args:
            # restore always restores paths, including its ordinary no-- form.
            # Resolve option values separately so --source is not a pathspec.
            specs = branch._pathspecs_after_separator(args)
            if "--" not in args:
                values, skip = [], False
                for value in args[1:]:
                    if skip:
                        skip = False
                    elif value in {"-s", "--source", "--pathspec-from-file"}:
                        if value == "--pathspec-from-file":
                            return "복원할 경로는 파일 간접 지정 대신 명시하세요."
                        skip = True
                    elif value.startswith("--pathspec-from-file="):
                        return "복원할 경로는 파일 간접 지정 대신 명시하세요."
                    elif not value.startswith("-"):
                        values.append(value)
                specs = tuple(values)
            selected = branch._git(invocation.working_directory or invocation.root, "ls-files", "--full-name", "-z", "--", *specs)
            if selected.returncode:
                return "복원할 Git 경로를 확인할 수 없습니다."
            affected = tuple(filter(None, selected.stdout.split("\0")))
        elif args[0] == "clean":
            options = () if any(value == "-x" or value.startswith("-") and not value.startswith("--") and "x" in value
                                for value in args[1:]) else ("--exclude-standard",)
            result = branch._git(invocation.root, "ls-files", "--others", *options, "-z", "--",
                                 *(branch._pathspecs_after_separator(args) or tuple(f".{value}" for value in branch.KNOWN_HOSTS)))
            if result.returncode:
                return "삭제될 세션 기록을 확인할 수 없습니다."
            affected = tuple(filter(None, result.stdout.split("\0")))
        elif args[0] in {"reset", "stash"}:
            # 일반 source 동작은 승인할 수 있지만 타 세션 로그의 직접
            # 복원·삭제·stash는 읽기 전용 경계를 넘는다.
            affected = branch.changed_paths(invocation.root)
            if "--" in args:
                result = branch._git(invocation.root, "ls-files", "-c", "-o", "--exclude-standard", "-z", "--",
                                     *branch._pathspecs_after_separator(args))
                if result.returncode:
                    return "변경할 경로를 확인할 수 없습니다."
                selected = set(result.stdout.split("\0"))
                affected = tuple(name for name in affected if name in selected)
        elif args[0] == "checkout":
            # Without --, an existing tracked path can still be restored.
            values = tuple(arg for arg in args[1:] if not arg.startswith("-"))
            selected = branch._git(invocation.working_directory or invocation.root, "ls-files", "--full-name", "-z", "--", *values)
            affected = tuple(filter(None, selected.stdout.split("\0"))) if values else ()
        if branch.GIT_STATUS_UNAVAILABLE in affected:
            return "Git 변경 상태를 확인할 수 없습니다."
        for relative in affected:
            denial = protected_path(invocation.root, relative, host, event)
            if denial:
                return denial
    return None


PIPELINE_RUNNER_ACTIONS = frozenset({"board", "board-set", "board-wait", "fingerprint", "verdict", "asset-import"})
CHILD_RUNNER_ACTIONS = frozenset({"show", "graph", "writes", "board", "board-wait", "fingerprint", "verdict"})
CHILD_GIT_DENIAL = ("하위 에이전트는 Git 변경과 현황판 갱신을 실행하지 않습니다. 필요한 명령·작업 위치·대상·영향을 "
                    "부모에게 반환하세요. 부모가 사용자 승인 후 실행합니다. Git 조회는 가능합니다.")


def token_analysis_denial(event: dict, root: Path, host: str, invocation: list, operations) -> str | None:
    """토큰 분석 요청이 있으면 병합 뒤, branch·worktree 정리 전에 보고서를 쓰게 한다."""
    pipeline = _loader.load("pipeline")
    option = lambda name: invocation[invocation.index(name) + 1] if name in invocation[:-1] else ""
    if invocation[0] == "complete" and option("--review"):
        relations = _loader.load("branch_relations")
        evidence = state.read(relations.directory(root) / "reviews" / (option("--review") + ".json"))
        return pipeline.token_report_denial(event, root, host, bool(evidence.get("cleanup")))
    if invocation[0] == "cleanup":
        return pipeline.token_report_denial(event, root, host, False, option("--target"))
    if invocation[0] == "execute" and len(invocation) == 2:
        try:
            operation = operations.load(root, invocation[1])
        except (RuntimeError, OSError, ValueError):
            return None
        if operation.get("kind") == "completion":
            return pipeline.token_report_denial(event, root, host, bool((operation.get("evidence") or {}).get("cleanup")))
        if operation.get("kind") == "cleanup":
            return pipeline.token_report_denial(event, root, host, False, str((operation.get("cleanup") or {}).get("target") or ""))
    return None


XXD_VALUE_OPTIONS = frozenset({"-c", "-cols", "-g", "-groupsize", "-l", "-len", "-n", "-name", "-o", "-s", "-seek"})


def _xxd_reads(words: tuple[str, ...]) -> bool:
    """xxd는 두 번째 파일 인자에 결과를 쓰고 -r은 바이너리를 만든다. 둘 다 없을 때만 조회로 본다."""
    if not words or Path(words[0]).name != "xxd":
        return False
    operands, index = [], 1
    while index < len(words):
        word = words[index]
        if word.startswith("-r"):
            return False
        if word in XXD_VALUE_OPTIONS:
            index += 2
            continue
        if word == "-" or not word.startswith("-"):
            operands.append(word)
        index += 1
    return len(operands) <= 1


def child_agent(event: dict) -> str:
    """host가 하위 에이전트 호출에만 넣는 식별자. 파이프라인 세션에서만 판정에 쓴다."""
    value = event.get("agent_id")
    return value if isinstance(value, str) else ""


def session_scratchpad(event: dict, host: str, raw: str, cwd: Path) -> bool:
    """host가 이 세션에 준 임시 폴더 안의 파일인지. 링크를 따라간 실제 대상으로 판정한다."""
    session = event.get("session_id")
    if host != "claude" or not isinstance(session, str) or not re.fullmatch(r"[0-9A-Za-z-]+", session):
        return False
    try:
        candidate = Path(raw).expanduser()
        target = (candidate if candidate.is_absolute() else cwd / candidate).resolve()
        base = Path(os.environ.get("CLAUDE_CODE_TMPDIR") or "/tmp").resolve() / f"claude-{os.getuid()}"
        parts = target.relative_to(base).parts
    except (OSError, RuntimeError, ValueError):
        return False
    # <임시 폴더>/claude-<uid>/<프로젝트>/<세션>/scratchpad/<파일>
    if len(parts) < 4 or parts[1] != session or parts[2] != "scratchpad":
        return False
    probe = target.parent
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    return branch.git_common_directory(probe) is None


def pre_tool(event: dict, root: Path, host: str) -> None:
    tool = paths.normalized_tool_name(event)
    data = event.get("tool_input") or {}
    command = str(data.get("command") or "")
    shell = tool in config.SHELL_TOOLS
    denial = _loader.load("pipeline").agent_call_denial(event, root, host)
    if denial:
        protocol.emit_denial(host, denial)
        return
    event_cwd = Path(str(event.get("cwd") or root))
    cwd = paths.shell_working_directory(event_cwd, data)
    operations = _loader.load("git_operations")
    formatting = _loader.load("formatting")
    trigger = formatting.invocation(command, event, host, cwd) if shell else None
    if trigger is not None:
        format_cwd, action = trigger
        denial = boundary.directory_denial(root, cwd) or boundary.directory_denial(root, format_cwd)
        if denial:
            protocol.emit_denial(host, denial)
            return
        formatting.require_for_trigger(root, event, host, action, format_cwd)
        return
    if shell:
        execution = operations.invocation_context(command, cwd)
        if execution is not None:
            cwd, invocation = execution
            denial = boundary.directory_denial(root, cwd)
            if denial:
                protocol.emit_denial(host, denial)
                return
            pipeline = _loader.load("pipeline")
            if invocation[0] in PIPELINE_RUNNER_ACTIONS and not pipeline.active():
                protocol.emit_denial(host, "오케스트레이션(orchest) 세션 전용 명령입니다. 이 세션에서는 사용하지 않습니다.")
                return
            if pipeline.active() and child_agent(event) and invocation[0] not in CHILD_RUNNER_ACTIONS:
                protocol.emit_denial(host, CHILD_GIT_DENIAL)
                return
            denial = (pipeline.verdict_denial(event, root, host, cwd) if invocation[0] == "verdict" else
                      pipeline.merge_denial(event, root, host, invocation[invocation.index("--review") + 1])
                      if invocation[0] == "complete" and "--review" in invocation[:-1] else None)
            if denial:
                protocol.emit_denial(host, denial)
                return
            denial = token_analysis_denial(event, root, host, invocation, operations)
            if denial:
                protocol.emit_denial(host, denial)
                return
            if invocation[0] in {"execute", "recover"}:
                if len(invocation) != 2:
                    protocol.emit_denial(host, "실행할 operation ID를 정확히 지정하세요.")
                    return
                operation = operations.load(root, invocation[1])
                if invocation[0] == "recover":
                    if operation["kind"] == "cleanup":
                        operations._loader.load("post_merge_cleanup").require_consent(root, operation, host, event)
                    elif not operation.get("authorized") or operation["kind"] != "completion":
                        protocol.emit_denial(host, "승인받아 시작한 동일 완료 작업만 복구할 수 있습니다.")
                    return
                if cwd.resolve() != Path(operation["cwd"]):
                    protocol.emit_denial(host, "승인 대상의 실제 실행 위치와 다릅니다. "
                        f"승인 위치={operation['cwd']}, 훅 확인 위치={cwd}. "
                        "host가 workdir를 생략할 때는 다음 명시적 경로 명령을 사용하세요: " + operations.command(operation))
                    return
                if operation["stage"] != "prepared":
                    protocol.emit_denial(host, f"operation={operation['id']}, stage={operation['stage']}: 이미 시작하거나 완료된 실행입니다. "
                        "show로 실제 결과를 확인하세요. 동일 Git 명령 전체를 재승인·반복하지 않습니다. "
                        "중단된 completion·cleanup 작업은 recover 가능 여부를 확인하세요.")
                    return
                operations.validate(root, operation)
                if operation["kind"] == "git":
                    # 승인과 실행 사이에 내용이 바뀌면 검토한 버전이 아니다.
                    denial = pipeline.commit_denial(root, [(item["root"], item["args"]) for item in operation["invocations"]])
                    if denial:
                        protocol.emit_denial(host, denial)
                        return
                    denial = git_denial(event, root, host, operation["command"], cwd)
                    if denial:
                        protocol.emit_denial(host, denial)
                        return
                message = "Git 작업 승인\n" + operation.get("command", "") + "\n작업 위치: " + str(cwd)
                context_path = state.session_path(branch.git_common_directory(root), host, paths.event_session_id(event), "branch-context")
                notice = _loader.load("branch_relations").transition(root, context_path, cwd) if context_path else ""
                if notice:
                    message += "\n" + notice
                if operation["kind"] == "completion":
                    evidence = operation["evidence"]
                    message += f"\n{evidence['source']} → {evidence['target']} ({evidence['strategy']})\n검증: {evidence['verification']}\n로컬 정리: {evidence['cleanup']}\n"
                    message += f"source: {evidence['source_head']}\ntarget: {evidence['target_head']}\n"
                    if evidence["cleanup"]:
                        message += f"재생성 가능한 산출물 정리 범위: {evidence['generated_cleanup_roots']}\n"
                    message += "\n".join(f"{key}: {operation['report'][key]}" for key in operations.review.REPORT_FIELDS)
                elif operation["kind"] == "relation":
                    message += f"\n관계 변경: {operation['action']} {operation['name']} → {operation.get('parent') or operation.get('new_name') or ''}"
                elif operation["kind"] == "asset-import":
                    message += (f"\n파일 반입: {operation['source']}\n→ {operation['worktree']}/{operation['destination']} "
                                f"({operation['size']:,} bytes, SHA-256 {operation['sha256']})\n새 파일만 복사하며 기존 파일을 덮어쓰지 않습니다.")
                elif operation["kind"] == "write-recovery":
                    message += f"\n결과 미확인 도구 정리: {operation['write_id']}\n종료 확인 근거: {operation['reason']}"
                elif operation["kind"] == "cleanup":
                    data = operation["cleanup"]
                    inventory = data.get("inventory") or {}
                    message += (f"\n사후 로컬 정리: {data['source']} → 직접 부모 {data['target']}"
                        f"\nsource HEAD: {data['source_head']}\nparent HEAD: {data['target_head']}"
                        f"\n삭제 worktree: {data['worktree']}\n앱 검증: {data['verification']}"
                        f"\n보존 파일: {list(inventory.get('files', {}))}"
                        f"\n재생성 가능한 제외 폴더: {inventory.get('generated_cleanup_roots', [])}"
                        "\n부모 파일·index를 변경하거나 병합·검증을 반복하지 않습니다. "
                        "commit 보존 ref와 private 파일 백업을 검증한 뒤 이 source만 삭제합니다.")
                if operations.resumable(root, operation, host, event):
                    operations.grant(root, operation, host, event)
                    protocol.emit_operation_resume(host, "Git 미실행을 확인한 동일 작업의 기존 승인으로 재예약했습니다.\n" + notice)
                elif host == "claude":
                    operations.grant(root, operation, host, event)
                    protocol.emit_operation_approval(host, message + "\n호스트 권한 요청에서 승인하세요.")
                elif approval.operation_allowed(event, cwd, host, command):
                    operations.grant(root, operation, host, event)
                    if notice:
                        protocol.emit_notice(host, notice)
                else:
                    protocol.emit_operation_approval(host, message + "\n명령 실행 승인으로 답하세요. 구현 승인은 별개입니다.")
                return
            if invocation[0] not in {"prepare", "review", "complete", "cleanup", "relation", "asset-import", "show", "graph", "writes", "write-recovery",
                                     "board", "board-set", "board-wait", "fingerprint", "verdict"}:
                protocol.emit_denial(host, "지원하지 않는 보호 실행기 동작입니다.")
            return
    if shell and paths.unsupported_workflow_invocation(command, root):
        protocol.emit_denial(host, "이전 branch workflow로 Git 승인을 우회할 수 없습니다. 일반 Git 명령을 사용하세요.")
        return
    if shell and paths.trusted_branch_workflow_action(command, root):
        protocol.emit_denial(host, "V4에서는 branch workflow 계약을 사용하지 않습니다. 일반 Git 명령의 대상·영향을 보고하고 승인받으세요.")
        return
    if shell:
        denial = boundary.command_denial(root, command, cwd)
        if denial:
            protocol.emit_denial(host, denial)
            return
    denied = paths.denied_targets(event, root)
    if denied:
        protocol.emit_denial(host, paths.denial_message(denied))
        return
    contexts = []
    raw_targets = paths.structured_targets(data) if tool in config.STRUCTURED_MUTATION_TOOLS else []
    if tool in {"apply_patch", "patch"}:
        raw_targets.extend(paths.patch_targets(command))
    if raw_targets and all(session_scratchpad(event, host, raw, cwd) for raw in raw_targets):
        return  # 저장소 밖 임시 파일이다. source·산출물 검사와 쓰기 예약의 대상이 아니다.
    for raw in raw_targets:
        context = paths.repository_target(root, raw, cwd)
        if context is None:
            protocol.emit_denial(host, f"현재 프로젝트의 worktree 밖에 있는 변경 대상입니다: {raw}")
            return
        denial = protected_path(*context, host, event, selecting=True)
        if not denial and context[1].startswith(artifacts.artifact_sessions_prefix(host)):
            denial = (artifacts.artifact_layout_denial(*context, host)
                      or _loader.load("pipeline").artifact_write_denial(event, host, *context)
                      or approval.plan_lock_denial(event, context[0], host, context[0] / context[1]))
        if denial:
            protocol.emit_denial(host, denial)
            return
        contexts.append(context)
    if shell:
        if paths.has_non_git_shell_mutation(command):
            protocol.emit_denial(host, "파일 변경은 대상이 명확한 Edit/Write/apply_patch 도구를 사용하세요."
                + (" 이미지·폰트 같은 바이너리 반입은 보호 실행기의 `asset-import --from <원본> --to <src 또는 public 아래 새 파일>`로 준비해 승인받습니다."
                   if _loader.load("pipeline").active() else ""))
            return
        for raw in paths.shell_redirect_targets(command):
            target = paths.resolved_shell_target(root, data, raw)
            if target is None:
                protocol.emit_denial(host, "리다이렉션 대상이 명확하지 않습니다.")
                return
            context = paths.repository_target(root, str(target))
            if context:
                protocol.emit_denial(host, protected_path(*context, host, event) or "파일 변경은 구조화된 쓰기 도구를 사용하세요.")
                return
        if branch._git_commands(command):
            denial = git_denial(event, root, host, command, cwd)
            if denial:
                protocol.emit_denial(host, denial)
                return
        formatting.require_before_validation(root, event, host, command, cwd)
    denial = bind_artifacts(event, root, host, contexts)
    if denial:
        protocol.emit_denial(host, denial)
        return
    if tool in config.STRUCTURED_MUTATION_TOOLS and approval.implementation_gate_required(event, root):
        role = os.environ.get(config.INJECT_ROLE_ENV, "")
        # 파이프라인 세션의 source 쓰기는 호출 주체로 판정한다(아래 pipeline.source_denial).
        if role and role not in branch.RUNTIME_CONTRACT["capabilities"]["source_write"] and not _loader.load("pipeline").active():
            protocol.emit_denial(host, f"{role} 역할은 source를 변경할 수 없습니다. Git 변경 권한과 구현 역할은 별개입니다.")
            return
        if not contexts:
            protocol.emit_denial(host, "구조화된 쓰기의 변경 대상 파일 경로를 확인할 수 없습니다.")
            return
        targets = list(dict.fromkeys(location for location, relative in contexts
                                     if not relative.startswith(config.ARTIFACT_SESSIONS_PREFIXES)))
        denial = _loader.load("pipeline").source_denial(event, root, host, targets)
        if denial:
            protocol.emit_denial(host, denial)
            return
        for target in targets:
            denial = approval.implementation_gate_denial(event, target, host)
            if denial:
                protocol.emit_denial(host, denial)
                return
    categories = paths.protected_operation_categories(command) if shell else ()
    if categories and child_agent(event) and _loader.load("pipeline").active():
        protocol.emit_denial(host, CHILD_GIT_DENIAL)
        return
    if categories:
        denial = _loader.load("pipeline").commit_denial(
            root, [(item.root, item.arguments) for item in branch.git_invocations(root, command, cwd) or ()])
        if denial:
            protocol.emit_denial(host, denial)
            return
        operation = operations.prepare_git(root, cwd, command, host, event)
        # PreToolUse cannot hold a lock across native execution. Route through
        # the bundled runner instead of claiming this check closes that race.
        # 마지막 줄은 그대로 복사해 실행한다. 안내는 그 앞에 둔다.
        protocol.emit_denial(host, "Git 변경은 승인 후 실제 실행 직전에 재검사하는 보호 실행기를 사용하세요. "
            f"다음부터는 raw Git을 먼저 실행하지 말고 보호 실행기의 `prepare --host {host} --command '<git 명령>'`으로 준비합니다."
            + (" 작업 branch·worktree는 부모 관계까지 함께 기록하는 `relation --action create`로 만드세요."
               if any(item.arguments[:2] == ("worktree", "add") for item in branch.git_invocations(root, command, cwd) or ()) else "") + "\n"
            + "작업 위치: " + str(cwd) + "\n보호 실행: " + operations.command(operation))
        return
    artifacts.reserve_binding(event, root, host)
    if contexts:
        operations.reserve_write(root, event, host, [target for target, _ in contexts])
    elif shell and not branch._git_commands(command):
        reads = {"cd", "cat", "head", "tail", "sed", "rg", "grep", "ls", "pwd", "find", "wc", "which", "type", "ps", "file",
                 "shasum", "sha1sum", "sha256sum", "sha512sum", "md5", "md5sum", "od", "cmp", "stat"}
        commands = branch.shell_command_contexts(command, cwd) or ()
        if any(Path(words[0]).name not in reads and not _xxd_reads(words) for _, words in commands):
            operations.reserve_write(root, event, host, [location for location, _ in commands])
    formatting.record_before(root, event, host, contexts)
    common = branch.git_common_directory(root)
    context_path = state.session_path(common, host, paths.event_session_id(event), "branch-context")
    if context_path:
        notice = _loader.load("branch_relations").transition(root, context_path, contexts[0][0] if contexts else cwd)
        if notice:
            protocol.emit_notice(host, notice)
