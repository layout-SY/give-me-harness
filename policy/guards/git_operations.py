"""Approve immutable operations, then recheck under a short execution lock.

Hosts do not need to rewrite tool input: raw Git mutations are prepared by the
hook and executed via this exact bundled entrypoint. No shell is evaluated here.
The lock exists only while a process is changing Git, never for a session's life.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path
from types import ModuleType

_path = Path(__file__).with_name("runtime_loader.py")
_loader = ModuleType("operations_loader")
_loader.__file__ = str(_path)
exec(compile(_path.read_bytes(), str(_path), "exec"), _loader.__dict__)
relations = _loader.load("branch_relations")
review = _loader.load("integration_review")
config = relations.config
git, state = relations.git, relations.state
storage = _loader.load("worktree_storage")


def operation_path(root: Path, identifier: str) -> Path:
    if not re.fullmatch(r"[a-f0-9]{32}", identifier):
        raise RuntimeError("올바르지 않은 실행 기록 ID입니다.")
    return relations.directory(root) / "operations" / (identifier + ".json")


def load(root: Path, identifier: str) -> dict:
    value = state.read(operation_path(root, identifier))
    if not value or value.get("repository") != str(git.git_common_directory(root)):
        raise RuntimeError("현재 프로젝트의 실행 기록이 아닙니다.")
    return value


def stored_record(root: Path, identifier: str) -> dict:
    """show 대상: 실행 기록 또는 review 근거."""
    value = state.read(operation_path(root, identifier)) or state.read(relations.directory(root) / "reviews" / (identifier + ".json"))
    if not value or value.get("repository") != str(git.git_common_directory(root)):
        raise RuntimeError("현재 프로젝트의 실행 기록이 아닙니다.")
    return value


def detail_hint(root: Path, identifier: str) -> str:
    return (f"전체 기록: show {identifier} --detail. 저장 위치는 "
            f"{relations.directory(root)}의 operations/ 또는 reviews/ 아래 {identifier}.json입니다.")


def shrink(value):
    """작업 변경 snapshot의 staged·unstaged 전체 diff를 파일 이름으로 줄인다."""
    if isinstance(value, dict):
        if {"files", "index", "unstaged"} <= set(value) and isinstance(value["files"], dict):
            return {"files": sorted(value["files"])}
        return {key: shrink(item) for key, item in value.items()}
    if isinstance(value, list):
        return [shrink(item) for item in value]
    return value


def brief(root: Path, record: dict) -> dict:
    """출력용 요약. 저장한 기록·fingerprint는 바꾸지 않는다. 근거 전체는 show --detail로 본다."""
    if "evidence_digest" in record and "participants" in record:
        return {**review.summary(record), "detail": detail_hint(root, record["id"])}
    result = dict(record)
    if isinstance(result.get("evidence"), dict):
        result["evidence"] = review.summary(result["evidence"], compact=True)
    if isinstance(result.get("graph"), dict):
        result["graph"] = {"revision": result["graph"].get("revision"), "nodes": len(result["graph"].get("nodes") or {})}
    result = shrink(result)
    result["detail"] = detail_hint(root, record["id"])
    return result


def save(root: Path, operation: dict) -> dict:
    state.write(operation_path(root, operation["id"]), operation)
    return operation


def base(root: Path, cwd: Path, kind: str) -> dict:
    if not git.same_git_repository(root, cwd):
        raise RuntimeError("현재 프로젝트 밖에서 Git 작업을 준비할 수 없습니다.")
    return {"version": 1, "id": uuid.uuid4().hex, "repository": str(git.git_common_directory(root)),
            "cwd": str(cwd.resolve()), "kind": kind, "created_at": time.time(), "stage": "prepared"}


def command(operation: dict) -> str:
    return "cd -- " + shlex.quote(operation["cwd"]) + " && " + shlex.join(
        [sys.executable, "-I", str(Path(__file__).resolve()), "execute", operation["id"]])


def invocation_context(value: str, cwd: Path) -> tuple[Path, list[str]] | None:
    if "git_operations.py" not in value:
        return None
    try:
        lexer = shlex.shlex(value.strip(), posix=True, punctuation_chars=";&|()<>\n")
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        lexer.commenters = ""
        words = list(lexer)
    except ValueError:
        raise RuntimeError("보호 실행 명령의 인용을 확인하세요.")
    if words and words[0] == "cd":
        prefix = 3 if len(words) > 1 and words[1] == "--" else 2
        contexts = git.shell_command_contexts(value, cwd)
        if (len(words) <= prefix or words[prefix] != "&&" or contexts is None or len(contexts) != 2
                or contexts[0][1] != tuple(words[:prefix]) or contexts[1][1] != tuple(words[prefix + 1:])):
            raise RuntimeError("보호 실행은 리터럴 cd 경로 뒤에 &&로 실행기 하나만 연결하세요.")
        cwd, words = contexts[1][0], words[prefix + 1:]
    if any(word and all(char in ";&|()<>\n" for char in word) for word in words):
        raise RuntimeError("보호 실행기는 추가 명령·리다이렉션 없이 호출하세요.")
    if (len(words) >= 4 and Path(words[0]).name.startswith("python") and words[1] == "-I"
            and (cwd / words[2]).resolve() == Path(__file__).resolve()):
        return cwd, words[3:]
    raise RuntimeError("현재 bundle의 git_operations.py를 python -I로 직접 실행하세요. 리터럴 cd 경로 && 접두부는 허용합니다.")


def invocation(value: str, cwd: Path | None = None) -> list[str] | None:
    parsed = invocation_context(value, cwd or Path.cwd())
    return parsed[1] if parsed else None


def prepare_git(root: Path, cwd: Path, value: str, host: str, event: dict) -> dict:
    boundary = _loader.load("project_boundary")
    denial = boundary.command_denial(root, value, cwd)
    if denial:
        raise RuntimeError(denial)
    contexts = git.shell_command_contexts(value, cwd)
    invocations = git.git_invocations(root, value, cwd)
    if not invocations or contexts is None or any(Path(words[0]).name not in {"git", "cd"} for _, words in contexts):
        raise RuntimeError("실행할 Git 명령만 명시하세요. 셸 스크립트·동적 wrapper는 지원하지 않습니다.")
    lexer = shlex.shlex(value, posix=True, punctuation_chars=";&|<>")
    lexer.whitespace_split = True
    if any(word in {";", "||", "|", "&", ">", "<", ">>", "<<"} for word in lexer):
        raise RuntimeError("Git 실행은 단일 명령 또는 순서가 명확한 &&·개행 목록으로 준비하세요.")
    denial = _loader.load("shared_git").git_denial(event, root, host, value, cwd)
    if denial:
        raise RuntimeError(denial)
    for item in invocations:
        args = item.arguments
        if args[0] == "worktree" and len(args) > 1 and args[1] in {"remove", "prune", "repair", "move", "lock", "unlock"}:
            raise RuntimeError("worktree 삭제·이동은 경로와 보존 조건을 확인하는 완료 정리 절차를 사용하세요.")
        if args[0] == "push" and any(arg in {"--all", "--mirror", "--tags"} or "*" in arg for arg in args):
            raise RuntimeError("승인할 push source:target refspec을 각각 명시하세요.")
        if args[0] in {"commit", "add"} and any(arg.startswith("--pathspec-from-file") for arg in args):
            raise RuntimeError("stage·commit 경로를 간접 파일 대신 직접 명시하세요.")
    operation = base(root, cwd, "git")
    operation.update(command=value, invocations=[{"root": str(item.root), "cwd": str(item.working_directory or item.root), "args": list(item.arguments)} for item in invocations],
        fingerprint=_loader.load("approval_policy").operation_fingerprint(cwd, value))
    operation["worktree_destinations"] = [
        str(target) if (target := storage.git_destination(root, item.working_directory or item.root, item.arguments)) else None
        for item in invocations]
    # Repeated preparation of the same still-pending operation does not create
    # another approval question. Completed operations get a fresh execution ID.
    identity = [operation["repository"], str(cwd), operation["fingerprint"]]
    if any(operation["worktree_destinations"]):
        # 같은 명령 문자열이라도 symlink의 실제 목적지가 달라지면 새 승인이다.
        identity.append(operation["worktree_destinations"])
    operation["id"] = relations.digest(identity)[:32]
    previous = state.read(operation_path(root, operation["id"]))
    if previous and previous.get("stage") == "prepared":
        return previous
    if previous:
        operation["id"] = uuid.uuid4().hex
    return save(root, operation)


def reserve_write(root: Path, event: dict, host: str, locations: list[Path]) -> None:
    protocol = _loader.load("event_protocol")
    call = protocol.tool_call_id(event)
    if not call:
        raise RuntimeError("변경 도구의 실행 ID를 확인할 수 없습니다.")
    with state.locked(relations.directory(root) / "locks/git.lock"):
        for location in set(locations):
            identifier = relations.digest([host, event.get("session_id"), call, str(location)])
            record = {"host": host, "session": event.get("session_id"), "call": call, "worktree": str(location), "created_at": time.time()}
            agent = event.get("agent_id")
            if isinstance(agent, str) and agent:
                record["agent"] = agent  # 하위 에이전트가 끝날 때 그 기록과 대조한다.
            # 정체를 확인할 수 없는 에이전트의 예약이 두 번 남았다. 다음 조사에 쓸 근거를 함께 남긴다.
            command = (event.get("tool_input") or {}).get("command")
            record.update({key: value for key, value in (
                ("tool", event.get("tool_name")), ("command", command[:200] if isinstance(command, str) else None),
                ("agent_type", event.get("agent_type")), ("transcript", event.get("transcript_path")))
                if isinstance(value, str) and value})
            state.write(relations.directory(root) / "writes" / (identifier + ".json"), record)


def complete_write(root: Path, event: dict, host: str) -> None:
    protocol = _loader.load("event_protocol")
    if protocol.tool_outcome(event) is None:
        return  # Unknown is not success; recovery explicitly verifies it.
    call = protocol.tool_call_id(event)
    for path in (relations.directory(root) / "writes").glob("*.json"):
        pending = state.read(path)
        if pending.get("host") == host and pending.get("session") == event.get("session_id") and pending.get("call") == call:
            path.unlink(missing_ok=True)


def prepare_write_recovery(root: Path, cwd: Path, identifier: str, reason: str) -> dict:
    if not re.fullmatch(r"[a-f0-9]{64}", identifier) or not reason.strip():
        raise RuntimeError("결과 미확인 도구 ID와 실제 종료를 확인한 근거를 명시하세요.")
    pending = state.read(relations.directory(root) / "writes" / (identifier + ".json"))
    if not pending:
        raise RuntimeError("미확인 도구 실행 기록이 없습니다.")
    location = Path(pending["worktree"])
    if not git.same_git_repository(root, location):
        raise RuntimeError("다른 프로젝트의 실행 기록입니다.")
    operation = base(root, cwd, "write-recovery")
    operation.update(write_id=identifier, pending=pending, reason=reason,
                     snapshot={"head": git.head(location), "changes": relations.content_snapshot(location, logs=True)})
    operation["fingerprint"] = relations.digest(operation)
    return save(root, operation)


ASSET_SUFFIXES = {".png": (b"\x89PNG",), ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",), ".gif": (b"GIF8",),
                  ".webp": (b"RIFF",), ".avif": (), ".ico": (b"\x00\x00\x01\x00",), ".svg": (), ".woff": (b"wOFF",),
                  ".woff2": (b"wOF2",), ".ttf": (), ".otf": (b"OTTO",), ".mp3": (), ".mp4": (), ".webm": (), ".pdf": (b"%PDF",),
                  ".glb": (b"glTF",), ".lottie": ()}
ASSET_ROOTS = ("src", "public")


def asset_content(source: Path) -> bytes:
    if not source.is_absolute() or source.is_symlink() or not source.is_file():
        raise RuntimeError(f"반입할 원본은 절대 경로의 일반 파일이어야 합니다: {source}")
    return source.read_bytes()


def asset_destination(root: Path, worktree: Path, raw: str) -> Path:
    """worktree의 src·public 아래 새 파일만 허용한다. 중간 경로의 링크로 벗어날 수 없다."""
    message = f"반입 위치는 현재 worktree의 src/ 또는 public/ 아래 상대 경로여야 합니다: {raw}"
    relative = Path(raw)
    if relative.is_absolute() or ".." in relative.parts or len(relative.parts) < 2 or relative.parts[0] not in ASSET_ROOTS:
        raise RuntimeError(message)
    target = worktree / relative
    if target.resolve() != worktree.resolve() / relative or _loader.load("project_boundary").foreign_repository(root, target):
        raise RuntimeError(message)
    if target.is_symlink() or target.exists():
        raise RuntimeError(f"이미 있는 파일입니다. 반입은 새 파일만 만듭니다: {raw}")
    return target


def prepare_asset_import(root: Path, cwd: Path, source_value: str, destination: str) -> dict:
    worktree = _loader.load("tool_paths").git_top_level(cwd)
    if worktree is None or not git.same_git_repository(root, worktree):
        raise RuntimeError("반입할 worktree를 작업 위치로 두고 실행하세요.")
    source = Path(source_value).expanduser()
    content = asset_content(source)
    asset_destination(root, worktree, destination)
    suffix = Path(destination).suffix.lower()
    if suffix not in ASSET_SUFFIXES or source.suffix.lower() != suffix:
        raise RuntimeError("원본과 반입 위치의 확장자가 같고 다음 중 하나여야 합니다: " + ", ".join(sorted(ASSET_SUFFIXES)))
    if ASSET_SUFFIXES[suffix] and not content.startswith(ASSET_SUFFIXES[suffix]):
        raise RuntimeError(f"파일 내용이 {suffix} 형식이 아닙니다: {source}")
    import hashlib
    operation = base(root, cwd, "asset-import")
    operation.update(source=str(source), worktree=str(worktree), destination=Path(destination).as_posix(), size=len(content),
                     sha256=hashlib.sha256(content).hexdigest(), branch=git.current_branch(worktree))
    operation["fingerprint"] = relations.digest(operation)
    return save(root, operation)


def validated_asset(root: Path, operation: dict) -> tuple[Path, bytes]:
    import hashlib
    content, worktree = asset_content(Path(operation["source"])), Path(operation["worktree"])
    if hashlib.sha256(content).hexdigest() != operation["sha256"]:
        raise RuntimeError("승인 후 반입할 원본의 내용이 달라졌습니다. 다시 준비하세요.")
    if git.current_branch(worktree) != operation["branch"]:
        raise RuntimeError("승인 후 반입할 worktree의 branch가 달라졌습니다. 다시 준비하세요.")
    return asset_destination(root, worktree, operation["destination"]), content


def apply_asset_import(root: Path, operation: dict) -> None:
    assert_idle(root, [Path(operation["worktree"])])
    target, content = validated_asset(root, operation)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        try:
            stream.write(content)
        except OSError:
            target.unlink()  # 방금 만든 불완전한 파일만 지운다. 남기면 같은 승인 작업을 다시 실행할 수 없다.
            raise


def prepare_cleanup(root: Path, cwd: Path, source: str, target: str) -> dict:
    return _loader.load("post_merge_cleanup").prepare(root, cwd, source, target)


def prepare_completion(root: Path, cwd: Path, evidence: dict, report: dict) -> dict:
    review.require_report(evidence, report)
    if evidence["repository"] != str(git.git_common_directory(root)):
        raise RuntimeError("검토한 저장소와 현재 Git common directory가 다릅니다. 해당 프로젝트에서 재검토하세요.")
    if not review.current(root, evidence):
        raise RuntimeError(review.change_message(root, evidence))
    allowed = set(git.RUNTIME_CONTRACT["git"]["validation_commands"])
    if any(value not in allowed for value in evidence["verification"]):
        raise RuntimeError("프로젝트에 등록된 검증 명령을 사용하세요.")
    targets = relations.branch_worktrees(root, evidence["target"])
    sources = relations.branch_worktrees(root, evidence["source"])
    if len(targets) > 1 or len(sources) > 1:
        raise RuntimeError("source·target이 여러 worktree에 checkout되어 있습니다. 실제 실행 위치를 정리하세요.")
    target = targets[0] if targets else cwd
    operation = base(root, cwd, "completion")
    operation.update(evidence=evidence, report=report, target_worktree=str(target),
                     source_worktree=str(sources[0]) if sources else None,
                     fingerprint=relations.digest([evidence, report, str(target), [str(item) for item in sources]]))
    operation["target_before"] = {"branch": git.current_branch(target), "head": git.head(target),
                                  "changes": relations.content_snapshot(target)}
    operation["fingerprint"] = relations.digest([operation["fingerprint"], operation["target_before"]])
    return save(root, operation)


def prepare_relation(root: Path, cwd: Path, action: str, name: str, parent: str | None, fork: str | None,
                     purpose: str = "", new_name: str | None = None, worktree: str | None = None) -> dict:
    if action not in {"register", "create", "rename", "reparent", "cancel", "retire"}:
        raise RuntimeError("지원하지 않는 관계 변경입니다.")
    if action == "create":
        worktree = str(storage.destination(root, cwd, worktree if worktree is not None else str(storage.default_destination(name))))
    graph = relations.read(root)
    operation = base(root, cwd, "relation")
    operation.update(action=action, name=name, parent=parent, fork=fork, purpose=purpose,
                     new_name=new_name, worktree=worktree, graph=graph,
                     refs={item["name"]: relations.oid(root, item["name"]) for item in graph["nodes"].values() if not item.get("deleted")})
    # Include unregistered branches too. User confirms parentage based on these
    # exact commits, not on a stale session assignment or branch naming scheme.
    operation["refs"].update({ref: relations.oid(root, ref) for ref in (name, parent) if ref})
    operation["fingerprint"] = relations.digest(operation)
    return save(root, operation)


def validate(root: Path, operation: dict) -> None:
    if operation["kind"] == "cleanup":
        _loader.load("post_merge_cleanup").validate(root, operation)
    elif operation["kind"] == "git":
        targets = [str(target) if (target := storage.git_destination(root, Path(item["cwd"]), item["args"])) else None
                   for item in operation["invocations"]]
        if targets != operation.get("worktree_destinations", [None] * len(targets)):
            raise RuntimeError("승인 후 worktree 생성 경로가 변경되었습니다. 다시 준비하세요.")
        actual = _loader.load("approval_policy").operation_fingerprint(Path(operation["cwd"]), operation["command"])
        if actual != operation["fingerprint"]:
            raise RuntimeError("승인 후 관련 Git 변경이 달라졌습니다. 재검토·재승인이 필요합니다.")
    elif operation["kind"] == "completion":
        if not review.current(root, operation["evidence"]):
            raise RuntimeError(review.change_message(root, operation["evidence"])
                + f"\noperation={operation['id']}, stage={operation['stage']}. 이전 실행·검증 결과는 show로 확인하세요.")
        relations.completion_check(root, relations.read(root), operation["evidence"]["source"], operation["evidence"]["target"])
        target = Path(operation["target_worktree"])
        if operation["target_before"] != {"branch": git.current_branch(target), "head": git.head(target), "changes": relations.content_snapshot(target)}:
            raise RuntimeError("승인 후 통합 worktree의 실제 변경이 달라졌습니다.")
    elif operation["kind"] == "relation":
        if operation["action"] == "create":
            target = storage.destination(root, Path(operation["cwd"]), operation["worktree"])
            if str(target) != operation["worktree"]:
                raise RuntimeError("승인 후 worktree 생성 경로가 변경되었습니다. 다시 준비하세요.")
        if relations.read(root) != operation["graph"] or any(relations.oid(root, ref) != head for ref, head in operation["refs"].items()):
            raise RuntimeError("승인 후 브랜치 관계 또는 commit이 변경되었습니다.")
    elif operation["kind"] == "asset-import":
        validated_asset(root, operation)
    elif operation["kind"] == "write-recovery":
        pending = state.read(relations.directory(root) / "writes" / (operation["write_id"] + ".json"))
        location = Path(operation["pending"]["worktree"])
        if pending != operation["pending"] or operation["snapshot"] != {"head": git.head(location), "changes": relations.content_snapshot(location, logs=True)}:
            raise RuntimeError("종료 확인 후 도구 기록 또는 변경이 달라졌습니다. 복구 근거를 재검토하세요.")


def consent_path(root: Path, host: str, event: dict) -> Path | None:
    return state.session_path(git.git_common_directory(root), host,
        _loader.load("tool_paths").event_session_id(event), "operation-consent")


def consent_context(root: Path, host: str, event: dict) -> dict:
    return {"host": host, "assignment": os.environ.get("ASAN_AGENT_POLICY_ASSIGNMENT", ""),
            "session": _loader.load("tool_paths").event_session_id(event),
            "epoch": state.read(consent_path(root, host, event)).get("epoch", 0)}


def revoke_consent(root: Path, host: str, event: dict) -> None:
    path = consent_path(root, host, event)
    with state.locked(relations.directory(root) / "locks/git.lock"):
        state.write(path, {"epoch": state.read(path).get("epoch", 0) + 1})


def resumable(root: Path, operation: dict, host: str, event: dict) -> bool:
    """미실행 Git만 재예약한다. Claude의 승인 전 grant는 승인 근거가 아니다."""
    authorized = operation.get("authorized", {})
    context = consent_context(root, host, event)
    if (operation.get("kind") != "git" or operation.get("stage") != "prepared"
            or operation.get("results") or authorized.get("fingerprint") != operation["fingerprint"]
            or context["session"] == "missing-session-id" or authorized.get("consent") != context):
        return False
    validate(root, operation)
    return True


def grant(root: Path, operation: dict, host: str, event: dict) -> None:
    # This is an operation execution reservation, not a branch owner/claim.
    state.write(operation_path(root, operation["id"]).with_suffix(".grant.json"),
        {"fingerprint": operation["fingerprint"], "host": host, "event": event,
         "assignment": os.environ.get("ASAN_AGENT_POLICY_ASSIGNMENT", ""),
         "created_at": time.time(), "cwd": operation["cwd"],
         "consent": consent_context(root, host, event)})


def run(root: Path, args: list[str]) -> subprocess.CompletedProcess:
    result = subprocess.run(["git", *args], cwd=root, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or f"Git 실패: {result.returncode}")
    return result


def pin(root: Path, operation: dict, label: str, head: str) -> None:
    ref = f"refs/asan-policy/integrations/{operation['id']}/{label}"
    existing = git._output(root, "rev-parse", "--verify", ref)
    if existing and existing != head:
        raise RuntimeError("보존 ref가 다른 commit을 가리킵니다. 실행 기록을 확인하세요.")
    if not existing:
        run(root, ["update-ref", ref, head, "0" * len(head)])


def apply_relation(root: Path, operation: dict) -> None:
    graph = relations.read(root)
    action, name = operation["action"], operation["name"]
    node = relations.named(graph, name)
    if action == "create":
        parent = relations.named(graph, operation["parent"] or "")
        if not parent or relations.oid(root, name):
            raise RuntimeError("등록된 직접 부모와 사용하지 않는 새 브랜치 이름이 필요합니다.")
        if operation["fork"] != relations.require_live(root, parent):
            raise RuntimeError("새 작업은 승인한 부모의 현재 commit에서 분기하세요.")
        candidate = operation.get("worktree")
        if not candidate:
            raise RuntimeError("병렬 작업 생성에는 별도 linked worktree 경로를 명시하세요.")
        destination = storage.destination(root, Path(operation["cwd"]), candidate)
        run(root, ["worktree", "add", "-b", name, str(destination), operation["fork"]])
    if action in {"create", "register"}:
        node = relations.register(root, graph, name, operation["parent"], operation["fork"], operation["purpose"])
        pin(root, operation, "fork", node["fork_commit"])
    else:
        if not node:
            raise RuntimeError("등록된 브랜치를 확인할 수 없습니다.")
        if action == "retire":
            if relations.oid(root, name) or not node.get("resolution") or relations.unfinished(root, graph, node["id"]):
                raise RuntimeError("삭제가 확인되고 완료·취소 기록과 미처리 자식이 없는 브랜치만 퇴역할 수 있습니다.")
            node["deleted"] = True
        else:
            relations.require_live(root, node)
        if action == "rename":
            new_name = operation["new_name"]
            if not new_name or relations.named(graph, new_name) or relations.oid(root, new_name):
                raise RuntimeError("이미 사용 중이거나 잘못된 새 브랜치 이름입니다.")
            run(root, ["branch", "-m", name, new_name])
            node.setdefault("history", []).append({"kind": "rename", "name": name, "at": time.time()})
            node.update(name=new_name, birth=relations.birth(root, new_name), revision=node["revision"] + 1)
        elif action == "reparent":
            parent = relations.named(graph, operation["parent"] or "")
            if not parent:
                raise RuntimeError("새 직접 부모를 등록하세요.")
            relations.reparent(root, graph, node, parent, operation["fork"])
        elif action == "cancel":
            if relations.unfinished(root, graph, node["id"]):
                raise RuntimeError("미처리 하위 작업을 먼저 취소·보존하거나 부모를 변경하세요.")
            snapshot = relations.node_snapshot(root, node)
            pin(root, operation, "preserved", snapshot["head"])
            # Preserve all dirty evidence, including untracked contents, before
            # removing this task as a dependency. Branch and worktree stay intact.
            operation["preserved"] = {str(path): archive(root, path, operation) for path in relations.branch_worktrees(root, name)}
            node["resolution"] = {"kind": "cancelled", "snapshot": snapshot, "operation": operation["id"]}
    relations.save(root, graph)


def assert_idle(root: Path, locations: list[Path]) -> None:
    for path in (relations.directory(root) / "writes").glob("*.json"):
        pending = state.read(path)
        if any(Path(pending["worktree"]) == location for location in locations):
            raise RuntimeError("해당 worktree에 실행 중이거나 결과 미확인인 변경 도구가 있습니다: " + path.stem)


def merge(root: Path, operation: dict) -> None:
    evidence = operation["evidence"]
    source, target = evidence["source"], evidence["target"]
    target_path = Path(operation["target_worktree"])
    source_paths = relations.branch_worktrees(root, source)
    assert_idle(root, [target_path, *source_paths])
    for path in [target_path, *source_paths]:
        if relations.content_snapshot(path)["files"]:
            files = relations.content_snapshot(path)["files"]
            raise RuntimeError(f"병합 전 미커밋 변경이 있습니다: {path}\n파일: {', '.join(files)}\n"
                "다른 작업의 stage·commit·stash·복원은 자동 수행하지 않습니다. "
                "병합이 아직 필요하면 해당 작업 완료를 기다리거나 사용자에게 보존 방식을 확인하세요. "
                "이미 직접 부모에 포함된 작업의 삭제만 원하면 cleanup --source <branch> --target <직접 부모>를 사용하세요.")
    if git._output(target_path, "ls-files", "-u"):
        raise RuntimeError("미해결 Git 충돌이 있습니다.")
    if git.current_branch(target_path) != target:
        run(target_path, ["switch", target])
    for label in ("source", "target"):
        pin(root, operation, label, evidence[label + "_head"])
    operation["stage"] = "merging"
    save(root, operation)
    args = ["merge", "--ff-only", evidence["source_head"]] if evidence["strategy"] == "ff-only" else [
        "merge", "--no-ff", "--no-edit", "-m", f"merge: {source} 작업을 {target}에 통합", evidence["source_head"]]
    run(target_path, args)
    verify_result(root, operation)


def verify_result(root: Path, operation: dict) -> None:
    evidence = operation["evidence"]
    result = relations.oid(root, evidence["target"])
    target_path = Path(operation["target_worktree"])
    if git._output(target_path, "ls-files", "-u") or not git.is_ancestor(root, evidence["source_head"], result):
        raise RuntimeError("실제 통합 결과를 확인할 수 없습니다. 병합을 되돌리지 않고 기록을 보존합니다.")
    parents = git._output(root, "rev-list", "--parents", "-n", "1", result).split()[1:]
    expected = result == evidence["source_head"] if evidence["strategy"] == "ff-only" else parents == [evidence["target_head"], evidence["source_head"]]
    # Already contained but explicitly completed children still need a durable
    # completion request; an unchanged target is a verified no-op integration.
    expected = expected or result == evidence["target_head"] and git.is_ancestor(root, evidence["source_head"], evidence["target_head"])
    if not expected:
        raise RuntimeError("실제 병합 commit이 승인한 source·target·전략과 다릅니다.")
    operation.update(stage="merged", result=result)
    pin(root, operation, "result", result)
    graph = relations.read(root)
    node = graph["nodes"][evidence["source_id"]]
    if node.get("resolution") and node["resolution"].get("operation") != operation["id"]:
        reviewed = evidence["snapshot"][node["id"]]["relation"].get("resolution")
        if node["resolution"] != reviewed:
            raise RuntimeError("검토 이후의 다른 완료·취소 기록을 덮어쓸 수 없습니다. 이 실행 결과를 별도로 대조하세요.")
    node["resolution"] = {"kind": "merged", "source_head": evidence["source_head"], "target_head": evidence["target_head"],
                          "result": result, "operation": operation["id"], "verification": "pending",
                          "target_id": evidence["target_id"], "fork_commit": node["fork_commit"],
                          "source_name": evidence["source"], "target_name": evidence["target"]}
    integrations = node.setdefault("integrations", [])
    if not any(item["operation"] == operation["id"] for item in integrations):
        integrations.append(dict(node["resolution"]))
    relations.save(root, graph)
    save(root, operation)


def archive(root: Path, candidate: Path, operation: dict, *, mirror: bool = True) -> dict:
    """Immutable operation evidence plus the existing non-deleting log mirror."""
    files = set(relations.content_snapshot(candidate, logs=True)["files"])
    for host in git.RUNTIME_CONTRACT["hosts"].values():
        log_root = candidate / host["artifact_root"]
        if log_root.is_symlink():
            raise RuntimeError("로그 보존 대상이 심볼릭 링크입니다.")
        if log_root.exists():
            files.update(str(path.relative_to(candidate)) for path in log_root.rglob("*") if path.is_file() or path.is_symlink())
    manifest = {}
    import hashlib
    for relative in sorted(files):
        path = candidate / relative
        if path.is_symlink() or not path.resolve().is_relative_to(candidate.resolve()):
            raise RuntimeError("보존할 파일이 외부 경로를 가리킵니다: " + relative)
        content = path.read_bytes() if path.is_file() else b"<absent>"
        checksum = hashlib.sha256(content).hexdigest()
        destination = relations.directory(root) / "archives" / operation["id"] / "objects" / checksum
        if not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
        if destination.read_bytes() != content:
            raise RuntimeError("보존된 파일 검증에 실패했습니다.")
        manifest[relative] = checksum
    # Reuse the central collector; no deletion/staging/committing of central logs.
    if mirror and any(name.startswith(config.ARTIFACT_SESSIONS_PREFIXES) for name in files):
        environment = dict(os.environ)
        environment.pop("ASAN_AGENT_POLICY_ASSIGNMENT", None)
        environment["ASAN_AGENT_POLICY_PROJECT_PATH"] = str(candidate)
        result = subprocess.run(["{{CENTRAL_ROOT}}/bin/agent-policy", "collect-logs", "--project", "{{PROJECT_ID}}", "--channel", "all", "--quiet"],
            cwd=root, env=environment, text=True, capture_output=True, timeout=60)
        if result.returncode:
            raise RuntimeError("중앙 로그 보존 실패: " + result.stderr)
    return {"files": manifest, "changes": relations.content_snapshot(candidate, logs=True)}


# 명령 하나의 제한 시간(초). 직렬 테스트도 끝나도록 넉넉히 두고, 끝나지 않는 프로세스만 정리한다.
VERIFICATION_LIMIT = 1800


def run_verification(value: str, cwd: Path, limit: float = VERIFICATION_LIMIT) -> dict:
    """검증 명령과 그 자식 프로세스를 한 묶음으로 실행한다. 중단되거나 시간을 넘기면 묶음 전체를 끝낸다."""
    process = subprocess.Popen(shlex.split(value), cwd=cwd, text=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, start_new_session=True)

    def stop() -> None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            process.kill()

    def interrupted(number, _frame):
        raise SystemExit(128 + number)

    previous = {number: signal.signal(number, interrupted) for number in (signal.SIGTERM, signal.SIGHUP)}
    try:
        stdout, stderr = process.communicate(timeout=limit)
        return {"command": value, "exit_code": process.returncode, "stdout": stdout, "stderr": stderr}
    except subprocess.TimeoutExpired:
        stop()
        try:
            stdout, stderr = process.communicate(timeout=10)
        except subprocess.TimeoutExpired:  # 묶음을 벗어난 프로세스가 출력을 쥐고 있어도 기다리지 않는다.
            stdout, stderr = "", "묶음을 벗어난 프로세스가 출력을 닫지 않았습니다. 실제 종료를 확인하세요."
        return {"command": value, "exit_code": 124, "timed_out": True, "stdout": stdout,
                "stderr": f"{stderr}\n검증 명령이 제한 시간 {limit:g}초를 넘겨 자식 프로세스까지 종료했습니다."}
    except BaseException:
        stop()
        raise
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)


def verify_and_archive(root: Path, operation: dict) -> None:
    target = Path(operation["target_worktree"])
    event = {"session_id": operation["id"], "tool_call_id": "verification"}
    reserve_write(root, event, "runtime", [target])
    try:
        _verify_and_archive(root, operation)
    finally:
        complete_write(root, {**event, "tool_response": {"success": True}}, "runtime")


def _verify_and_archive(root: Path, operation: dict) -> None:
    target = Path(operation["target_worktree"])
    if (git.current_branch(target) != operation["evidence"]["target"] or
            git.head(target) != operation["result"]):
        operation["verification_passed"] = False
        raise RuntimeError("검증 위치가 승인한 target 브랜치·병합 결과와 다릅니다. 병합은 보존하고 정리를 보류합니다.")
    before = {"head": git.head(target), "changes": relations.content_snapshot(target)}
    operation["verification_results"] = []
    for command_value in operation["evidence"]["verification"]:
        operation["verification_results"].append(run_verification(command_value, target))
        save(root, operation)
    success = all(item["exit_code"] == 0 for item in operation["verification_results"])
    if (relations.oid(root, operation["evidence"]["target"]) != operation["result"] or
            before != {"head": git.head(target), "changes": relations.content_snapshot(target)}):
        success = False
        operation["reason"] = "검증 중 target commit이 바뀌었습니다. 검증 결과를 현재 commit의 성공으로 사용하지 않습니다."
    operation["stage"] = "verified" if success else "verification-failed"
    operation["verification_passed"] = success
    with state.locked(relations.directory(root) / "locks/git.lock"):
        graph = relations.read(root)
        resolution = graph["nodes"][operation["evidence"]["source_id"]].get("resolution") or {}
        if resolution.get("operation") == operation["id"]:
            resolution["verification"] = "passed" if success else "failed"
            for item in graph["nodes"][operation["evidence"]["source_id"]].get("integrations", []):
                if item["operation"] == operation["id"]:
                    item["verification"] = resolution["verification"]
            relations.save(root, graph)
        save(root, operation)
    candidates = [target]
    if operation.get("source_worktree"):
        candidates.append(Path(operation["source_worktree"]))
    operation["archives"] = {str(path): archive(root, path, operation) for path in set(candidates) if path.exists()}
    save(root, operation)


def cleanup(root: Path, operation: dict, execution_cwd: Path) -> None:
    evidence = operation["evidence"]
    if not evidence["cleanup"]:
        operation["stage"] = "retained"
        return
    if operation.get("stage") not in {"verified", "cleanup-deferred"} or not operation.get("verification_passed"):
        raise RuntimeError("승인한 검증이 성공하지 않아 정리를 보류합니다.")
    graph = relations.read(root)
    child = graph["nodes"][evidence["source_id"]]
    if relations.oid(root, evidence["source"]) != evidence["source_head"] or not git.is_ancestor(root, evidence["source_head"], relations.oid(root, evidence["target"])):
        raise RuntimeError("source의 추가 commit 또는 통합 결과 변경으로 정리를 보류합니다.")
    if relations.unfinished(root, graph, child["id"]):
        raise RuntimeError("새로운 미처리 자식이 있어 정리를 보류합니다.")
    candidate = Path(operation["source_worktree"]) if operation.get("source_worktree") else None
    if candidate and candidate.exists():
        entries = relations.worktrees(root)
        exact = [item for item in entries if Path(item["worktree"]).resolve() == candidate.resolve()]
        if len(exact) != 1 or exact[0].get("branch") != "refs/heads/" + evidence["source"]:
            raise RuntimeError("삭제 대상이 승인한 source의 linked worktree가 아닙니다.")
        if candidate.resolve() == Path(entries[0]["worktree"]).resolve() or not (candidate / ".git").is_file():
            raise RuntimeError("기본 worktree는 자동 삭제하지 않습니다.")
        if (execution_cwd.resolve().is_relative_to(candidate.resolve()) or
                config.PROJECT_ROOT.resolve().is_relative_to(candidate.resolve())):
            raise RuntimeError("현재 실행 위치를 보존합니다. 다른 안전한 workdir에서 같은 완료 정리를 재시도하세요.")
        assert_idle(root, [candidate])
        if relations.content_snapshot(candidate, logs=True)["files"]:
            raise RuntimeError("미커밋 로그 또는 작업 변경이 있어 worktree 정리만 보류합니다. "
                "소스가 이미 병합됐다면 cleanup --source <자식> --target <직접 부모>로 파일 보존을 포함한 사후 정리를 준비하세요.")
        ignored = git._git(candidate, "ls-files", "--others", "--ignored", "--exclude-standard", "--directory", "-z")
        if ignored.returncode:
            raise RuntimeError("ignored 로컬 파일의 보존 여부를 확인할 수 없습니다.")
        generated = tuple(evidence.get("generated_cleanup_roots", []))
        unpreserved = [name for name in ignored.stdout.split("\0") if name and not name.startswith(generated)]
        if unpreserved:
            raise RuntimeError("미보존 ignored 로컬 파일이 있어 정리를 보류합니다: " + ", ".join(unpreserved[:10])
                + ". cleanup --source <자식> --target <직접 부모>로 파일 보존을 포함한 사후 정리를 준비하세요.")
        archived = operation.get("archives", {}).get(str(candidate))
        if archived is None or archived != archive(root, candidate, operation, mirror=False):
            raise RuntimeError("로그 보존 이후 변경이 발생했습니다. 정리를 보류합니다.")
        run(root, ["worktree", "remove", str(candidate)])
        operation["worktree_removed"] = True
        save(root, operation)
    elif candidate and not operation.get("worktree_removed"):
        raise RuntimeError("삭제 대상 worktree가 외부에서 사라졌습니다. 자동 삭제 결과로 기록하지 않습니다.")
    if relations.branch_worktrees(root, evidence["source"]):
        raise RuntimeError("source가 다른 worktree에서 사용 중입니다. 브랜치 삭제를 보류합니다.")
    run(Path(operation["target_worktree"]), ["branch", "-d", evidence["source"]])
    child["deleted"] = True
    relations.save(root, graph)
    operation["stage"] = "cleaned"


def execute(root: Path, identifier: str, execution_cwd: Path | None = None) -> dict:
    operation_path(root, identifier)
    with state.locked(relations.directory(root) / "locks" / ("operation-" + identifier + ".lock")):
        return _execute(root, identifier, execution_cwd)


def _execute(root: Path, identifier: str, execution_cwd: Path | None = None) -> dict:
    operation = load(root, identifier)
    execution_cwd = execution_cwd or Path(operation["cwd"])
    if not git.same_git_repository(root, execution_cwd):
        raise RuntimeError("현재 프로젝트 밖에서는 실행할 수 없습니다.")
    grant_path = operation_path(root, identifier).with_suffix(".grant.json")
    # Waiting between approval and execution does not invalidate this reservation.
    ticket = state.read(grant_path)
    if not ticket or ticket.get("fingerprint") != operation["fingerprint"]:
        raise RuntimeError("이 작업의 사용자 승인과 도구 실행 예약이 필요합니다.")
    # Credentials for this one tool invocation; never branch/worktree ownership.
    current_host = os.environ.get("ASAN_AGENT_POLICY_HOST")
    if (current_host and ticket.get("host") != current_host or
            ticket.get("assignment", "") != os.environ.get("ASAN_AGENT_POLICY_ASSIGNMENT", "")):
        raise RuntimeError("다른 도구 실행의 승인 예약입니다. 현재 호스트의 execute 요청으로 예약하세요.")
    with state.locked(relations.directory(root) / "locks/git.lock"):
        consent = consent_context(root, ticket["host"], ticket["event"])
        if ticket.get("consent", {**consent, "epoch": 0}) != consent:
            raise RuntimeError("Git 실행 승인이 취소·철회되었습니다. 현재 작업을 다시 보고하고 승인받으세요.")
        operation = load(root, identifier)
        if operation["stage"] in {"cleaned", "done", "retained"}:
            grant_path.unlink()
            return operation
        if operation["stage"] != "prepared":
            raise RuntimeError("중단된 실행 기록입니다. 같은 operation ID로 recover를 사용하세요. 새 commit을 다시 실행하지 않습니다.")
        validate(root, operation)
        # 실제 승인된 runner 진입에서만 지속 동의를 남긴다. preflight 실패와
        # 이미 시작한 Git을 stage로 구분하며, 호출 ticket은 다시 사용하지 않는다.
        operation["authorized"] = {"at": time.time(), "fingerprint": operation["fingerprint"], "consent": consent}
        if operation["kind"] == "git" and "reason" in operation:
            operation["previous_failure"] = operation.pop("reason")
        save(root, operation)
        grant_path.unlink()
        try:
            if operation["kind"] == "git":
                denial = _loader.load("shared_git").git_denial(ticket["event"], root, ticket["host"], operation["command"], Path(operation["cwd"]))
                if denial:
                    raise RuntimeError(denial)
                assert_idle(root, [Path(item["root"]) for item in operation["invocations"]])
                operation["stage"] = "executing"
                save(root, operation)
                operation["results"] = []
                for item in operation["invocations"]:
                    operation["results"].append(run(Path(item["cwd"]), item["args"]).stdout)
                    save(root, operation)
                operation["stage"] = "done"
            elif operation["kind"] == "relation":
                operation["stage"] = "executing"
                save(root, operation)
                apply_relation(root, operation)
                operation["stage"] = "done"
            elif operation["kind"] == "asset-import":
                apply_asset_import(root, operation)
                operation["stage"] = "done"
            elif operation["kind"] == "write-recovery":
                (relations.directory(root) / "writes" / (operation["write_id"] + ".json")).unlink()
                operation["stage"] = "done"
            elif operation["kind"] == "cleanup":
                _loader.load("post_merge_cleanup").execute(root, operation, execution_cwd)
            else:
                merge(root, operation)
            save(root, operation)
        except BaseException as error:
            operation["reason"] = str(error)
            save(root, operation)
            raise
    if operation["kind"] == "completion":
        finish(root, operation, execution_cwd)
    return operation


def finish(root: Path, operation: dict, execution_cwd: Path) -> None:
    try:
        verify_and_archive(root, operation)
        with state.locked(relations.directory(root) / "locks/git.lock"):
            cleanup(root, operation, execution_cwd)
    except (RuntimeError, OSError, subprocess.SubprocessError) as error:
        operation["stage"] = "cleanup-deferred"
        operation["reason"] = str(error)
    save(root, operation)


def recover(root: Path, identifier: str, execution_cwd: Path) -> dict:
    operation_path(root, identifier)
    with state.locked(relations.directory(root) / "locks" / ("operation-" + identifier + ".lock")):
        return _recover(root, identifier, execution_cwd)


def _recover(root: Path, identifier: str, execution_cwd: Path) -> dict:
    operation = load(root, identifier)
    if operation["kind"] == "cleanup":
        if not git.same_git_repository(root, execution_cwd):
            raise RuntimeError("현재 프로젝트 밖에서 정리 작업을 복구할 수 없습니다.")
        with state.locked(relations.directory(root) / "locks/git.lock"):
            try:
                return _loader.load("post_merge_cleanup").recover(root, operation, execution_cwd)
            except (RuntimeError, OSError) as error:
                operation["reason"] = str(error)
                save(root, operation)
                raise
    if operation["kind"] != "completion":
        raise RuntimeError("일반 Git·관계 변경은 결과를 조회해 대조하세요. 중단된 명령을 자동 반복하지 않습니다.")
    if not operation.get("authorized"):
        raise RuntimeError("사용자 승인 후 시작한 완료 작업만 복구할 수 있습니다.")
    if not git.same_git_repository(root, execution_cwd):
        raise RuntimeError("현재 프로젝트 밖에서 완료 작업을 복구할 수 없습니다.")
    for path in (relations.directory(root) / "writes").glob("*.json"):
        pending = state.read(path)
        if pending.get("host") == "runtime" and pending.get("session") == identifier:
            raise RuntimeError("이전 검증 프로세스의 종료를 확인하고 write-recovery로 미확인 실행을 정리하세요: " + path.stem)
    with state.locked(relations.directory(root) / "locks/git.lock"):
        if operation["stage"] in {"cleaned", "retained"}:
            return operation
        verify_result(root, operation)
    finish(root, operation, execution_cwd)
    return operation


# 실행 기록을 출력하는 동작. review는 보고 틀과 함께 따로 요약한다.
OPERATION_OUTPUT = frozenset({"prepare", "complete", "cleanup", "relation", "asset-import", "write-recovery", "execute", "recover", "show"})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--command", required=True)
    prepare.add_argument("--host", choices=git.KNOWN_HOSTS, required=True)
    evidence = commands.add_parser("review")
    evidence.add_argument("--source", required=True)
    evidence.add_argument("--target", required=True)
    evidence.add_argument("--strategy", choices=("ff-only", "merge"), required=True)
    evidence.add_argument("--verify-command", action="append", required=True)
    evidence.add_argument("--cleanup", action="store_true")
    complete = commands.add_parser("complete")
    complete.add_argument("--review", required=True)
    cleanup_parser = commands.add_parser("cleanup", help="이미 직접 부모에 포함된 source의 보존·로컬 정리만 준비합니다.")
    cleanup_parser.add_argument("--source", required=True)
    cleanup_parser.add_argument("--target", required=True)
    report_input = complete.add_mutually_exclusive_group(required=True)
    report_input.add_argument("--report", type=Path, help="현재 프로젝트의 검토 JSON 파일")
    report_input.add_argument("--report-json", help="파일 생성 없이 전달하는 검토 JSON 객체")
    relation = commands.add_parser("relation")
    relation.add_argument("--action", dest="relation_action", choices=("register", "create", "rename", "reparent", "cancel", "retire"), required=True)
    relation.add_argument("--name", required=True)
    for name in ("parent", "fork", "purpose", "new-name", "worktree"):
        relation.add_argument("--" + name)
    for name in ("execute", "recover", "show"):
        commands.add_parser(name).add_argument("id")
    commands.choices["show"].add_argument("--detail", action="store_true",
                                          help="요약 대신 저장한 실행 기록·review 근거 전체를 출력합니다.")
    commands.add_parser("graph")
    board = commands.add_parser("board", help="브랜치 관계·병합 순서·작업 단계를 조회합니다. 권한을 만들지 않습니다.")
    selection = board.add_mutually_exclusive_group()
    selection.add_argument("--task", help="이 작업만 자세히 조회합니다. 병합 순서는 전체를 보여 줍니다.")
    selection.add_argument("--all", action="store_true", help="닫힌 작업까지 모두 조회합니다.")
    selection.add_argument("--check", nargs="+", metavar="PATH", help="공용 항목을 바꿀 때 영향받는 작업과 다른 worktree의 참조 후보")
    asset = commands.add_parser("asset-import", help="이미지·폰트 같은 바이너리 새 파일 하나를 승인받아 worktree로 복사합니다.")
    asset.add_argument("--from", dest="origin", required=True, help="반입할 원본의 절대 경로")
    asset.add_argument("--to", required=True, help="현재 worktree의 src/ 또는 public/ 아래 새 파일의 상대 경로")
    board_set = commands.add_parser("board-set", help="작업의 단계·범위·대기를 기록합니다. Git 결과 단계는 실제 상태로 확인합니다.")
    board_set.add_argument("--task", required=True)
    for name in ("title", "stage", "branch", "worktree", "plan", "wait-for"):
        board_set.add_argument("--" + name)
    board_set.add_argument("--until", help="대기를 푸는 조건: committed(기본) 또는 merged")
    board_set.add_argument("--into", help="--until merged에서 선행 작업이 병합돼야 하는 branch")
    for name in ("scope", "shared", "overlap"):
        board_set.add_argument("--" + name, nargs="*", metavar="PATH")
    board_set.add_argument("--clear-wait", action="store_true")
    board_wait = commands.add_parser("board-wait", help="선행 작업이 대기 조건(기본 커밋, --until merged는 병합)을 채울 때까지 기다린 뒤 변경된 파일을 출력합니다.")
    board_wait.add_argument("--task", required=True)
    board_wait.add_argument("--timeout", type=float, default=3600.0)
    commands.add_parser("fingerprint", help="현재 worktree의 검토 지문(HEAD와 미커밋 내용)을 출력합니다.")
    verdict = commands.add_parser("verdict", help="Watcher의 판정을 현재 지문과 함께 기록합니다. 커밋 전 확인에 사용합니다.")
    verdict.add_argument("--result", choices=("PASS", "FAIL"), required=True)
    verdict.add_argument("--start", required=True, help="검토를 시작할 때 기록한 지문")
    recovery = commands.add_parser("write-recovery")
    recovery.add_argument("--id", required=True)
    recovery.add_argument("--reason", required=True)
    commands.add_parser("writes", help="현재 worktree의 쓰기 예약 ID·호스트·세션·호출을 조회합니다.")
    args = parser.parse_args()
    cwd = Path.cwd().resolve()
    root = config.PROJECT_ROOT.resolve()
    if not git.same_git_repository(root, cwd):
        raise RuntimeError("현재 세션 프로젝트 밖에서 명령을 실행할 수 없습니다.")
    if args.action == "prepare":
        result = prepare_git(root, cwd, args.command, args.host, {"session_id": "prepare"})
    elif args.action == "review":
        result = review.collect(root, args.source, args.target, args.strategy, args.verify_command, args.cleanup)
        state.write(relations.directory(root) / "reviews" / (result["id"] + ".json"), result)
        # 출력이 길어 형식을 찾느라 문서를 다시 읽었다. 보고 틀을 맨 앞에 둔다.
        # 전체 근거는 저장 파일에 두고 출력은 요약한다. 47MB 출력이 매번 파일로 빠졌다.
        result = {"report_template": review.report_template(result), **brief(root, result)}
    elif args.action == "complete":
        if not re.fullmatch(r"[a-f0-9]{32}", args.review) or (
                args.report is not None and not git.same_git_repository(root, args.report.resolve().parent)):
            raise RuntimeError("현재 프로젝트의 검토 보고와 review ID를 명시하세요.")
        report = json.loads(args.report.read_text() if args.report is not None else args.report_json)
        result = prepare_completion(root, cwd, state.read(relations.directory(root) / "reviews" / (args.review + ".json")), report)
    elif args.action == "cleanup":
        result = prepare_cleanup(root, cwd, args.source, args.target)
    elif args.action == "relation":
        result = prepare_relation(root, cwd, args.relation_action, args.name, args.parent, args.fork,
                                  args.purpose or "", args.new_name, args.worktree)
    elif args.action == "asset-import":
        result = prepare_asset_import(root, cwd, args.origin, args.to)
    elif args.action == "graph":
        result = relations.read(root)
    elif args.action == "board":
        board_module = _loader.load("work_board")
        result = board_module.check(root, cwd, args.check) if args.check else board_module.view(root, args.task, everything=args.all)
        if not args.check:
            # 구현 에이전트를 부르기 전에 작업별 승인 기록을 확인한다. 이 조회는 승인을 만들지 않는다.
            opened = [task for task in result["tasks"] if not task.get("closed")]
            statuses = _loader.load("approval_policy").task_approval_status(root, os.environ.get("ASAN_AGENT_POLICY_HOST", ""), opened)
            for task in result["tasks"]:
                task["approval"] = statuses.get(task["id"])
    elif args.action == "board-set":
        plan = str((cwd / args.plan).resolve()) if args.plan else args.plan
        result = _loader.load("work_board").update(root, args.task, stage=args.stage, title=args.title,
            branch=args.branch, worktree=args.worktree, scope=args.scope, shared=args.shared, plan=plan,
            wait_for=args.wait_for, overlap=args.overlap, clear_wait=args.clear_wait, until=args.until, into=args.into)
    elif args.action == "board-wait":
        result = _loader.load("work_board").wait(root, args.task, args.timeout)
    elif args.action == "fingerprint":
        result = _loader.load("work_board").fingerprint(root, cwd)
    elif args.action == "verdict":
        result = _loader.load("pipeline").record_verdict(root, cwd, args.result, args.start)
    elif args.action == "writes":
        repository = state.repository_state(git.git_common_directory(root))
        worktree = _loader.load("tool_paths").git_top_level(cwd)
        result = {"writes": [item for item in _loader.load("write_receipts").pending_writes(repository)
                             if Path(item.get("worktree", "")) == worktree]}
    elif args.action == "write-recovery":
        result = prepare_write_recovery(root, cwd, args.id, args.reason)
    elif args.action == "show":
        result = stored_record(root, args.id)
    elif args.action == "execute":
        result = execute(root, args.id, cwd)
    else:
        result = recover(root, args.id, cwd)
    if args.action in OPERATION_OUTPUT and not getattr(args, "detail", False):
        result = brief(root, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result.get("stage") == "prepared":
        print("승인·실행: " + command(result))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, ValueError) as error:
        print(f"Git 작업: {error}", file=sys.stderr)
        raise SystemExit(2)
