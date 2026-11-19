"""Reproducible Git evidence for an agent's semantic integration review.

Evidence is not a declaration of semantic compatibility. Text conflicts,
contract risks, executed validations and unknowns remain separate report fields.
"""
from __future__ import annotations

import re
import os
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from types import ModuleType

_path = Path(__file__).with_name("runtime_loader.py")
_loader = ModuleType("review_loader")
_loader.__file__ = str(_path)
exec(compile(_path.read_bytes(), str(_path), "exec"), _loader.__dict__)
relations = _loader.load("branch_relations")
git, state = relations.git, relations.state
REPORT_FIELDS = ("comparisons", "text_conflicts", "contract_risks", "validation", "unknowns", "recommendation")
JSON_TYPES = {str: "string", list: "list", dict: "object", type(None): "없음", bool: "boolean", int: "number", float: "number"}
REPORT_GUIDE = {
    "comparisons": "비교한 source·target·형제의 commit과 dirty 상태",
    "text_conflicts": "text_preview 결과와 충돌 파일, 없으면 확인 방법과 함께 없음",
    "contract_risks": "함수·타입·props·상태·API 계약 영향과 근거",
    "validation": "실행한 검증 명령과 결과, 실행하지 않은 검증은 미실행",
    "unknowns": "확인하지 못한 범위, 없으면 없음과 그 이유",
    "recommendation": "권장 병합 순서와 다음 조치",
}


def report_template(evidence: dict) -> dict:
    """review 출력에만 붙인다. 저장한 근거와 digest에는 넣지 않는다."""
    return {"report": {"evidence_digest": evidence["evidence_digest"],
                       **{key: f"<{REPORT_GUIDE[key]}>" for key in REPORT_FIELDS}},
            "command": f"complete --review {evidence['id']} --report-json '<report를 채운 JSON 객체>'",
            "rule": "각 값을 비어 있지 않은 문자열로 바꿔 씁니다. 목록·객체는 받지 않으므로 여러 항목은 문장으로 이어 씁니다."}


def current_participants(graph: dict, source: str, target: str) -> list[dict]:
    child, parent = relations.named(graph, source), relations.named(graph, target)
    if not child or not parent:
        raise RuntimeError("완료 검토 전에 source·target의 직접 부모 관계를 등록하세요.")
    # All siblings under exactly the same parent, recursively including their
    # ongoing children, and tombstones of previously completed siblings.
    selected = {parent["id"]: parent}
    for node in graph["nodes"].values():
        if node.get("parent") == parent["id"]:
            selected[node["id"]] = node
            selected.update({item["id"]: item for item in relations.descendants(graph, node["id"])})
    selected[child["id"]] = child
    return sorted(selected.values(), key=lambda node: node["id"])


def participants(graph: dict, source: str, target: str) -> list[dict]:
    selected = {node["id"]: node for node in current_participants(graph, source, target)}
    parent = relations.named(graph, target)
    for node in graph["nodes"].values():
        if any(item.get("target_id") == parent["id"] for item in node.get("integrations", [])):
            selected[node["id"]] = node
    return sorted(selected.values(), key=lambda node: node["id"])


def snapshot(root: Path, source: str, target: str) -> dict:
    graph = relations.read(root)
    current_ids = {node["id"] for node in current_participants(graph, source, target)}
    parent = relations.named(graph, target)
    result = {}
    for node in participants(graph, source, target):
        if node["id"] not in current_ids:
            result[node["id"]] = {"past_integrations": [item for item in node.get("integrations", []) if item.get("target_id") == parent["id"]]}
            continue
        result[node["id"]] = {"relation": node,
            "git": relations.node_snapshot(root, node) if not node.get("deleted") else None}
    return result


def diff(root: Path, base: str, tip: str) -> dict:
    result = git._git(root, "diff", "--find-renames", "--function-context", base, tip, "--", ".",
                      *(f":(exclude){prefix}**" for prefix in relations.config.ARTIFACT_SESSIONS_PREFIXES))
    if result.returncode:
        raise RuntimeError("비교 commit을 읽을 수 없습니다. 보존 ref와 Git 객체를 확인하세요.")
    return {"base": base, "tip": tip, "patch": result.stdout,
            "commits": git._output(root, "log", "--format=%H %s", base + ".." + tip)}


