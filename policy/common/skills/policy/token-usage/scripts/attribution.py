#!/usr/bin/env python3
"""Claude Code orchest 세션의 토큰 비용을 작업·항목별로 귀속한다(읽기 전용, 11-02 중앙 기준).

사용법
  python3 -I attribution.py --session <전체 session ID> \
      --project-dir ~/.claude/projects/<cwd slug> --until <ISO> \
      --tasks <token-usage-tasks.json> --session-directory <소비자 세션 폴더> --out <결과.json>
  선택: --token-usage <token_usage.py 경로>(기본: 이 스크립트와 같은 폴더의 token_usage.py)
        --top 10(부모 생애 비용 상위 개수)  --agent-top 8(하위 에이전트별 상위 개수)
  표준 출력에는 검증 결과와 작업별 한 줄 요약만 쓴다. 상세는 --out JSON에 있다.

입력
  - 부모 기록 <project-dir>/<session>.jsonl, 하위 에이전트 <project-dir>/<session>/subagents/agent-<id>.jsonl·.meta.json
  - 작업 구간 파일은 token_usage.py와 같은 형식이다. 작업 배정(부모 응답은 응답 시각, 하위 에이전트는 첫 응답 시각,
    "agents" 접두어 지정 우선)은 token_usage.py의 load_tasks·task_of를 그대로 불러 쓴다.
  - 주의: task_of는 시각을 문자열로 비교한다. 시작을 입력과 같은 초까지 적으면("…T12:20:01+09:00") 소수 초가 붙은
    입력 행("…03:20:01.308Z")이 이전 작업에 들어간다. 시작은 입력 시각의 분 단위 내림(":00")으로 적는다.

응답 단위(token_usage.py와 같다)
  - type이 assistant인 행만 응답으로 본다. `message.id`당 usage 1회이고, 같은 id의 **마지막** usage 줄 값을 쓴다
    (하위 에이전트 출력 토큰도 마지막 줄 값). api-request-blob 등 사본 행은 읽지 않는다.
  - usage가 모두 0인 합성 응답은 응답으로 세지 않는다. 그 본문은 다음 응답 컨텍스트의 "이전 응답의 재사용" 항목이 된다.
  - 출력 = max(출력 기록값, 생성 문자 추정). 문자 추정은 ASCII 3.8자/토큰, 그 외 1.1자/토큰.
  - `--until` 이후 시각의 행은 읽지 않는다.

가중 비용 = 캐시 신규 × 1.25 + 캐시 읽기 × 0.1 + 비캐시 입력 × 1 + 출력 × 5
  응답 하나의 비용을 아래 항목으로 빠짐없이 나누므로 항목 합 = token_usage.py summary 합계(반올림 차이만)다.

컨텍스트 항목과 증가분 배분
  - 기본 컨텍스트: 첫 응답의 컨텍스트 전체(부모는 시스템 프롬프트·도구 정의·첫 입력, 하위 에이전트는 지시문 포함 시작
    컨텍스트). 자동 압축(compact_boundary 행, 또는 10만 초과 컨텍스트가 60% 미만으로 줄어든 응답) 직후 응답의 컨텍스트도
    "기본·압축 요약"으로 다시 시작한다. 이 응답들의 입력 비용 전체와 이후 응답이 이것을 다시 읽은 비용이 기본이다.
  - 응답 N과 N+1 사이에 추가된 항목: 응답 N의 본문(이전 응답의 재사용), 도구 결과, 사용자 입력·알림·첨부(rendered가
    있는 attachment), 합성 응답 본문. 증가분 D = 컨텍스트(N+1) − 컨텍스트(N)를 나눈다.
      1) 응답 N 본문에 min(출력 N, D)를 먼저 준다(추론 블록이 컨텍스트에 남아 출력 토큰만큼 늘어나는 것을 기록으로 확인).
      2) 나머지를 다른 항목에 문자 수 추정 토큰 비례로 나눈다(이미지 블록은 1,500토큰으로 둔다). 다른 항목이 없으면
         응답 N 본문에 더한다.
  - 응답 N+1의 비용
      캐시 읽기 × 0.1: 기존 항목(기본 포함)에 크기 비례. 캐시 읽기가 기존 합보다 크면 초과분은 새 항목에 크기 비례.
      캐시 신규·비캐시 입력: 새 항목에 필요한 몫(D − 새 항목이 캐시로 읽힌 몫)까지는 새 항목의 "처음 기록" 비용이고,
        그보다 큰 초과분은 **캐시 재기록**이다(캐시 만료 뒤 기존 컨텍스트를 다시 쓴 비용). 압축 직후 재시작은 재기록이 아니라 기본.
      출력 × 5: 응답 텍스트, 도구 입력(명령·인자), 도구 입력(Edit·Write·NotebookEdit 본문), 추론으로 나눈다.
        추론 = 출력 − 텍스트·도구 입력 문자 추정.
  - 부모의 귀속 범주
      기본·압축 요약 컨텍스트 / 이전 작업에서 넘어온 컨텍스트(항목이 생긴 작업 ≠ 읽은 응답의 작업) / 캐시 재기록 /
      도구 결과(같은 작업 안의 처음 기록 + 다시 읽기) / 이전 응답의 재사용 / 사용자 입력·알림·첨부 / 출력 4종 /
      기타(미식별 증가분: 기록에 없는 컨텍스트 증가)
  - 하위 에이전트 범주: 기본(지시문), 캐시 재기록, 세션 문서 Read, 정책·스킬 읽기, 소스 읽기, 검색, 출력(그중 추론),
    이전 응답 재사용, 기타. 하위 에이전트는 작업이 하나라 넘어온 컨텍스트가 없다.
  - 생애 비용(도구 호출별) = 결과 처음 기록 비용 + 다음 압축까지 이후 응답이 다시 읽은 비용(작업 경계를 넘어서도 센다).
  - 작업 판정: (부모 넘어온 + 부모 재기록 + 하위 재기록) / 작업 전체 가 15% 미만 효율, 50% 이상 비효율, 그 사이 보통.
    작업 고유 = 작업 전체 − 넘어온 − 재기록(부모·하위).

도구 분류
  - Read: 경로로 나눈다. 세션 문서(세션 폴더, /logs/sessions/, 중앙 /claude/sessions/) > 대화 기록·작업 출력
    (~/.claude/projects, tool-results, .output, .jsonl) > 정책·스킬(.agent-policy/, asan-agent-policy/, state/bundles/,
    SKILL.md, AGENT_POLICY.md, CLAUDE.md, .claude/agents) > 테스트(tests/, .test., .spec., __tests__) > 스타일(.css 등) >
    소스 코드(코드 확장자, src/) > 프로젝트 문서(.md·.txt) > 기타.
  - Bash: 명령 위치만 본다. 따옴표 밖의 `|` `&&` `||` `;` `&` 줄바꿈 `(` `)`로 나눈 각 조각의 첫 단어(앞의 변수 대입·
    do/then/sudo/time/xargs 등 접두어 제외, heredoc 본문 제외)로 판정하고, 인자 속 파일명에는 반응하지 않는다.
    예외: python·node 등 인터프리터는 실행한 스크립트 경로가 명령이고, npm·npx는 하위 명령, git은 하위 명령을 본다.
    여러 조각이면 우선순위 보호 실행기·현황판 > 대화 기록·토큰 조회 > 검증(테스트·타입·린트) > API·네트워크 조회 > git >
    검색(grep·rg·find·git grep·ls-files) > 파일 읽기(cat·sed·head·tail·nl·awk·jq·diff) > 파일 조작 > 목록(ls·tree, "검색"으로
    표시) > 스크립트 실행 > 기타. 파일 읽기만은 읽은 대상 경로(단순 변수·cd 반영)로 세션 문서/정책·스킬/대화 기록·작업
    출력/소스·기타를 붙인다. 하위 범주에서 "Bash 파일 읽기(세션 문서)"는 세션 문서 Read에, "(정책·스킬)"은 정책·스킬
    읽기에, "(소스·기타)"는 소스 읽기에 넣는다.
  - Grep·Glob은 검색, Skill은 정책·스킬, Agent·Task는 Agent 호출, mcp__<server>__*는 MCP <server>, 나머지는 도구 이름.

출력 JSON 주요 키
  verification(token_usage.py와 합계 비교), totals, structure(비용 구조), tasks(작업별 합계·판정·부모 구성·도구 종류·
  하위 에이전트 집계), parent(전체 구성, 압축, 재기록 이벤트, 생애 비용 상위 호출), agents(에이전트별 범주·시작 컨텍스트·
  도구 종류·생애 상위), roles(역할별 범주·평균 시작 컨텍스트), shared_reads(둘 이상의 에이전트가 Read한 파일).

한계: 항목 배분은 문자 수 비례 추정(±10~20%)이다. 압축 요약 생성 호출 등 기록에 응답 행이 없는 API 호출은 세지 않는다.
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import os
import re
import shlex
import sys
from pathlib import Path

DEFAULT_TOKEN_USAGE = str(Path(__file__).resolve().with_name("token_usage.py"))
IMAGE_TOKENS = 1500
DROP_FROM, DROP_RATIO = 100_000, 0.6
REWRITE_EVENT = 1000  # 이 토큰 이상의 재기록만 이벤트 목록에 적는다(비용 합계에는 모든 초과분이 들어간다)
EDIT_TOOLS = {"edit", "multiedit", "write", "notebookedit", "create", "apply_patch"}
HOME = str(Path.home())


def load_token_usage(path: str):
    spec = importlib.util.spec_from_file_location("token_usage_central", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclass가 모듈을 찾을 수 있게 먼저 등록한다
    spec.loader.exec_module(module)
    return module


TU = None  # token_usage 모듈


def est(text: str) -> float:
    return TU.estimate_tokens(text)


def short(text: str, size: int = 120) -> str:
    text = str(text).replace(HOME, "~")
    text = re.sub(r"[^\s'\"]*/state/bundles/[^/\s]+/[^/\s]+/", "<번들>/", text)
    text = re.sub(r"[^\s'\"]*/\.claude/logs/sessions/[^/\s]+/", "<세션>/", text)
    return re.sub(r"\s+", " ", text)[:size]


# ---------------------------------------------------------------- 분류

CODE_EXT = re.compile(r"\.(tsx?|jsx?|mjs|cjs|json|py|sh|html|vue|svelte|ya?ml|toml|env\w*|d\.ts|lock|config)$")


def path_class(path: str, session_directory: str) -> str:
    p = path or ""
    if (session_directory and session_directory in p) or "/logs/sessions/" in p or "/claude/sessions/" in p:
        return "세션 문서"
    if "/.claude/projects/" in p or "/tool-results/" in p or p.endswith((".output", ".jsonl")):
        return "대화 기록·작업 출력"
    if (".agent-policy/" in p or "asan-agent-policy/" in p or "/state/bundles/" in p or p.endswith(("SKILL.md", "CLAUDE.md"))
            or "AGENT_POLICY.md" in p or "/.claude/agents/" in p):
        return "정책·스킬"
    if re.search(r"(^|/)(tests?|__tests__)/|\.(test|spec)\.", p):
        return "테스트"
    if re.search(r"\.(css|scss|sass|less)$", p):
        return "스타일"
    if CODE_EXT.search(p) or "/src/" in p or p.startswith("src/"):
        return "소스 코드"
    if re.search(r"\.(md|txt|mdx)$", p):
        return "프로젝트 문서"
    return "기타"


def split_segments(command: str) -> list[str]:
    """따옴표 밖의 | & ; 줄바꿈 ( ) 로 나눈다. heredoc 본문과 주석은 버린다."""
    segments, buf, quote, heredocs = [], [], None, []
    i, n = 0, len(command)
    while i < n:
        ch = command[i]
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            elif ch == "\\" and quote == '"' and i + 1 < n:
                buf.append(command[i + 1])
                i += 1
            i += 1
            continue
        if ch in "'\"":
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            buf.append(command[i:i + 2])
            i += 2
            continue
        if ch == "<" and command.startswith("<<", i) and not command.startswith("<<<", i):
            match = re.match(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1", command[i:])
            if match:
                heredocs.append(match.group(2))
                buf.append(command[i:i + match.end()])
                i += match.end()
                continue
        if ch == "&" and ((buf and buf[-1].endswith(">")) or command.startswith("&>", i)):
            buf.append(ch)
            i += 1
            continue
        if ch in "|&;\n()":
            segments.append("".join(buf))
            buf = []
            i += 1
            if ch == "\n" and heredocs:
                for delimiter in heredocs:
                    end = re.compile(r"^[ \t]*" + re.escape(delimiter) + r"[ \t]*$", re.M).search(command, i)
                    i = end.end() if end else n
                heredocs = []
            continue
        if ch == "#" and (not buf or buf[-1] in (" ", "\t")):
            j = command.find("\n", i)
            i = n if j < 0 else j
            continue
        buf.append(ch)
        i += 1
    segments.append("".join(buf))
    return [segment.strip() for segment in segments if segment.strip()]


def tokens_of(segment: str) -> list[str]:
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


NEUTRAL = {"cd", "pushd", "popd", "echo", "printf", "export", "set", "true", "false", ":", "done", "fi", "for", "esac",
           "case", "in", "sleep", "wait", "read", "test", "[", "[[", "]]", "local", "unset", "trap", "return", "exit",
           "break", "continue", "while", "until", "if", "elif", "else", "then", "do", "{", "}", "pwd", "date", "which",
           "type", "whoami", "uname", "basename", "dirname"}
PREFIX = {"do", "then", "else", "elif", "if", "while", "until", "!", "time", "nohup", "sudo", "env", "command", "exec",
          "builtin", "{"}
INTERPRETERS = re.compile(r"^(python[\d.]*|node|bash|sh|zsh|deno|bun|ruby|perl)$")
READERS = {"cat", "sed", "head", "tail", "nl", "less", "more", "awk", "jq", "diff", "cmp", "strings", "column", "bat", "xxd", "od"}
PROGRAM_FIRST = {"sed", "awk", "jq"}
FILTERS = {"wc", "cut", "sort", "uniq", "tr", "stat", "file", "realpath", "readlink", "xargs", "tee", "base64", "shasum", "md5"}
MANIPULATE = {"cp", "mv", "rm", "mkdir", "touch", "chmod", "ln", "rsync", "install", "unzip", "tar", "rmdir", "patch"}
VERIFY_WORDS = {"tsc", "eslint", "vitest", "prettier", "jest", "playwright", "biome"}
RANK = ["보호 실행기·현황판", "대화 기록·토큰 조회", "검증(테스트·타입·린트)", "API·네트워크 조회", "git", "검색", "파일 읽기",
        "파일 조작", "목록", "스크립트 실행", "필터", "기타"]


def segment_kind(tokens: list[str]) -> tuple[str | None, list[str]]:
    """조각 하나의 종류와, 파일 읽기일 때 읽은 대상 후보를 돌려준다. None은 판정에 쓰지 않는 조각이다."""
    while tokens and (tokens[0] in PREFIX or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[0])):
        tokens = tokens[1:]
    if tokens and tokens[0] == "timeout":
        tokens = tokens[2:]
    if not tokens:
        return None, []
    word = os.path.basename(tokens[0])
    rest = tokens[1:]
    if word == "xargs":
        rest = [t for t in rest if not t.startswith("-")]
        return segment_kind(rest) if rest else ("필터", [])
    if word in NEUTRAL:
        return None, []
    if INTERPRETERS.match(word):
        if word == "node" and "--test" in rest:
            return "검증(테스트·타입·린트)", []
        script = ""
        skip = False
        for token in rest:
            if skip:
                skip = False
                continue
            if token in ("-c", "-e", "-", "--eval", "-p"):
                return "스크립트 실행", []
            if token == "-m":
                skip = False
                script = "module"
                break
            if token in ("-W", "-X"):
                skip = True
                continue
            if token.startswith("-"):
                continue
            script = token
            break
        if "token_usage" in script:
            return "대화 기록·토큰 조회", []
        if "git_operations" in script or "/plugin/runtime/" in script or "agent-policy" in script or "/state/bundles/" in script:
            return "보호 실행기·현황판", []
        if not script:
            return "스크립트 실행", []
        return "스크립트 실행", []
    if word == "agent-policy":
        return "보호 실행기·현황판", []
    if word in ("npm", "npx", "pnpm", "yarn", "bunx"):
        sub = [t for t in rest if not t.startswith("-")]
        head = sub[0] if sub else ""
        if head in ("test", "t", "ci", "install", "i", "exec", "x") or (head == "run" and len(sub) > 1) or head in VERIFY_WORDS:
            return "검증(테스트·타입·린트)", []
        return "기타", []
    if word in VERIFY_WORDS:
        return "검증(테스트·타입·린트)", []
    if word in ("git", "gh"):
        index = 0
        while index < len(rest):
            token = rest[index]
            if token in ("-C", "-c", "--git-dir", "--work-tree"):
                index += 2
                continue
            if token.startswith("-"):
                index += 1
                continue
            break
        sub = rest[index] if index < len(rest) else ""
        if word == "git" and sub in ("grep", "ls-files", "ls-tree"):
            return "검색", []
        return "git", []
    if word in ("curl", "wget", "http", "https", "xh"):
        return "API·네트워크 조회", []
    if word in ("grep", "egrep", "fgrep", "rg", "ag", "find", "fd", "ack"):
        return "검색", []
    if word in ("ls", "tree", "du", "exa", "eza"):
        return "목록", []
    if word in READERS:
        if word == "sed" and any(t == "-i" or t.startswith("-i") for t in rest):
            return "파일 조작", []
        if word == "cat" and any(t.startswith(">") for t in rest):
            return "파일 조작", []
        targets, program_skipped = [], word not in PROGRAM_FIRST
        expect_value = False
        for token in rest:
            if expect_value:
                expect_value = False
                continue
            if token in ("-n", "-c", "-e", "-f", "-A", "-B", "-C") and word in ("head", "tail"):
                expect_value = True
                continue
            if token.startswith("-") or token.startswith(">") or token.startswith("<"):
                if word in PROGRAM_FIRST and token in ("-e", "-f"):
                    program_skipped = True
                continue
            if not program_skipped:
                program_skipped = True
                continue
            targets.append(token)
        return "파일 읽기", targets
    if word in MANIPULATE:
        return "파일 조작", []
    if word in FILTERS:
        return "필터", []
    return "기타", []


def bash_type(command: str, session_directory: str) -> str:
    variables, cwd, kinds, targets = {}, "", set(), []

    def expand(token: str) -> str:
        return re.sub(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?", lambda m: variables.get(m.group(1), m.group(0)), token)

    for segment in split_segments(command):
        tokens = [expand(token) for token in tokens_of(segment)]
        assigned = [t for t in tokens if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t)]
        if tokens and len(assigned) == len(tokens):
            for token in assigned:
                name, value = token.split("=", 1)
                variables[name] = value
            continue
        if tokens and tokens[0] in ("cd", "pushd"):
            path = next((t for t in tokens[1:] if not t.startswith("-")), "")
            cwd = path if path.startswith("/") or path.startswith("~") or not cwd else f"{cwd}/{path}"
            continue
        kind, found = segment_kind(tokens)
        if kind:
            kinds.add(kind)
        if kind == "파일 읽기":
            targets += [t if t.startswith(("/", "~")) or not cwd else f"{cwd}/{t}" for t in found]
    if not kinds:
        return "Bash 기타"
    best = min(kinds, key=RANK.index)
    if best == "목록":
        best = "검색"
    if best == "필터":
        best = "기타"
    if best == "파일 읽기":
        classes = [path_class(t, session_directory) for t in targets]
        for name in ("세션 문서", "정책·스킬", "대화 기록·작업 출력"):
            if name in classes:
                return f"Bash 파일 읽기({name})"
        return "Bash 파일 읽기(소스·기타)"
    return f"Bash {best}"


def tool_type(name: str, data: dict, session_directory: str) -> str:
    lowered = (name or "").lower()
    if lowered == "read":
        return f"Read {path_class(str(data.get('file_path') or data.get('path') or ''), session_directory)}"
    if lowered == "bash":
        return bash_type(str(data.get("command") or ""), session_directory)
    if lowered in ("grep", "glob"):
        return f"{name} 검색"
    if lowered in ("edit", "multiedit", "notebookedit"):
        return "Edit"
    if lowered in ("write", "create"):
        return "Write"
    if lowered in ("agent", "task"):
        return "Agent 호출"
    if lowered == "skill":
        return "Skill"
    if (name or "").startswith("mcp__"):
        return f"MCP {name.split('__')[1]}"
    return name or "?"


def coarse(kind: str) -> str:
    if kind in ("Read 세션 문서", "Bash 파일 읽기(세션 문서)"):
        return "세션 문서 Read"
    if kind in ("Read 정책·스킬", "Bash 파일 읽기(정책·스킬)", "Skill"):
        return "정책·스킬 읽기"
    if kind in ("Read 소스 코드", "Read 테스트", "Read 스타일", "Read 프로젝트 문서", "Read 기타", "Bash 파일 읽기(소스·기타)"):
        return "소스 읽기"
    if kind in ("Bash 검색", "Grep 검색", "Glob 검색"):
        return "검색"
    return "기타"


def target_of(name: str, data: dict) -> str:
    return short(data.get("command") or data.get("file_path") or data.get("path") or data.get("pattern")
                 or data.get("description") or data.get("skill") or data.get("query") or "")


# ---------------------------------------------------------------- 기록 읽기

class Response:
    __slots__ = ("key", "ts", "inp", "cc", "cr", "out_recorded", "thinking_recorded", "text", "cmd", "edit", "think",
                 "tools", "model")

    def __init__(self, key, ts, model):
        self.key, self.ts, self.model = key, ts, model
        self.inp = self.cc = self.cr = self.out_recorded = 0
        self.thinking_recorded = None
        self.text = self.cmd = self.edit = self.think = 0.0
        self.tools = []  # (id, name, input)

    @property
    def context(self):
        return self.inp + self.cc + self.cr

    @property
    def out(self):
        return max(self.out_recorded, self.text + self.cmd + self.edit + self.think)

    def cost(self):
        return self.cc * 1.25 + self.cr * 0.1 + self.inp + self.out * 5


class Item:
    __slots__ = ("group", "kind", "task", "size", "estimate", "call", "chars", "life", "target", "name", "data", "ts")

    def __init__(self, group, kind, task, estimate, ts, call=None, chars=0, target="", name="", data=None):
        self.group, self.kind, self.task, self.estimate, self.ts = group, kind, task, estimate, ts
        self.call, self.chars, self.target, self.name, self.data = call, chars, target, name, data
        self.size = 0.0
        self.life = 0.0


def user_kind(text: str, row: dict) -> str:
    if "<task-notification>" in text or "[Subagent hand-back]" in text or text.startswith("Another Claude session"):
        return "하위 에이전트 회신·알림"
    if text.lstrip().startswith("<") or row.get("isMeta"):
        return "알림·시스템"
    return "사용자 입력"


def parse(path: Path, until: str, task_for, session_directory: str):
    """응답 목록, 응답 i 뒤에 추가된 항목(after[i], i=-1은 첫 응답 전), 압축 위치, 호출 정보."""
    rows = []
    for line in path.open(encoding="utf-8", errors="ignore"):
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if row.get("type") not in ("assistant", "user", "attachment", "system"):
            continue
        ts = row.get("timestamp", "")
        if until and ts and ts >= until:
            continue
        rows.append(row)
    final = {}
    for row in rows:
        message = row.get("message") if isinstance(row.get("message"), dict) else {}
        if row.get("type") == "assistant" and message.get("role") == "assistant":
            key = message.get("id") or row.get("uuid")
            usage = message.get("usage")
            if usage:
                final[key] = usage
            else:
                final.setdefault(key, {})
    kept = {key for key, usage in final.items()
            if (usage.get("input_tokens") or 0) + (usage.get("cache_creation_input_tokens") or 0)
            + (usage.get("cache_read_input_tokens") or 0) or usage.get("output_tokens")}
    responses, index_of, after, compact_after = [], {}, collections.defaultdict(list), set()
    calls = {}  # call id -> (task, name, data)
    last_ts = ""
    for row in rows:
        ts = row.get("timestamp") or last_ts
        last_ts = ts
        current = len(responses) - 1
        message = row.get("message") if isinstance(row.get("message"), dict) else {}
        kind = row.get("type")
        if kind == "system":
            if row.get("subtype") == "compact_boundary":
                compact_after.add(current)
            continue
        if kind == "assistant" and message.get("role") == "assistant":
            key = message.get("id") or row.get("uuid")
            content = message.get("content") if isinstance(message.get("content"), list) else []
            if key not in kept:
                text = "".join(str(b.get("text", "")) for b in content if isinstance(b, dict))
                if text:
                    after[current].append(Item("이전 응답의 재사용", "합성 응답", task_for(ts), est(text), ts))
                continue
            if key not in index_of:
                index_of[key] = len(responses)
                responses.append(Response(key, ts, message.get("model", "")))
            item = responses[index_of[key]]
            usage = final.get(key) or {}
            item.inp = usage.get("input_tokens", 0) or 0
            item.cc = usage.get("cache_creation_input_tokens", 0) or 0
            item.cr = usage.get("cache_read_input_tokens", 0) or 0
            item.out_recorded = usage.get("output_tokens", 0) or 0
            item.thinking_recorded = (usage.get("output_tokens_details") or {}).get("thinking_tokens")
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text":
                    item.text += est(block.get("text", ""))
                elif block.get("type") == "thinking":
                    item.think += est(block.get("thinking", ""))
                elif block.get("type") == "tool_use":
                    data = block.get("input") or {}
                    size = est(json.dumps(data, ensure_ascii=False))
                    if (block.get("name") or "").lower() in EDIT_TOOLS:
                        item.edit += size
                    else:
                        item.cmd += size
                    item.tools.append((block.get("id"), block.get("name"), data))
                    calls[block.get("id")] = (task_for(item.ts), block.get("name"), data)
            continue
        if kind == "attachment":
            rendered = row.get("rendered")
            if rendered:
                text = TU.text_of(rendered)
                after[current].append(Item("사용자 입력·알림·첨부", user_kind(text, row) if row.get("attachment", {}).get("type")
                                           == "queued_command" else "첨부", task_for(ts), est(text), ts, chars=len(text)))
            continue
        if kind == "user" and message.get("role") == "user":
            content = message.get("content")
            blocks = [{"type": "text", "text": content}] if isinstance(content, str) else (content or [])
            for block in blocks:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_result":
                    value = block.get("content")
                    text = TU.text_of(value)
                    images = sum(1 for b in value if isinstance(b, dict) and b.get("type") == "image") if isinstance(value, list) else 0
                    call = block.get("tool_use_id")
                    _, name, data = calls.get(call, ("", "?", {}))
                    after[current].append(Item("도구 결과", tool_type(name, data, session_directory), task_for(ts),
                                               est(text) + images * IMAGE_TOKENS, ts, call=call, chars=len(text),
                                               target=target_of(name, data), name=name, data=data))
                elif block.get("type") == "text":
                    text = block.get("text", "")
                    after[current].append(Item("사용자 입력·알림·첨부", "압축 요약" if row.get("isCompactSummary") else user_kind(text, row),
                                               task_for(ts), est(text), ts, chars=len(text)))
                elif block.get("type") == "image":
                    after[current].append(Item("사용자 입력·알림·첨부", "첨부", task_for(ts), IMAGE_TOKENS, ts))
    return responses, after, compact_after


# ---------------------------------------------------------------- 귀속 계산

class Ledger:
    """(응답 작업, 범주, 세부) → 비용. 항목의 생애 비용도 함께 쌓는다."""

    def __init__(self):
        self.cost = collections.defaultdict(float)
        self.items = []
        self.rewrites = []
        self.bases = []
        self.unexplained = 0

    def add(self, task, group, kind, value, item=None):
        if value:
            self.cost[(task, group, kind)] += value
            if item is not None:
                item.life += value


def attribute(responses, after, compact_after, task_for, carried_label=True):
    ledger = Ledger()
    sources = []  # Item 또는 base Item
    previous = None
    for index, response in enumerate(responses):
        task = task_for(response.ts)
        input_cost = response.cc * 1.25 + response.cr * 0.1 + response.inp
        drop = previous is not None and previous.context > DROP_FROM and response.context < previous.context * DROP_RATIO
        if previous is None or (index - 1) in compact_after or drop:
            base = Item("기본", "기본" if previous is None else "압축 요약", task, 0, response.ts)
            base.size = response.context
            sources = [base]
            ledger.bases.append({"at": TU.kst(response.ts), "task": task, "context": response.context,
                                 "kind": base.kind})
            ledger.add(task, "기본", base.kind, input_cost, base)
            ledger.items.extend(i for i in after.get(index - 1, []) if i.group == "도구 결과")  # 압축에 접힌 결과(생애 0)
        else:
            new = after.get(index - 1, [])
            own = Item("이전 응답의 재사용", "응답 본문", task_for(previous.ts), 0, previous.ts)
            delta = response.context - previous.context
            old_total = sum(s.size for s in sources) or 1
            if delta > 0:
                own.size = min(previous.out, delta)
                rest = delta - own.size
                weight = sum(i.estimate for i in new)
                if rest > 0 and weight > 0:
                    for i in new:
                        i.size = rest * i.estimate / weight
                else:
                    own.size += rest
                    for i in new:
                        i.size = 0.0
            else:
                ledger.unexplained += 1
                scale = response.context / old_total if old_total else 0
                for s in sources:
                    s.size *= scale
                old_total = sum(s.size for s in sources) or 1
                own.size = 0.0
                for i in new:
                    i.size = 0.0
                delta = 0
            fresh = [own] + new
            read_old = min(response.cr, old_total)
            read_new = max(0.0, min(response.cr - old_total, delta))
            written = response.cc + response.inp
            written_cost = response.cc * 1.25 + response.inp
            need = max(0.0, delta - read_new)
            written_new = min(written, need)
            rewrite = written - written_new
            for s in sources:
                share = read_old * 0.1 * s.size / old_total
                charge(ledger, task, s, share)
            fresh_cost = read_new * 0.1 + (written_cost * written_new / written if written else 0)
            if delta > 0:
                for i in fresh:
                    charge(ledger, task, i, fresh_cost * i.size / delta)
            if rewrite > 0 and written:
                value = written_cost * rewrite / written
                ledger.add(task, "캐시 재기록", "캐시 재기록", value)
                gap = (TU.parse_ts(response.ts) - TU.parse_ts(previous.ts)).total_seconds() / 60
                if rewrite >= REWRITE_EVENT:
                    ledger.rewrites.append({"at": TU.kst(response.ts), "task": task, "gap_min": round(gap),
                                            "tokens": round(rewrite), "cost": round(value)})
            sources.extend(i for i in fresh if i.size > 0)
            ledger.items.extend(i for i in new if i.group == "도구 결과")
        out = response.out
        ledger.add(task, "출력", "응답 텍스트", response.text * 5)
        ledger.add(task, "출력", "도구 입력(명령·인자)", response.cmd * 5)
        ledger.add(task, "출력", "도구 입력(Edit·Write 본문)", response.edit * 5)
        ledger.add(task, "출력", "추론", (out - response.text - response.cmd - response.edit) * 5)
        previous = response
    return ledger


def charge(ledger, task, source, value):
    if source.group == "기본":
        ledger.add(task, "기본", source.kind, value, source)
    elif source.task != task:
        ledger.add(task, "넘어온", source.group + "|" + source.kind, value, source)
    else:
        ledger.add(task, source.group, source.kind, value, source)


# ---------------------------------------------------------------- 집계 보기

PARENT_ORDER = ["기본·압축 요약 컨텍스트", "이전 작업에서 넘어온 컨텍스트", "캐시 재기록", "도구 결과", "이전 응답의 재사용",
                "사용자 입력·알림·첨부", "출력: 추론", "출력: 도구 입력(명령·인자)", "출력: 도구 입력(Edit·Write 본문)",
                "출력: 응답 텍스트", "기타(미식별 증가분)"]
AGENT_ORDER = ["기본(지시문)", "캐시 재기록", "세션 문서 Read", "정책·스킬 읽기", "소스 읽기", "검색", "출력", "이전 응답 재사용", "기타"]


def parent_group(group, kind):
    if group == "기본":
        return "기본·압축 요약 컨텍스트"
    if group == "넘어온":
        return "이전 작업에서 넘어온 컨텍스트"
    if group == "출력":
        return f"출력: {kind}"
    return group


def agent_group(group, kind):
    if group == "기본":
        return "기본(지시문)"
    if group == "캐시 재기록":
        return "캐시 재기록"
    if group == "출력":
        return "출력"
    if group == "이전 응답의 재사용":
        return "이전 응답 재사용"
    if group == "도구 결과":
        return coarse(kind)
    return "기타"


def r(value):
    return round(value, 1)


def tool_table(responses, items_by_call, ledger, task, results_task_filter=True):
    """작업 안에서 한 호출 수·결과 문자·같은 작업 안의 결과 귀속 비용."""
    rows = collections.defaultdict(lambda: {"calls": 0, "chars": 0, "cost": 0.0})
    for response in responses:
        for call, name, data in response.tools:
            item = items_by_call.get(call)
            kind = item.kind if item else None
            if kind is None:
                continue
            rows[kind]["calls"] += 1
            rows[kind]["chars"] += item.chars
    for (t, group, kind), value in ledger.cost.items():
        if t == task and group == "도구 결과":
            rows[kind]["cost"] += value
    return sorted(({"type": k, "calls": v["calls"], "chars": v["chars"], "cost": r(v["cost"])} for k, v in rows.items()),
                  key=lambda row: -row["cost"])


def main():
    global TU
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--session", required=True)
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--until", default="")
    parser.add_argument("--tasks", required=True)
    parser.add_argument("--session-directory", default="")
    parser.add_argument("--out", required=True)
    parser.add_argument("--token-usage", default=DEFAULT_TOKEN_USAGE)
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--agent-top", type=int, default=8)
    args = parser.parse_args()
    TU = load_token_usage(args.token_usage)
    until = TU.parse_ts(args.until).astimezone(TU.timezone.utc).isoformat().replace("+00:00", "Z") if args.until else ""
    project_dir = Path(os.path.expanduser(args.project_dir))
    path = project_dir / f"{args.session}.jsonl"
    tasks, overrides = TU.load_tasks(args.tasks)
    session_directory = args.session_directory
    task_ids = [t["id"] for t in tasks]
    labels = {t["id"]: t.get("label", "") for t in tasks}

    def task_for(ts):
        return TU.task_of(ts, tasks)

    # 부모
    p_responses, p_after, p_compact = parse(path, until, task_for, session_directory)
    p_ledger = attribute(p_responses, p_after, p_compact, task_for)
    p_items = {i.call: i for i in p_ledger.items}

    # 하위 에이전트
    agents = []
    for transcript in sorted((path.with_suffix("") / "subagents").glob("agent-*.jsonl")):
        identifier = transcript.stem.removeprefix("agent-")
        try:
            meta = json.loads(transcript.with_suffix(".meta.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            meta = {}
        probe, _, _ = parse(transcript, until, lambda ts: "-", session_directory)
        if not probe:
            continue
        task = next((t for prefix, t in overrides.items() if identifier.startswith(prefix)), None) or task_for(probe[0].ts)
        fixed = lambda ts, task=task: task
        responses, after, compact = parse(transcript, until, fixed, session_directory)
        ledger = attribute(responses, after, compact, fixed)
        agents.append({"id": identifier, "kind": meta.get("agentType", "?"), "description": meta.get("description", ""),
                       "task": task, "responses": responses, "ledger": ledger})
    agents.sort(key=lambda a: a["responses"][0].ts)

    # 검증: token_usage.py와 같은 기록을 같은 방식으로 합산
    host = TU.ClaudeHost()
    tu_parent = host.load(path, until)
    tu_agents = host.agents(path, until)
    tu_parent_cost = TU.cost(TU.total(tu_parent.responses))
    tu_agent_cost = sum(TU.cost(TU.total(a.transcript.responses)) for a in tu_agents)
    mine_parent = sum(v for v in p_ledger.cost.values())
    mine_agents = sum(sum(a["ledger"].cost.values()) for a in agents)
    verification = {
        "token_usage": {"parent": round(tu_parent_cost), "agents": round(tu_agent_cost), "total": round(tu_parent_cost + tu_agent_cost),
                        "parent_responses": len(tu_parent.responses), "agent_count": len(tu_agents),
                        "agent_responses": sum(len(a.transcript.responses) for a in tu_agents)},
        "attribution": {"parent": r(mine_parent), "agents": r(mine_agents), "total": r(mine_parent + mine_agents),
                        "parent_responses": len(p_responses), "agent_count": len(agents),
                        "agent_responses": sum(len(a["responses"]) for a in agents)},
        "parent_response_keys_equal": [x.key for x in tu_parent.responses] == [x.key for x in p_responses],
        "parent_unexplained_shrinks": p_ledger.unexplained,
        "agent_unexplained_shrinks": sum(a["ledger"].unexplained for a in agents),
    }
    verification["match"] = abs(mine_parent - tu_parent_cost) < 1.0 and abs(mine_agents - tu_agent_cost) < 1.0

    # 부모 작업별 구성
    p_by_task = collections.defaultdict(list)
    for response in p_responses:
        p_by_task[task_for(response.ts)].append(response)
    all_tasks = task_ids + [t for t in sorted({task_for(x.ts) for x in p_responses} | {a["task"] for a in agents}) if t not in task_ids]

    def groups_of(ledger, task, mapper, order):
        out = collections.OrderedDict((name, 0.0) for name in order)
        for (t, group, kind), value in ledger.cost.items():
            if task is None or t == task:
                out[mapper(group, kind)] = out.get(mapper(group, kind), 0.0) + value
        return {k: r(v) for k, v in out.items() if v}

    def sum_where(ledger, task, group):
        return sum(v for (t, g, _), v in ledger.cost.items() if (task is None or t == task) and g == group)

    task_rows = []
    for task in all_tasks:
        responses = p_by_task.get(task, [])
        parent_cost = sum(x.cost() for x in responses)
        members = [a for a in agents if a["task"] == task]
        agent_cost = sum(sum(a["ledger"].cost.values()) for a in members)
        carried = sum_where(p_ledger, task, "넘어온")
        rewrite_parent = sum_where(p_ledger, task, "캐시 재기록")
        rewrite_agents = sum(sum_where(a["ledger"], None, "캐시 재기록") for a in members)
        total = parent_cost + agent_cost
        waste = carried + rewrite_parent + rewrite_agents
        share = waste / total * 100 if total else 0
        user_kinds = collections.defaultdict(float)
        carried_kinds = collections.defaultdict(float)
        for (t, group, kind), value in p_ledger.cost.items():
            if t == task and group == "사용자 입력·알림·첨부":
                user_kinds[kind] += value
            if t == task and group == "넘어온":
                carried_kinds[kind] += value
        agent_tools = collections.defaultdict(lambda: {"calls": 0, "chars": 0, "cost": 0.0})
        agent_groups = collections.defaultdict(float)
        for a in members:
            for item in a["ledger"].items:
                row = agent_tools[item.kind]
                row["calls"] += 1
                row["chars"] += item.chars
                row["cost"] += item.life
            for (t, group, kind), value in a["ledger"].cost.items():
                agent_groups[agent_group(group, kind)] += value
        task_rows.append({
            "id": task, "label": labels.get(task, ""),
            "start": next((t["start"] for t in tasks if t["id"] == task), ""),
            "total": r(total), "parent": r(parent_cost), "agents": r(agent_cost), "agent_count": len(members),
            "carried": r(carried), "rewrite_parent": r(rewrite_parent), "rewrite_agents": r(rewrite_agents),
            "carried_plus_rewrite": r(waste), "share_pct": round(share, 1), "unique": r(total - waste),
            "verdict": "효율" if share < 15 else "비효율" if share >= 50 else "보통",
            "parent_detail": {
                "responses": len(responses), "calls": sum(len(x.tools) for x in responses),
                "context_start": responses[0].context if responses else 0,
                "context_max": max((x.context for x in responses), default=0),
                "usage": {"cr": sum(x.cr for x in responses), "cc": sum(x.cc for x in responses), "in": sum(x.inp for x in responses),
                          "out": r(sum(x.out for x in responses)), "out_recorded": sum(x.out_recorded for x in responses)},
                "groups": groups_of(p_ledger, task, parent_group, PARENT_ORDER),
                "user_kinds": {k: r(v) for k, v in sorted(user_kinds.items(), key=lambda kv: -kv[1])},
                "carried_by_kind": {k: r(v) for k, v in sorted(carried_kinds.items(), key=lambda kv: -kv[1])},
                "tool_types": tool_table(responses, p_items, p_ledger, task),
            },
            "agent_ids": [a["id"][:8] for a in members],
            "agent_groups": {k: r(agent_groups[k]) for k in AGENT_ORDER if agent_groups.get(k)},
            "agent_tool_types": sorted(({"type": k, "calls": v["calls"], "chars": v["chars"], "cost": r(v["cost"])}
                                        for k, v in agent_tools.items()), key=lambda row: -row["cost"]),
        })

    # 에이전트별
    agent_rows, roles = [], collections.OrderedDict()
    shared = collections.defaultdict(lambda: {"agents": set(), "reads": 0, "chars": 0, "lifetime": 0.0})
    for a in agents:
        ledger, responses = a["ledger"], a["responses"]
        groups = groups_of(ledger, None, agent_group, AGENT_ORDER)
        reasoning = sum(v for (_, g, k), v in ledger.cost.items() if g == "출력" and k == "추론")
        tools = collections.defaultdict(lambda: {"calls": 0, "chars": 0, "cost": 0.0})
        for item in ledger.items:
            tools[item.kind]["calls"] += 1
            tools[item.kind]["chars"] += item.chars
            tools[item.kind]["cost"] += item.life
            if (item.name or "").lower() == "read":
                file = short((item.data or {}).get("file_path", ""), 300)
                entry = shared[file]
                entry["agents"].add(a["id"][:8])
                entry["reads"] += 1
                entry["chars"] += item.chars
                entry["lifetime"] += item.life
        cost_total = sum(ledger.cost.values())
        row = {"id": a["id"][:8], "full_id": a["id"], "kind": a["kind"], "role": a["kind"].rsplit(":", 1)[-1],
               "description": a["description"], "task": a["task"], "period": f"{TU.kst(responses[0].ts)}~{TU.kst(responses[-1].ts)}",
               "responses": len(responses), "calls": sum(len(x.tools) for x in responses),
               "context_start": responses[0].context, "context_max": max(x.context for x in responses),
               "cost": r(cost_total), "groups": groups, "reasoning": r(reasoning),
               "thinking_recorded_tokens": sum(x.thinking_recorded or 0 for x in responses),
               "rewrites": ledger.rewrites,
               "tool_types": sorted(({"type": k, "calls": v["calls"], "chars": v["chars"], "cost": r(v["cost"])} for k, v in tools.items()),
                                    key=lambda x: -x["cost"]),
               "top_lifetime": [{"cost": r(i.life), "type": i.kind, "chars": i.chars, "target": i.target}
                                for i in sorted(ledger.items, key=lambda i: -i.life)[: args.agent_top]]}
        agent_rows.append(row)
        role = roles.setdefault(row["role"], {"count": 0, "cost": 0.0, "start_contexts": [], **{k: 0.0 for k in AGENT_ORDER},
                                              "reasoning": 0.0})
        role["count"] += 1
        role["cost"] += cost_total
        role["start_contexts"].append(row["context_start"])
        role["reasoning"] += reasoning
        for k, v in groups.items():
            role[k] += v
    role_rows = {}
    for name, role in roles.items():
        starts = role.pop("start_contexts")
        role_rows[name] = {k: (r(v) if isinstance(v, float) else v) for k, v in role.items()}
        role_rows[name]["avg_start_context"] = round(sum(starts) / len(starts))

    # 부모 전체
    top = sorted(p_ledger.items, key=lambda i: -i.life)[: args.top]
    parent_total = {
        "responses": len(p_responses), "calls": sum(len(x.tools) for x in p_responses), "cost": r(mine_parent),
        "groups": groups_of(p_ledger, None, parent_group, PARENT_ORDER),
        "bases": p_ledger.bases, "rewrites": p_ledger.rewrites,
        "thinking_recorded_tokens": sum(x.thinking_recorded or 0 for x in p_responses),
        "top_lifetime": [{"cost": r(i.life), "task": i.task, "type": i.kind, "chars": i.chars, "target": i.target} for i in top],
    }

    rewrite_parent = sum_where(p_ledger, None, "캐시 재기록")
    rewrite_agents = sum(sum_where(a["ledger"], None, "캐시 재기록") for a in agents)
    carried = sum_where(p_ledger, None, "넘어온")
    grand = mine_parent + mine_agents
    sub_groups = collections.defaultdict(float)
    for row in agent_rows:
        for k, v in row["groups"].items():
            sub_groups[k] += v
    structure = {
        "total": r(grand),
        "agents": r(mine_agents),
        "parent_carried": r(carried),
        "rewrite_parent": r(rewrite_parent), "rewrite_agents": r(rewrite_agents),
        "parent_base": r(sum_where(p_ledger, None, "기본")),
        "agent_base": r(sub_groups.get("기본(지시문)", 0)),
        "agent_session_docs": r(sub_groups.get("세션 문서 Read", 0)),
        "agent_policy": r(sub_groups.get("정책·스킬 읽기", 0)),
        "agent_source": r(sub_groups.get("소스 읽기", 0)),
        "agent_search": r(sub_groups.get("검색", 0)),
        "agent_output": r(sub_groups.get("출력", 0)),
        "agent_reasoning": r(sum(row["reasoning"] for row in agent_rows)),
        "agent_prev_reuse": r(sub_groups.get("이전 응답 재사용", 0)),
        "agent_other": r(sub_groups.get("기타", 0)),
    }
    verdicts = collections.Counter(row["verdict"] for row in task_rows if row["total"])
    totals = {"parent": r(mine_parent), "agents": r(mine_agents), "total": r(grand),
              "agents_share_pct": round(mine_agents / grand * 100, 1) if grand else 0,
              "carried": r(carried), "rewrite_parent": r(rewrite_parent), "rewrite_agents": r(rewrite_agents),
              "carried_plus_rewrite": r(carried + rewrite_parent + rewrite_agents),
              "share_pct": round((carried + rewrite_parent + rewrite_agents) / grand * 100, 1) if grand else 0,
              "responses": len(p_responses) + sum(len(a["responses"]) for a in agents),
              "tasks": len([row for row in task_rows if row["total"]]), "agent_count": len(agents),
              "verdicts": {"효율": verdicts["효율"], "보통": verdicts["보통"], "비효율": verdicts["비효율"]}}
    shared_rows = sorted(({"file": k, "agents": sorted(v["agents"]), "reads": v["reads"], "chars": v["chars"],
                           "lifetime": r(v["lifetime"])} for k, v in shared.items() if len(v["agents"]) > 1),
                         key=lambda x: -x["lifetime"])
    result = {"meta": {"session": args.session, "transcript": str(path), "until": until, "tasks_file": args.tasks,
                       "session_directory": session_directory, "weights": TU.WEIGHTS},
              "verification": verification, "totals": totals, "structure": structure, "tasks": task_rows,
              "parent": parent_total, "agents": agent_rows, "roles": role_rows, "shared_reads": shared_rows}
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

    fm = TU.fmt
    print(f"검증 token_usage 부모 {verification['token_usage']['parent']:,} 하위 {verification['token_usage']['agents']:,} | "
          f"귀속 부모 {mine_parent:,.1f} 하위 {mine_agents:,.1f} | 일치 {verification['match']}")
    for row in task_rows:
        print(f"{row['id']} {row['label'][:24]:24} 전체 {fm(row['total'])} 부모 {fm(row['parent'])} 하위 {fm(row['agents'])}({row['agent_count']}) "
              f"넘어온 {fm(row['carried'])} 재기록 {fm(row['rewrite_parent'])}+{fm(row['rewrite_agents'])} {row['share_pct']}% {row['verdict']}")
    print(f"합계 {fm(grand)} 넘어온+재기록 {fm(totals['carried_plus_rewrite'])} {totals['share_pct']}% → {args.out}")


if __name__ == "__main__":
    main()
