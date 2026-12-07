from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))

from agent_policy import core, path_registry  # noqa: E402


def write_registry(root: Path, **scopes: dict) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for scope, tree in scopes.items():
        (root / f"{scope.replace('_', '-')}.json").write_text(
            json.dumps(tree, ensure_ascii=False), encoding="utf-8"
        )


def git_repo(root: Path, files: tuple[str, ...], branch: str = "sy-main") -> Path:
    root.mkdir(parents=True)
    run = lambda *args: subprocess.run(("git", *args), cwd=root, check=True, capture_output=True)
    run("init", "-q", "-b", branch)
    run("config", "user.email", "test@example.invalid")
    run("config", "user.name", "test")
    for name in files:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("x\n", encoding="utf-8")
    run("add", ".")
    run("commit", "-q", "-m", "init")
    return root


class PathReferenceTests(unittest.TestCase):
    registry = {
        "common": {"shared": {"ui": {"dir": "src/shared/ui/"}}},
        "admin-ui": {"pages": {"ec-inquiry": {"hook": {"controllers": "src/pages/ec-inquiry/hook/c.ts"}}}},
        "user-ui": {},
    }

    def flat(self) -> dict[str, dict[str, str]]:
        return {scope: path_registry.flatten(tree)[0] for scope, tree in self.registry.items()}

    def test_reference_renders_to_the_registered_path_and_unknown_stays(self) -> None:
        text = "`{{PATH:admin-ui:pages.ec-inquiry.hook.controllers}}` `{{PATH:common:shared.ui.dir}}` `{{PATH:user-ui:none}}`"
        self.assertEqual(
            path_registry.resolve(text, self.flat()),
            "`src/pages/ec-inquiry/hook/c.ts` `src/shared/ui/` `{{PATH:user-ui:none}}`",
        )

    def test_literal_consumer_paths_are_found_in_inline_code_only(self) -> None:
        text = "\n".join((
            "본문 src/plain.ts 는 백틱이 없다.",
            "`src/a.ts` `tests/b.test.mjs` `pages/ec-*` `src/c.ts:12`",
            "다시 셀 때: `git grep -n \"x\" -- src/app/router`",
            "`{{PATH:common:shared.ui.dir}}` `src/features/<domain>/x.ts` `@heroui/react` `~/shared/x`",
            "```ts",
            "const path = `src/in-fence.ts`;",
            "```",
        ))
        self.assertEqual(
            path_registry.literal_paths(text),
            ["src/a.ts", "tests/b.test.mjs", "pages/ec-*", "src/c.ts:12", "src/app/router"],
        )

    def test_registry_rejects_unstable_or_ambiguous_entries(self) -> None:
        _, issues = path_registry.flatten({
            "a": {
                "up": "../x.ts",
                "abs": "/src/x.ts",
                "line": "src/x.ts:12",
                "brace": "src/{a,b}.ts",
                "dir": "src/a.ts",
                "folder": "src/a/",
                "outside": "node_modules/x.js",
                "Bad Key": "src/b.ts",
                "number": 3,
            }
        })
        joined = "\n".join(issues)
        for key in ("a.up", "a.abs", "a.line", "a.brace", "a.dir", "a.folder", "a.outside", "a.Bad Key", "a.number"):
            self.assertIn(key, joined)

    def test_existence_uses_the_base_branch_commit_not_the_worktree(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = git_repo(Path(directory) / "repo", ("src/pages/ec-a/x.ts", "src/shared/ui/b.tsx"))
            (repo / "src/untracked.ts").write_text("x\n", encoding="utf-8")
            files, dirs = path_registry.git_tree(repo, "sy-main")
            exists = lambda value: path_registry.entry_exists(value, files, dirs)
            self.assertTrue(exists("src/pages/ec-a/x.ts"))
            self.assertTrue(exists("src/shared/ui/"))
            self.assertTrue(exists("src/pages/ec-*"))
            self.assertTrue(exists("src/shared/ui/**"))
            self.assertFalse(exists("src/untracked.ts"))
            self.assertFalse(exists("src/pages/ec-a/x.ts/"))
            self.assertFalse(exists("src/shared/ui"))
            self.assertFalse(exists("src/pages/hackathon-*"))
            self.assertIsNone(path_registry.git_tree(repo, "missing-branch"))


class PathRegistryAuditTests(unittest.TestCase):
    def audit(self, registry: dict, documents: dict[str, tuple[str | None, str]], trees=None) -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_registry(root / "paths", **registry)
            docs = {}
            for name, (owner, text) in documents.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
                docs[path] = owner
            if trees is None:
                trees = {
                    "admin-ui": ({"src/a.ts", "src/both.ts"}, {"src"}),
                    "user-ui": ({"src/u.ts", "src/both.ts"}, {"src"}),
                }
            return [issue.replace(str(root) + "/", "") for issue in
                    path_registry.audit(root / "paths", ("common", "admin-ui", "user-ui"), docs, trees)]

    def base_registry(self) -> dict:
        return {
            "common": {"both": "src/both.ts"},
            "admin_ui": {"a": "src/a.ts"},
            "user_ui": {"u": "src/u.ts"},
        }

    def test_clean_registry_and_documents_pass(self) -> None:
        issues = self.audit(self.base_registry(), {
            "common.md": (None, "`{{PATH:common:both}}` `{{PATH:user-ui:u}}`"),
            "overlay/admin.md": ("admin-ui", "`{{PATH:admin-ui:a}}` `{{PATH:common:both}}`"),
        })
        self.assertEqual(issues, [])

    def test_literal_path_in_any_policy_document_fails(self) -> None:
        issues = self.audit(self.base_registry(), {
            "common.md": (None, "`{{PATH:common:both}}` `{{PATH:user-ui:u}}` `{{PATH:admin-ui:a}}` `src/a.ts`"),
        })
        self.assertEqual(issues, ["literal consumer path (use {{PATH:...}}): common.md -> src/a.ts"])

    def test_unknown_key_other_project_scope_and_unused_entry_fail(self) -> None:
        issues = self.audit(self.base_registry(), {
            "common.md": (None, "`{{PATH:common:both}}` `{{PATH:common:nope}}`"),
            "overlay/admin.md": ("admin-ui", "`{{PATH:user-ui:u}}`"),
        })
        self.assertIn("unknown path reference: common.md -> {{PATH:common:nope}}", issues)
        self.assertIn("path reference outside its project: overlay/admin.md -> {{PATH:user-ui:u}}", issues)
        self.assertIn("unused path registry entry: admin-ui:a", issues)

    def test_registered_path_must_exist_in_each_owning_project(self) -> None:
        registry = self.base_registry()
        registry["common"]["only-admin"] = "src/a.ts"
        registry["user_ui"]["gone"] = "src/gone.ts"
        issues = self.audit(registry, {
            "common.md": (None, "`{{PATH:common:both}}` `{{PATH:common:only-admin}}` `{{PATH:admin-ui:a}}` "
                                "`{{PATH:user-ui:u}}` `{{PATH:user-ui:gone}}`"),
        })
        self.assertEqual(sorted(issues), [
            "registered path missing on user-ui base branch: common:only-admin -> src/a.ts",
            "registered path missing on user-ui base branch: user-ui:gone -> src/gone.ts",
        ])

    def test_unreadable_base_branch_is_reported(self) -> None:
        issues = self.audit(self.base_registry(), {
            "common.md": (None, "`{{PATH:common:both}}` `{{PATH:admin-ui:a}}` `{{PATH:user-ui:u}}`"),
        }, trees={"admin-ui": ({"src/a.ts", "src/both.ts"}, set()), "user-ui": None})
        self.assertEqual(issues, ["cannot read base branch tree: user-ui"])

    def test_registry_file_set_must_match_scopes(self) -> None:
        registry = self.base_registry()
        registry["extra"] = {}
        issues = self.audit(registry, {
            "common.md": (None, "`{{PATH:common:both}}` `{{PATH:admin-ui:a}}` `{{PATH:user-ui:u}}`"),
        })
        self.assertEqual(issues, ["unexpected path registry file: extra.json"])


class PathRegistryWiringTests(unittest.TestCase):
    def test_rendered_documents_resolve_references_and_digest_tracks_registry(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            projects = Path(directory) / "projects"
            write_registry(projects / "paths", common={"shared": {"ui": {"dir": "src/shared/ui/"}}},
                           admin_ui={}, user_ui={})
            project = core.load_project("admin-ui")
            with patch.object(core, "PROJECTS_ROOT", projects):
                rendered = core.render_content(b"`{{PATH:common:shared.ui.dir}}`", project)
                self.assertEqual(rendered, b"`src/shared/ui/`")
                self.assertIn(projects / "paths/common.json", core.source_files(project))

    def test_unresolved_reference_in_rendered_output_is_an_audit_issue(self) -> None:
        project = core.load_project("admin-ui")
        with patch.object(core, "render_project", lambda _: {"a.md": b"`{{PATH:common:missing.key}}`"}):
            self.assertEqual(core.audit_project(project), ("unresolved placeholder: a.md",))

    def test_pipeline_agent_bodies_resolve_references(self) -> None:
        # 하위 에이전트 본문은 render_content를 거치지 않고 agent_contracts로 들어간다.
        source = (core.CENTRAL_ROOT / "policy/common/agents/publisher.md").read_text(encoding="utf-8")
        self.assertIn("{{PATH:", source)
        for name, body in core.agent_contracts().items():
            self.assertIsNone(path_registry.REFERENCE.search(body), name)
        self.assertIn("`src/shared/ui/`", core.agent_contracts()["publisher"])

    def test_rule_text_placeholder_is_not_a_reference(self) -> None:
        self.assertEqual(path_registry.references("`{{PATH:<범위>:<키>}}`"), [])
        self.assertEqual(path_registry.malformed_references("`{{PATH:<범위>:<키>}}`"), [])
        self.assertEqual(path_registry.malformed_references("`{{PATH:admin-ui:a b}}`"), ["{{PATH:admin-ui:a b}}"])


if __name__ == "__main__":
    unittest.main()
