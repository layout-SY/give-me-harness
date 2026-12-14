#!/usr/bin/env python3
"""세션의 정책·레시피·참고 문서 사용 계량(읽기 전용, 2026-11-30 중앙 정책 세션).

부모 세션과 하위 에이전트의 도구 호출에서 중앙 정책 번들 문서(.agent-policy/common/**, 번들 policy/**)와
프로젝트 기준 문서(ARCHITECTURE.md, DESIGN.md 등)를 읽거나 검색한 호출을 센다.

사용법
  python3 -I policy_reads.py --session <전체 session ID> --project-dir ~/.claude/projects/<cwd slug> \
      --until <ISO> [--tasks <token-usage-tasks.json>] [--session-directory <세션 폴더>]... --out <결과.json>
  선택: --bundles-root <중앙 state/bundles>(기본: 이 스크립트 위치의 상위에서 찾은 state/bundles)

세는 기준
  - 도구 호출은 tool_use id당 한 번 센다. --until 이후 호출은 뺀다.
  - Read: file_path가 정책 문서면 읽기. offset·limit이 있으면 부분 읽기다.
  - Bash: 단순 변수 대입(V=값)과 `cd <정책 폴더>`를 반영해 정책 경로를 찾는다. 명령 조각의 첫 단어로 종류를 정한다.
      cat·nl·bat = 전체 읽기, sed·head·tail·awk = 부분 읽기, grep·rg = 검색, ls·find·tree = 목록, wc·stat 등 = 기타.
    한 명령이 여러 문서를 읽으면 결과 문자 수를 읽은 문서 수로 똑같이 나눈다(근사). 정책 밖 파일을 함께 읽은
    명령은 mixed로 표시하고 그 문자 수는 과대일 수 있다.
  - Grep·Glob: path가 정책 경로면 검색·목록. Skill: 스킬 이름으로 센다.
  - 추정 토큰 = ASCII 3.8자/토큰, 그 외 1.1자/토큰(token_usage.py와 같은 식). 처음 컨텍스트에 실린 크기이며
    이후 응답에서 다시 읽힌 비용(생애 비용)은 들어 있지 않다. 생애 비용은 attribution.py의 "정책·스킬 읽기"를 쓴다.
  - plugin/runtime/*.py 실행(보호 실행기)은 문서 사용이 아니므로 세지 않는다.
  - 인용: --session-directory 아래 *.md에서 문서 경로 꼴(<이름>/SKILL.md, skills/…/<이름>)과 이름 단독 언급을 센다.
    이름 단독은 일반 낱말(button, table 등)과 겹칠 수 있어 따로 적는다.
  - 읽지 않은 문서: 세션이 가장 많이 가리킨 번들(남아 있을 때)의 policy/.agent-policy/common/**/*.md 목록에서
    한 번도 읽기(전체·부분)가 없던 문서다. 번들이 지워졌으면 catalog_bundle이 null이고 목록은 비어 있다.
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path


def default_bundles_root() -> str:
    """중앙 저장소의 state/bundles. 중앙 원본과 번들 어느 쪽에서 실행해도 스크립트 위치의 상위에서 찾는다."""
    for parent in Path(__file__).resolve().parents:
        if (parent / "state" / "bundles").is_dir():
            return str(parent / "state" / "bundles")
    return ""


BUNDLE = re.compile(r"/state/bundles/([^/\s]+)/([^/\s]+)/policy(?:/|$)")
COMMON = ".agent-policy/common"
PATH_CHARS = r"[^\s\"'`;|&<>()=,]"
POLICY_PATH = re.compile(rf"{PATH_CHARS}*(?:\.agent-policy/common|/state/bundles/[^/\s\"']+/[^/\s\"']+/policy){PATH_CHARS}*")
PROJECT_DOCS = ("ARCHITECTURE.md", "DESIGN.md", "AGENTS.md", "README.md", "CLAUDE.md")
PROJECT_DOC_PATH = re.compile(rf"{PATH_CHARS}*(?:asan-metaverse-(?:admin|user)-ui|-ui-worktree/[^/\s]+)/(?:{'|'.join(map(re.escape, PROJECT_DOCS))})(?![\w./-])")
ASSIGN = re.compile(r"(?:^|[;&\s(])([A-Za-z_]\w*)=(\"[^\"]*\"|'[^']*'|[^\s;&|)]+)")
READ_FULL = {"cat", "nl", "bat", "less", "more"}
READ_PART = {"sed", "head", "tail", "awk", "cut"}
SEARCH = {"grep", "rg", "egrep", "fgrep", "ag"}
LIST = {"ls", "find", "tree"}
ROLES = ("planner", "generator", "publisher", "watcher", "refactorer", "explore")


def parse_ts(text: str):
    if not text:
        return None
    try:
        value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def est_tokens(chars_ascii: int, chars_other: int) -> float:
    return chars_ascii / 3.8 + chars_other / 1.1


def split_chars(text: str):
    ascii_count = sum(1 for ch in text if ord(ch) < 128)
    return ascii_count, len(text) - ascii_count


def result_text(block) -> str:
    content = block.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(part.get("text", "") for part in content if isinstance(part, dict))
    return ""


def normalize(path: str):
    """정책 경로를 (문서 키, 범주, 번들 id)로 바꾼다. 문서가 아니면 None."""
    path = path.rstrip("/.,:")
    bundle = None
    match = BUNDLE.search(path + "/")
    if match:
        bundle = match.group(2)
    if "/plugin/runtime/" in path:
        return None
    if COMMON in path:
        rel = path.split(COMMON, 1)[1].lstrip("/")
        key = rel or "(common 폴더)"
    elif match:
        rel = (path + "/")[match.end():].rstrip("/")
        key = "번들:" + (rel or "(policy 폴더)")
        rel = "bundle/" + rel
    else:
        return None
    if rel.startswith("skills/policy"):
        category = "정책(policy)"
    elif rel.startswith("skills/recipe"):
        category = "레시피(recipe)"
    elif rel.startswith("skills/reference"):
        category = "참고(reference)"
    elif rel.startswith("bundle/"):
        category = "번들 기타"
    else:
        category = "공통 기본"
    return key, category, bundle


def is_file(key: str) -> bool:
    return bool(re.search(r"\.[A-Za-z0-9]{1,8}$", key)) and "*" not in key


def bash_refs(command: str):
    """Bash 명령에서 (경로, 종류, 패턴) 목록과 정책 밖 읽기 여부를 뽑는다."""
    variables = {}
    for name, value in ASSIGN.findall(command):
        variables[name] = value.strip("\"'")
    for _ in range(3):
        for name, value in variables.items():
            command = command.replace("${" + name + "}", value)
            command = re.sub(r"\$" + re.escape(name) + r"(?![A-Za-z0-9_])", lambda _m, v=value: v, command)
    refs, outside_read, cwd = [], False, None
    for segment in re.split(r"\|\||&&|[;\n|]", command):
        words = segment.strip().split()
        while words and (re.fullmatch(r"[A-Za-z_]\w*=.*", words[0]) or words[0] in ("do", "then", "else", "time", "{", "(")):
            words = words[1:]
        if not words:
            continue
        verb = os.path.basename(words[0])
        if verb == "cd" and len(words) > 1:
            target = words[1].strip("\"'")
            cwd = target if (COMMON in target or BUNDLE.search(target + "/")) else None
            continue
        kind = ("read_full" if verb in READ_FULL else "read_part" if verb in READ_PART else "search" if verb in SEARCH
                else "list" if verb in LIST else "other")
        found = [m.group(0).strip("\"'") for m in POLICY_PATH.finditer(segment)]
        project = [m.group(0).strip("\"'") for m in PROJECT_DOC_PATH.finditer(segment)]
        if cwd:
            for word in words[1:]:
                word = word.strip("\"'")
                if word.startswith(("-", "/", "$", "~")) or word in found:
                    continue
                if "/" in word or word.endswith((".md", ".json")):
                    found.append(cwd.rstrip("/") + "/" + word)
        pattern = ""
        if kind == "search":
            args = [w for w in words[1:] if not w.startswith("-")]
            pattern = args[0].strip("\"'")[:120] if args else ""
        for path in found:
            refs.append((path, kind, pattern, "policy"))
        for path in project:
            refs.append((path, kind, pattern, "project"))
        if kind in ("read_full", "read_part") and not found and not project and len(words) > 1:
            outside_read = True
    return refs, outside_read


class Collector:
    def __init__(self, until, tasks, agent_tasks):
        self.until, self.tasks, self.agent_tasks = until, tasks, agent_tasks
        self.docs = {}
        self.agents = []
        self.searches = []
        self.bundles = collections.Counter()

    def task_of(self, ts, agent_id=None, first_ts=None):
        if agent_id:
            for prefix, task in self.agent_tasks.items():
                if agent_id.startswith(prefix):
                    return task
            ts = first_ts or ts
        current = None
        for task_id, start in self.tasks:
            if ts and start and ts >= start:
                current = task_id
        return current

    def doc(self, key, category):
        return self.docs.setdefault(key, {
            "doc": key, "category": category, "is_file": is_file(key), "read_full": 0, "read_part": 0, "search": 0,
            "list": 0, "other": 0, "skill": 0, "chars": 0, "est_tokens": 0.0, "mixed_calls": 0, "by_role": collections.Counter(),
            "readers": set(), "tasks": collections.Counter(), "first_ts": None, "before_src_write": 0, "after_src_write": 0})

    def scan(self, path, who, role, description, agent_id=None):
        uses, results, seen = [], {}, set()
        for line in open(path, encoding="utf-8", errors="replace"):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            content = (row.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            ts = parse_ts(row.get("timestamp") or "")
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use" and block.get("id") not in seen:
                    seen.add(block.get("id"))
                    if ts and self.until and ts > self.until:
                        continue
                    uses.append((ts, block.get("id"), block.get("name"), block.get("input") or {}))
                elif block.get("type") == "tool_result":
                    results[block.get("tool_use_id")] = (result_text(block), bool(block.get("is_error")))
        first_ts = uses[0][0] if uses else None
        task_agent = self.task_of(first_ts, agent_id, first_ts) if agent_id else None
        first_src_write, src_writes, entries = None, 0, []
        for ts, call_id, name, data in uses:
            text, error = results.get(call_id, ("", False))
            refs, outside = [], False
            if name in ("Edit", "Write", "NotebookEdit"):
                target = data.get("file_path", "")
                if re.search(r"/(src|tests)/", target) and "/.claude/" not in target:
                    src_writes += 1
                    first_src_write = first_src_write or ts
                continue
            if name == "Read":
                target = data.get("file_path", "")
                kind = "read_part" if (data.get("offset") or data.get("limit")) else "read_full"
                refs = [(target, kind, "", "policy" if (COMMON in target or BUNDLE.search(target + "/")) else "project")]
            elif name == "Bash":
                refs, outside = bash_refs(data.get("command", ""))
            elif name in ("Grep", "Glob"):
                target = data.get("path", "") or ""
                kind = "search" if name == "Grep" else "list"
                scope = "policy" if (COMMON in target or BUNDLE.search(target + "/")) else "project"
                refs = [(target, kind, str(data.get("pattern", ""))[:120], scope)]
            elif name == "Skill":
                refs = [("Skill:" + str(data.get("skill", "")), "skill", "", "skill")]
            resolved = []
            for target, kind, pattern, scope in refs:
                if scope == "skill":
                    resolved.append((target, "Skill 도구", None, kind, pattern))
                elif scope == "policy":
                    norm = normalize(target)
                    if norm:
                        resolved.append((norm[0], norm[1], norm[2], kind, pattern))
                elif os.path.basename(target.rstrip("/")) in PROJECT_DOCS and re.search(r"asan-metaverse-(admin|user)-ui", target):
                    resolved.append(("프로젝트:" + os.path.basename(target), "프로젝트 문서", None, kind, pattern))
            if not resolved:
                continue
            readers = [r for r in resolved if r[3] in ("read_full", "read_part", "skill")]
            ascii_count, other_count = split_chars(text)
            share = len(readers) or 1
            task = task_agent if agent_id else self.task_of(ts)
            for key, category, bundle, kind, pattern in resolved:
                if bundle:
                    self.bundles[bundle] += 1
                entry = self.doc(key, category)
                entry[kind] += 1
                entry["by_role"][role] += 1
                entry["readers"].add(who)
                entry["tasks"][task or "?"] += 1
                entry["first_ts"] = min(filter(None, [entry["first_ts"], ts.isoformat() if ts else None]), default=None)
                chars = 0
                if kind in ("read_full", "read_part", "skill") and not error:
                    chars = len(text) // share
                    entry["chars"] += chars
                    entry["est_tokens"] += est_tokens(ascii_count, other_count) / share
                    entry["mixed_calls"] += 1 if (outside or len(readers) > 1) else 0
                    if first_src_write and ts and ts > first_src_write:
                        entry["after_src_write"] += 1
                    else:
                        entry["before_src_write"] += 1
                if kind in ("search", "list"):
                    self.searches.append({"who": who, "role": role, "task": task, "ts": ts.isoformat() if ts else None,
                                          "tool": name, "kind": kind, "pattern": pattern, "target": key,
                                          "result_chars": len(text), "error": error})
                entries.append({"ts": ts.isoformat() if ts else None, "doc": key, "category": category, "kind": kind,
                                "chars": chars, "error": error})
        reads = [e for e in entries if e["kind"] in ("read_full", "read_part", "skill")]
        self.agents.append({
            "who": who, "role": role, "description": description, "task": task_agent if agent_id else None,
            "first_ts": first_ts.isoformat() if first_ts else None, "tool_calls": len(uses),
            "policy_reads": len(reads), "policy_read_chars": sum(e["chars"] for e in reads),
            "distinct_docs_read": len({e["doc"] for e in reads}), "policy_searches": sum(1 for e in entries if e["kind"] in ("search", "list")),
            "src_writes": src_writes, "first_src_write_ts": first_src_write.isoformat() if first_src_write else None,
            "docs": entries})


def role_of(meta: dict) -> str:
    text = (str(meta.get("agentType", "")) + " " + str(meta.get("description", ""))).lower()
    for role in ROLES:
        if role in text:
            return role.capitalize()
    return str(meta.get("agentType") or "?")


def citations(directories, docs):
    files = []
    for directory in directories:
        files += glob.glob(os.path.join(directory, "**", "*.md"), recursive=True)
    texts = {}
    for path in files:
        if os.path.basename(path).startswith("token-usage"):
            continue
        try:
            texts[path] = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            pass
    for entry in docs.values():
        key = entry["doc"]
        if not entry["is_file"] or key.startswith(("프로젝트:", "Skill:", "번들:")):
            entry["cite"] = None
            continue
        parts = key.split("/")
        name = parts[-2] if parts[-1] == "SKILL.md" and len(parts) > 1 else os.path.splitext(parts[-1])[0]
        tail = "/".join(parts[-2:])
        path_form = re.compile(re.escape(tail) + r"|skills/[\w/-]*" + re.escape(name) + r"(?![\w-])")
        name_form = re.compile(r"(?<![\w/-])" + re.escape(name) + r"(?![\w-])")
        path_hits, name_hits, where = 0, 0, []
        for path, text in texts.items():
            a, b = len(path_form.findall(text)), len(name_form.findall(text))
            if a or b:
                path_hits += a
                name_hits += b
                where.append({"file": os.path.relpath(path, directories[0]) if directories else path, "path": a, "name": b})
        entry["cite"] = {"name": name, "path_mentions": path_hits, "name_mentions": name_hits,
                         "files": sorted(where, key=lambda w: -(w["path"] * 100 + w["name"]))[:8]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--session", required=True)
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--until")
    parser.add_argument("--tasks")
    parser.add_argument("--session-directory", action="append", default=[])
    parser.add_argument("--out", required=True)
    parser.add_argument("--bundles-root", default=default_bundles_root())
    args = parser.parse_args()
    project_dir = os.path.expanduser(args.project_dir)
    tasks, agent_tasks = [], {}
    if args.tasks:
        data = json.load(open(args.tasks, encoding="utf-8"))
        tasks = sorted(((t["id"], parse_ts(t["start"])) for t in data.get("tasks", [])), key=lambda t: t[1])
        agent_tasks = data.get("agents", {}) or {}
    collector = Collector(parse_ts(args.until) if args.until else None, tasks, agent_tasks)
    collector.scan(os.path.join(project_dir, args.session + ".jsonl"), "부모", "부모", "")
    for path in sorted(glob.glob(os.path.join(project_dir, args.session, "subagents", "agent-*.jsonl"))):
        agent_id = os.path.basename(path)[len("agent-"):-len(".jsonl")]
        meta = {}
        try:
            meta = json.load(open(path[:-len(".jsonl")] + ".meta.json", encoding="utf-8"))
        except (OSError, ValueError):
            pass
        collector.scan(path, agent_id[:8], role_of(meta), str(meta.get("description", "")), agent_id)
    collector.agents = [a for a in collector.agents if a["who"] == "부모" or a["tool_calls"]]
    citations([os.path.expanduser(d) for d in args.session_directory], collector.docs)

    catalog, catalog_bundle = [], None
    for bundle, _count in collector.bundles.most_common():
        roots = glob.glob(os.path.join(args.bundles_root, "*", bundle, "policy", COMMON)) if args.bundles_root else []
        for root in roots:
            catalog = sorted(os.path.relpath(p, root) for p in glob.glob(os.path.join(root, "**", "*.md"), recursive=True))
            catalog_bundle = bundle
        if catalog:
            break
    read_keys = {k for k, v in collector.docs.items() if v["read_full"] or v["read_part"]}
    unread = collections.defaultdict(list)
    for rel in catalog:
        if rel not in read_keys:
            unread[normalize(COMMON + "/" + rel)[1]].append(rel)

    docs = []
    for entry in collector.docs.values():
        entry = dict(entry)
        entry["readers"] = sorted(entry["readers"])
        entry["reader_count"] = len(entry["readers"])
        entry["by_role"] = dict(entry["by_role"])
        entry["tasks"] = dict(entry["tasks"])
        entry["est_tokens"] = round(entry["est_tokens"])
        docs.append(entry)
    docs.sort(key=lambda e: -(e["est_tokens"] * 1000 + e["read_full"] + e["read_part"] + e["search"]))
    totals = collections.defaultdict(lambda: collections.Counter())
    for entry in docs:
        bucket = totals[entry["category"]]
        bucket["docs_touched"] += 1
        bucket["docs_read"] += 1 if (entry["read_full"] or entry["read_part"] or entry["skill"]) else 0
        for field in ("read_full", "read_part", "search", "list", "skill", "chars", "est_tokens"):
            bucket[field] += entry[field]
    for category, items in unread.items():
        totals[category]["catalog_unread"] = len(items)
    role_matrix = collections.defaultdict(lambda: {"agents": 0, "with_policy_read": 0, "reads": 0, "chars": 0, "docs": collections.Counter()})
    for agent in collector.agents:
        bucket = role_matrix[agent["role"]]
        bucket["agents"] += 1
        bucket["with_policy_read"] += 1 if agent["policy_reads"] else 0
        bucket["reads"] += agent["policy_reads"]
        bucket["chars"] += agent["policy_read_chars"]
        for doc in {e["doc"] for e in agent["docs"] if e["kind"] in ("read_full", "read_part", "skill")}:
            bucket["docs"][doc] += 1
    result = {
        "meta": {"session": args.session, "until": args.until, "catalog_bundle": catalog_bundle, "catalog_docs": len(catalog),
                 "bundles_seen": dict(collector.bundles), "note": "chars·est_tokens는 처음 실린 크기(근사)다. 생애 비용이 아니다."},
        "totals": {k: dict(v) for k, v in totals.items()},
        "role_matrix": {k: {**v, "docs": dict(v["docs"].most_common())} for k, v in role_matrix.items()},
        "docs": docs, "agents": collector.agents, "searches": collector.searches,
        "unread": {k: v for k, v in unread.items()},
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    json.dump(result, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"문서 {len(docs)}개, 에이전트 {len(collector.agents) - 1}개 + 부모, 검색·목록 {len(collector.searches)}건, "
          f"목록 번들 {catalog_bundle and catalog_bundle[-12:]} ({len(catalog)}개 중 안 읽음 {sum(map(len, unread.values()))})")
    for category, bucket in sorted(result["totals"].items()):
        print(f"[{category}] 읽은 문서 {bucket.get('docs_read', 0)} 전체 {bucket.get('read_full', 0)} 부분 {bucket.get('read_part', 0)} "
              f"검색 {bucket.get('search', 0)} 목록 {bucket.get('list', 0)} 문자 {bucket.get('chars', 0):,} 추정 토큰 {bucket.get('est_tokens', 0):,}")
    for entry in docs[:25]:
        print(f"  {entry['est_tokens']:>8,} 전체{entry['read_full']:>3} 부분{entry['read_part']:>3} 검색{entry['search']:>3} "
              f"읽은이{entry['reader_count']:>3} {entry['doc']}")
    print("→", args.out)


if __name__ == "__main__":
    main()
