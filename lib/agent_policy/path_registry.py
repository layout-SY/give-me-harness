"""소비자 프로젝트 경로 등록부.

정책 문서는 소비자 경로를 직접 쓰지 않고 ``{{PATH:<범위>:<키>}}``로 등록부를 참조한다.
범위는 ``common``(두 프로젝트에 같은 경로로 있음) 또는 프로젝트 id(그 프로젝트에만 있음)다.
렌더할 때 실제 경로로 바꾸고, audit는 등록된 경로가 각 프로젝트 기준 branch 커밋에 있는지와
문서가 경로를 직접 쓰지 않았는지만 확인한다. 기능이 설명과 같은지는 판정하지 않는다.
"""

from __future__ import annotations

import fnmatch
import json
import re
import subprocess
from pathlib import Path
from typing import Mapping

COMMON = "common"
_SEGMENT = r"[A-Za-z0-9_][A-Za-z0-9_-]*"
REFERENCE = re.compile(r"\{\{PATH:([a-z0-9-]+):(" + _SEGMENT + r"(?:\." + _SEGMENT + r")*)\}\}")
_REFERENCE_LIKE = re.compile(r"\{\{PATH:[^}\n]*\}\}")
_KEY_SEGMENT = re.compile(_SEGMENT)
_ROOTS = ("src/", "tests/", "public/", "scripts/")
# src/를 생략한 FSD 계층 표기(`pages/ec-*`)도 소비자 경로로 본다.
_SHORT_LAYERS = ("app/", "pages/", "widgets/", "features/", "entities/", "shared/")
_INLINE_CODE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
_TOKEN_SPLIT = re.compile(r"[\s\"'(),;=]+")
_FORBIDDEN_VALUE = re.compile(r"(^/)|(\.\./)|(^\.\.)|[:{}<>\s\\]")
_GLOB = ("*", "?", "[")
DIR_KEY = "dir"

Registry = dict[str, dict[str, str]]
Tree = tuple[set[str], set[str]]


def flatten(tree: object, prefix: str = "") -> tuple[dict[str, str], list[str]]:
    """중첩 등록부를 ``a.b.c`` 키로 펼치고 형식 문제를 모은다."""

    entries: dict[str, str] = {}
    issues: list[str] = []
    if not isinstance(tree, dict):
        return entries, [f"path registry node must be an object: {prefix or '<root>'}"]
    for name, value in tree.items():
        key = f"{prefix}.{name}" if prefix else str(name)
        if not isinstance(name, str) or not _KEY_SEGMENT.fullmatch(name):
            issues.append(f"invalid path registry key: {key}")
            continue
        if isinstance(value, dict):
            nested, nested_issues = flatten(value, key)
            entries.update(nested)
            issues.extend(nested_issues)
            continue
        if not isinstance(value, str):
            issues.append(f"invalid path registry value: {key}")
            continue
        problem = value_problem(name, value)
        if problem:
            issues.append(f"invalid path registry value: {key} -> {value} ({problem})")
            continue
        entries[key] = value
    return entries, issues


def value_problem(name: str, value: str) -> str | None:
    if not value.startswith(_ROOTS):
        return "src/·tests/·public/·scripts/ 아래 경로만 등록한다"
    if _FORBIDDEN_VALUE.search(value):
        return "상대 이동·절대 경로·행 번호·중괄호·자리표시자·공백은 쓰지 않는다"
    if (name == DIR_KEY) != value.endswith("/"):
        return "폴더는 '/'로 끝내고 키 이름을 dir로, 파일·glob은 dir 아닌 키로 둔다"
    return None


def load(registry_root: Path) -> tuple[Registry, list[str]]:
    """등록부 폴더의 ``<범위>.json``을 모두 읽는다."""

    registry: Registry = {}
    issues: list[str] = []
    for path in sorted(registry_root.glob("*.json")):
        try:
            tree = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            issues.append(f"cannot read path registry {path.name}: {error}")
            continue
        entries, problems = flatten(tree)
        registry[path.stem] = entries
        issues.extend(f"{path.stem}: {problem}" for problem in problems)
    return registry, issues


def resolve(text: str, registry: Mapping[str, Mapping[str, str]]) -> str:
    """알려진 참조만 실제 경로로 바꾼다. 모르는 참조는 그대로 두어 audit가 잡게 한다."""

    return REFERENCE.sub(
        lambda match: registry.get(match.group(1), {}).get(match.group(2), match.group(0)), text
    )