def text_preview(root: Path, source: str, target: str) -> dict:
    fast_forward = git.is_ancestor(root, target, source)
    if fast_forward:
        return {"ff_only_possible": True, "text_conflicts": False, "method": "ancestry"}
    # Keep merge-tree's preview objects outside the real repository. Evidence
    # collection precedes approval and must not modify its index, refs or objects.
    with tempfile.TemporaryDirectory(prefix="asan-merge-preview-") as objects:
        environment = dict(os.environ)
        environment["GIT_OBJECT_DIRECTORY"] = objects
        environment["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = str(git.git_common_directory(root) / "objects")
        result = subprocess.run(["git", "merge-tree", "--write-tree", "--messages", target, source],
            cwd=root, env=environment, text=True, capture_output=True, timeout=30)
    if result.returncode in {0, 1}:
        return {"ff_only_possible": False, "text_conflicts": result.returncode == 1,
                "method": "merge-tree", "details": result.stdout}
    return {"ff_only_possible": False, "text_conflicts": None,
            "method": "unavailable", "details": result.stderr}


def references(root: Path, patches: list[str], worktrees: list[Path]) -> dict:
    tokens = sorted(set(re.findall(r"\b[A-Za-z_$][A-Za-z0-9_$]{3,}\b", "\n".join(patches))))
    tokens = [token for token in tokens if token not in {"const", "return", "function", "export", "import", "from", "diff", "index"}]
    selected = tokens[:160]
    result = {"symbols": selected, "symbol_limit_reached": len(tokens) > len(selected), "worktrees": {},
              "limits": "문자열 참조 후보입니다. 타입·props·상태·API 의미 분석은 에이전트가 별도로 수행합니다."}
    if not selected:
        return result
    pattern = "\\b(?:" + "|".join(re.escape(token) for token in selected) + ")\\b"
    for worktree in sorted(set(worktrees)):
        try:
            found = subprocess.run(["rg", "-n", "--no-heading", "--max-count", "20", "--glob", "!.git/**",
                "--glob", "!.*/*logs/**", "--glob", "!package-lock.json", "--glob", "!yarn.lock", pattern, "."],
                cwd=worktree, text=True, capture_output=True, timeout=15)
            result["worktrees"][str(worktree)] = {"matches": found.stdout[:120000],
                "truncated": len(found.stdout) > 120000, "status": found.returncode, "error": found.stderr}
        except (OSError, subprocess.TimeoutExpired) as error:
            result["worktrees"][str(worktree)] = {"unknown": str(error)}
    return result


def pending_siblings(root: Path, graph: dict, source_id: str, target_id: str, current_ids: set[str]) -> list[str]:
    """같은 직접 부모 아래에서 아직 처리되지 않은 형제와 그 하위 작업. 병합 순서 판단용이며 차단하지 않는다."""
    result = []
    for identifier in current_ids - {source_id, target_id}:
        node = graph["nodes"][identifier]
        try:
            pending = not relations.resolved(root, graph, node)
        except RuntimeError:
            pending = True  # 식별을 재확인해야 하는 branch는 처리된 것으로 보지 않는다.
        if pending:
            result.append(node["name"])
    return sorted(result)


SUMMARY_FILES = 100
SUMMARY_MESSAGES = 4000
CONFLICT_ENTRY = re.compile(r"^[0-7]{6} [0-9a-f]{7,64} [123]\t(.+)$")
PATCH_FILE = re.compile(r"^diff --git (?:\"?a/.+?\"?) \"?b/(.+?)\"?$", re.MULTILINE)


def patch_files(patch: str) -> list[str]:
    return sorted(set(PATCH_FILE.findall(patch)))


def listed(values: list[str]) -> dict:
    return {"files": values[:SUMMARY_FILES], **({"files_total": len(values)} if len(values) > SUMMARY_FILES else {})}


def preview_summary(preview: dict) -> dict:
    result = {key: value for key, value in preview.items() if key != "details"}
    details = preview.get("details") or ""
    if preview.get("text_conflicts"):
        lines = details.splitlines()
        result["conflict_files"] = sorted({match.group(1) for line in lines if (match := CONFLICT_ENTRY.match(line))})
    if details and (preview.get("text_conflicts") or preview.get("method") == "unavailable"):
        result["messages"] = details[:SUMMARY_MESSAGES]
        result["messages_truncated"] = len(details) > SUMMARY_MESSAGES
    return result


def summary(evidence: dict, *, compact: bool = False) -> dict:
    """출력용 요약. 저장한 근거·digest는 바꾸지 않으며 전체 근거는 show --detail로 본다."""
    keys = ("id", "evidence_digest", "source", "target", "source_head", "target_head", "strategy", "cleanup", "verification")
    result = {key: evidence.get(key) for key in keys}
    result["text_preview"] = preview_summary(evidence.get("text_preview") or {})
    result["pending_siblings"] = evidence.get("pending_siblings")
    if compact:
        return result
    snapshots = evidence.get("snapshot") or {}
    participants = {}
    for key, item in evidence.get("participants", {}).items():
        relation = (snapshots.get(item["id"]) or {}).get("relation")
        role = ("source" if item["id"] == evidence["source_id"] else "target" if item["id"] == evidence["target_id"]
                else "sibling" if relation and relation.get("parent") == evidence["target_id"]
                else "descendant" if relation else "past")
        entry = {"role": role, "deleted": item.get("deleted", False), "resolution": (item.get("resolution") or {}).get("kind")}
        committed = item.get("committed")
        if committed:
            entry.update(diff=f"{committed['base']}..{committed['tip']}", commits=len(committed["commits"].splitlines()),
                         **listed(patch_files(committed["patch"])))
        dirty = {tree: listed(sorted(changes.get("files") or {})) for tree, changes in (item.get("worktrees") or {}).items()
                 if changes.get("files")}
        if dirty:
            entry["dirty"] = dirty
        if item.get("past_integrations"):
            entry["past_integrations"] = [{"diff": f"{past['committed']['base']}..{past['committed']['tip']}",
                                           **listed(patch_files(past["committed"]["patch"]))}
                                          for past in item["past_integrations"]]
        participants[key] = entry
    result["participants"] = participants
    found = evidence.get("references") or {}
    result["references"] = {"symbols": len(found.get("symbols") or []), "symbol_limit_reached": found.get("symbol_limit_reached"),
        "worktrees": {tree: ({"matched_lines": len(value["matches"].splitlines()), "truncated": value["truncated"]}
                             if "matches" in value else value) for tree, value in (found.get("worktrees") or {}).items()},
        "limits": found.get("limits")}
    result["semantic_status"] = evidence.get("semantic_status")
    result["guide"] = ("participants의 diff 범위와 files로 필요한 파일만 git diff <범위> -- <파일>로 읽고, dirty는 해당 worktree에서 "
                       "직접 확인합니다. 전체 diff·파일 미리보기·참조 검색 결과가 필요할 때만 detail을 실행합니다.")
    return result


def collect(root: Path, source: str, target: str, strategy: str, verification: list[str], cleanup: bool) -> dict:
    graph = relations.read(root)
    child, parent = relations.completion_check(root, graph, source, target)
    if strategy not in {"ff-only", "merge"} or not verification:
        raise RuntimeError("완료 전략(ff-only/merge)과 실행할 검증 명령을 명시하세요.")
    before = snapshot(root, source, target)
    evidence, patches, locations = {}, [], []
    current_ids = {node["id"] for node in current_participants(graph, source, target)}
    for node in participants(graph, source, target):
        active = node["id"] in current_ids
        resolution = node.get("resolution") or {}
        tip = (resolution.get("source_head") if node.get("deleted") else relations.require_live(root, node)) if active else None
        item = {"id": node["id"], "deleted": node.get("deleted", False), "resolution": resolution}
        item["past_integrations"] = []
        for integration in node.get("integrations", []):
            if integration.get("target_id") == parent["id"]:
                past = {"result": integration, "committed": diff(root, integration["fork_commit"], integration["source_head"])}
                item["past_integrations"].append(past)
                patches.append(past["committed"]["patch"])
        if tip:
            # For the parent, compare since this source's fork. This deliberately
            # includes direct parent commits and previously integrated siblings.
            item["committed"] = diff(root, child["fork_commit"] if node["id"] == parent["id"] else node["fork_commit"], tip)
            patches.append(item["committed"]["patch"])
        item["worktrees"] = {}
        for worktree in relations.branch_worktrees(root, node["name"]) if active and not node.get("deleted") else []:
            changes = relations.content_snapshot(worktree)
            changes["file_previews"] = {}
            for relative in changes["files"]:
                file = worktree / relative
                if file.is_file() and not file.is_symlink():
                    data = file.read_bytes()
                    changes["file_previews"][relative] = {"text": data[:80000].decode("utf-8", errors="replace"), "truncated": len(data) > 80000}
            item["worktrees"][str(worktree)] = changes
            patches.extend([changes["index"], changes["unstaged"]])
            locations.append(worktree)
        # Names may be reused; evidence keys include UUID in that case.
        key = node["name"] if node["name"] not in evidence else node["name"] + "@" + node["id"]
        evidence[key] = item
    result = {"version": 1, "id": uuid.uuid4().hex, "created_at": time.time(), "repository": str(git.git_common_directory(root)),
        "source": source, "target": target, "source_id": child["id"], "target_id": parent["id"],
        "source_head": relations.require_live(root, child), "target_head": relations.require_live(root, parent),
        "strategy": strategy, "verification": verification, "cleanup": cleanup, "snapshot": before,
        "generated_cleanup_roots": git.RUNTIME_CONTRACT["git"].get("integration", {}).get("generated_cleanup_roots", []),
        "participants": evidence, "text_preview": text_preview(root, relations.require_live(root, child), relations.require_live(root, parent)),
        "references": references(root, patches, locations), "semantic_status": "requires-agent-review",
        "pending_siblings": pending_siblings(root, graph, child["id"], parent["id"], current_ids)}
    if snapshot(root, source, target) != before:
        raise RuntimeError("비교 중 관련 변경이 바뀌었습니다. 현재 변경으로 검토를 다시 수집하세요.")
    result["evidence_digest"] = relations.digest(result)
    return result


def require_report(evidence: dict, report: dict) -> None:
    if not isinstance(report, dict):
        raise RuntimeError("검토 보고는 JSON 객체여야 합니다.")
    if report.get("evidence_digest") != evidence["evidence_digest"]:
        raise RuntimeError("에이전트 검토가 현재 비교 자료와 일치하지 않습니다.")
    invalid = [key for key in REPORT_FIELDS if not isinstance(report.get(key), str) or not report[key].strip()]
    if invalid:
        # 항목과 받은 형식을 알려 준다. 목록·객체를 보낸 세션이 형식을 찾지 못해 진행을 멈췄다.
        received = ", ".join(f"{key}: {JSON_TYPES.get(type(report.get(key)), type(report.get(key)).__name__)}"
                             for key in invalid)
        raise RuntimeError("검토 보고에 비교 대상·텍스트 충돌·계약 위험·검증·미확인 사항·권장 순서를 모두 작성하세요. "
                           f"{', '.join(REPORT_FIELDS)}는 각각 비어 있지 않은 문자열이어야 합니다. 목록은 문장으로 이어 쓰세요. "
                           f"확인할 항목: {received}")
    unchanged = [key for key in REPORT_FIELDS if report[key].strip() == f"<{REPORT_GUIDE[key]}>"]
    if unchanged:
        raise RuntimeError("review 출력의 보고 틀의 설명을 그대로 보냈습니다. 실제 검토 내용으로 바꿔 쓰세요. "
                           f"확인할 항목: {', '.join(unchanged)}")
    # Acknowledged risks are reported for the user's decision, never an automatic
    # denial. The runner verifies real unmerged Git entries after execution.


def current(root: Path, evidence: dict) -> bool:
    return evidence["snapshot"] == snapshot(root, evidence["source"], evidence["target"])


def change_message(root: Path, evidence: dict) -> str:
    """검토 근거와 현재 실제 상태의 차이를 표시한다. 의미적 영향은 다시 검토한다."""
    before, after = evidence["snapshot"], snapshot(root, evidence["source"], evidence["target"])
    lines = ["검토한 HEAD·변경·하위 작업이 달라져 현재 병합 요청을 차단했습니다."]
    for identifier in sorted(set(before) | set(after)):
        old, new = before.get(identifier, {}), after.get(identifier, {})
        if old == new:
            continue
        name = (new.get("relation") or old.get("relation") or {}).get("name", identifier)
        old_git, new_git = old.get("git") or {}, new.get("git") or {}
        old_head, new_head = old_git.get("head"), new_git.get("head")
        lines.append(f"- {name}: 기대 HEAD={old_head or '없음'}, 현재 HEAD={new_head or '없음'}")
        if old_head and new_head and old_head != new_head:
            files = git._output(root, "diff", "--name-status", old_head, new_head, "--").splitlines()
            lines.extend("  " + value for value in files[:20])
            if len(files) > 20:
                lines.append(f"  외 {len(files) - 20}개 파일: 두 HEAD의 전체 diff를 확인하세요.")
        if old_git.get("worktrees") != new_git.get("worktrees"):
            lines.append("  worktree·staged·unstaged·untracked 상태가 변경됐습니다. 현재 diff를 대조하세요.")
        if old.get("relation") != new.get("relation") or old.get("past_integrations") != new.get("past_integrations"):
            lines.append("  관계·하위 작업·기존 통합 기록이 변경됐습니다. graph와 검토 참여 대상을 대조하세요.")
    lines.append("선택 가능한 다음 조치: 변경 commit·계약 영향을 재검토하여 새 검토를 승인받거나 병합을 보류하세요. 기존 승인을 반복해도 이 차이는 해소되지 않습니다.")
    return "\n".join(lines)