def references(text: str) -> list[tuple[str, str]]:
    return REFERENCE.findall(text)


def malformed_references(text: str) -> list[str]:
    """``{{PATH:``로 시작하지만 참조 문법이 아닌 것. 규칙 설명용 ``<범위>`` 표기는 제외한다."""

    return [
        candidate
        for candidate in _REFERENCE_LIKE.findall(text)
        if not REFERENCE.fullmatch(candidate) and "<" not in candidate
    ]


def _prose_lines(text: str):
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if not fenced:
            yield line


def literal_paths(text: str) -> list[str]:
    """코드 블록 밖 inline code에 직접 쓴 소비자 경로. 참조와 ``<...>`` 자리표시자는 제외한다."""

    found: list[str] = []
    for line in _prose_lines(text):
        for span in _INLINE_CODE.findall(line):
            for token in _TOKEN_SPLIT.split(span):
                if not token or "{{PATH:" in token or "<" in token:
                    continue
                if token.startswith(_ROOTS) or token.startswith(_SHORT_LAYERS):
                    found.append(token)
    return found


def git_tree(repo: Path, branch: str) -> Tree | None:
    """기준 branch 커밋의 파일·폴더 목록. 작업 트리 상태와 무관하다."""

    completed = subprocess.run(
        ("git", "-C", str(repo), "ls-tree", "-r", "--name-only", "-z", f"refs/heads/{branch}"),
        capture_output=True,
        check=False,
    )
    if completed.returncode != 0:
        return None
    files = {name for name in completed.stdout.decode("utf-8").split("\0") if name}
    dirs = {"/".join(name.split("/")[:depth]) for name in files for depth in range(1, name.count("/") + 1)}
    return files, dirs


def entry_exists(value: str, files: set[str], dirs: set[str]) -> bool:
    if any(mark in value for mark in _GLOB):
        return any(fnmatch.fnmatchcase(name, value) for name in files | dirs)
    if value.endswith("/"):
        return value[:-1] in dirs
    return value in files


def audit(
    registry_root: Path,
    scopes: tuple[str, ...],
    documents: Mapping[Path, str | None],
    trees: Mapping[str, Tree | None],
    base: Path | None = None,
) -> list[str]:
    """등록부 형식, 문서의 직접 경로·참조, 등록 경로의 존재를 확인한다.

    documents는 문서 경로와 소유 프로젝트(공통 문서는 None)이고, trees는 확인할 프로젝트의
    기준 branch 목록(읽지 못하면 None)이다. trees에 없는 프로젝트는 존재 확인을 건너뛴다.
    """

    issues: list[str] = []
    present = {path.stem for path in registry_root.glob("*.json")}
    issues.extend(f"unexpected path registry file: {name}.json" for name in sorted(present - set(scopes)))
    issues.extend(f"missing path registry file: {name}.json" for name in scopes if name not in present)
    registry, problems = load(registry_root)
    issues.extend(problems)
    registry = {scope: entries for scope, entries in registry.items() if scope in scopes}

    used: set[tuple[str, str]] = set()
    for path, owner in sorted(documents.items()):
        name = path.relative_to(base).as_posix() if base else str(path)
        text = path.read_text(encoding="utf-8")
        issues.extend(f"literal consumer path (use {{{{PATH:...}}}}): {name} -> {token}"
                      for token in literal_paths(text))
        issues.extend(f"malformed path reference: {name} -> {token}" for token in malformed_references(text))
        for scope, key in references(text):
            marker = f"{{{{PATH:{scope}:{key}}}}}"
            if key not in registry.get(scope, {}):
                issues.append(f"unknown path reference: {name} -> {marker}")
            elif owner is not None and scope not in (COMMON, owner):
                issues.append(f"path reference outside its project: {name} -> {marker}")
            used.add((scope, key))

    for scope, entries in sorted(registry.items()):
        issues.extend(f"unused path registry entry: {scope}:{key}"
                      for key in sorted(entries) if (scope, key) not in used)

    for project in scopes:
        if project == COMMON or project not in trees:
            continue
        tree = trees[project]
        if tree is None:
            issues.append(f"cannot read base branch tree: {project}")
            continue
        files, dirs = tree
        for scope in (COMMON, project):
            for key, value in sorted(registry.get(scope, {}).items()):
                if not entry_exists(value, files, dirs):
                    issues.append(f"registered path missing on {project} base branch: {scope}:{key} -> {value}")
    return issues
