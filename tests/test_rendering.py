from __future__ import annotations

import json
import re
import sys
import tomllib
import unittest
import tempfile
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))

from agent_policy.core import (
    CENTRAL_ROOT,
    EXPECTED_REQUIRED_ARTIFACTS,
    audit_source_contract,
    load_project,
    render_project,
    source_digest,
)


class RenderingTests(unittest.TestCase):
    def test_reference_overlay_changes_digest_but_logs_do_not(self) -> None:
        import agent_policy.core as core
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            projects = root / "projects"
            reference = projects / "overlay/admin-ui/skills/reference/catalog.md"
            reference.parent.mkdir(parents=True)
            reference.write_text("original catalog\n")
            (projects / "admin-ui.json").write_text("{}")
            project = load_project("admin-ui")
            with patch.object(core, "CENTRAL_ROOT", root), patch.object(core, "PROJECTS_ROOT", projects):
                original = source_digest(project)
                reference.write_text("updated catalog\n")
                changed = source_digest(project)
                self.assertNotEqual(original, changed)
                log = root / "logs/projects/admin-ui/codex/sessions/test/plan.md"
                log.parent.mkdir(parents=True)
                log.write_text("session log\n")
                self.assertEqual(changed, source_digest(project))

    def test_project_metadata_is_rendered_without_cross_project_name(self) -> None:
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        self.assertIn(b"asan-metaverse-user-ui", user["AGENTS.md"])
        self.assertNotIn(b"asan-metaverse-admin-ui", user["AGENTS.md"])
        self.assertIn(b"asan-metaverse-admin-ui", admin["AGENTS.md"])
        self.assertNotIn(b"asan-metaverse-user-ui", admin["AGENTS.md"])
        self.assertEqual(user["AGENTS.md"], user[".agent-policy/common/AGENT_POLICY.md"])

    def test_managed_outputs_have_no_legacy_central_reference_or_placeholder(self) -> None:
        for project_id in ("user-ui", "admin-ui"):
            with self.subTest(project=project_id):
                for path, content in render_project(load_project(project_id)).items():
                    self.assertNotIn(b"bin/sync.py deploy --target", content, path)
                    self.assertNotIn(
                        "이 프로젝트에서 직접 수정하지 마세요.\n     원본: source/hosts/".encode(),
                        content,
                        path,
                    )
                    self.assertNotIn(b"{{PROJECT_NAME}}", content, path)
                    self.assertNotIn(b"{{WORKTREE_ROOT}}", content, path)
                    self.assertNotIn(b"{{CENTRAL_ROOT}}", content, path)
                    self.assertNotIn(b"{{BASE_BRANCH}}", content, path)
                    self.assertNotIn(b"{{DEV_COMMAND}}", content, path)
                    self.assertNotIn(b"{{BUILD_COMMAND}}", content, path)
                    self.assertNotIn(b"{{PREVIEW_COMMAND}}", content, path)

    def test_runtime_cache_files_are_never_rendered_or_digested(self) -> None:
        rendered = render_project(load_project("user-ui"))
        self.assertFalse(any("__pycache__" in path for path in rendered))
        self.assertFalse(any(path.endswith((".pyc", ".pyo")) for path in rendered))

    def test_worktree_storage_uses_project_names_in_runtime_and_reference(self) -> None:
        for project_id in ("user-ui", "admin-ui"):
            project = load_project(project_id)
            self.assertEqual(project.worktree_root.name, f"{project.name}-worktree")
            rendered = render_project(project)
            for relative in (".agent-policy/runtime/runtime_config.py",
                             ".agent-policy/common/skills/policy/git-branch-strategy/references/worktree-storage.md"):
                self.assertIn(str(project.worktree_root).encode(), rendered[relative])

    def test_project_specific_reference_catalogs_are_conditional(self) -> None:
        rendered = render_project(load_project("user-ui"))
        self.assertNotIn(
            ".agents/skills/reference/components/COMMON_COMPONENTS.md",
            rendered,
        )
        hooks = rendered[".agent-policy/common/skills/reference/custom-hooks/SKILL.md"]
        self.assertIn(b"useApi", hooks)
        self.assertIn(b"meeting", hooks)
        self.assertIn("실제 경로와 사용처가 확인될 때만".encode(), hooks)
        self.assertIn("모든 소비자 프로젝트에 존재한다고 단정하지 않습니다".encode(), hooks)
        api_authoring = rendered[".agent-policy/common/skills/recipe/api-authoring/SKILL.md"]
        self.assertIn(b"useApi", api_authoring)
        self.assertIn("기존 범용 요청 hook".encode(), api_authoring)

    def test_claude_documentation_uses_claude_artifact_root(self) -> None:
        rendered = render_project(load_project("user-ui"))
        claude = rendered["CLAUDE.md"]
        documentation = rendered[
            ".agent-policy/common/skills/policy/documentation/SKILL.md"
        ]
        self.assertIn(b".claude/logs/sessions/", claude)
        self.assertIn(b".claude/logs/sessions/", documentation)
        for artifact in EXPECTED_REQUIRED_ARTIFACTS:
            self.assertIn(artifact.encode(), documentation)

    def test_entry_docs_do_not_identify_the_central_prompt_repository(self) -> None:
        central_root = str(CENTRAL_ROOT).encode()
        for project_id in ("user-ui", "admin-ui"):
            with self.subTest(project=project_id):
                rendered = render_project(load_project(project_id))
                agents = rendered["AGENTS.md"]
                claude = rendered["CLAUDE.md"]
                self.assertNotIn("중앙 시스템 프롬프트".encode(), agents)
                self.assertNotIn("중앙 시스템 프롬프트".encode(), claude)
                self.assertNotIn(central_root, agents)
                self.assertNotIn(central_root, claude)
                self.assertIn("## 4. 관리 정책 파일".encode(), claude)
                self.assertIn(b".agent-policy/common/AGENT_POLICY.md", claude)
                self.assertNotIn(b"AGENTS.md", claude)

    def test_codex_and_claude_hook_schemas_are_json_and_include_guard(self) -> None:
        rendered = render_project(load_project("user-ui"))
        codex = json.loads(rendered[".codex/hooks.json"])["hooks"]
        claude = json.loads(rendered[".claude/settings.json"])["hooks"]
        self.assertIn("SessionStart", codex)
        self.assertIn("UserPromptSubmit", codex)
        self.assertIn("PreToolUse", codex)
        self.assertIn("PostToolUse", codex)
        self.assertIn("Stop", codex)
        self.assertIn("SessionStart", claude)
        self.assertIn("UserPromptSubmit", claude)
        self.assertIn("PreToolUse", claude)
        self.assertIn("PostToolUse", claude)
        self.assertIn("Stop", claude)
        self.assertIn("managed_policy_guard.py", json.dumps(codex))
        self.assertIn("managed_policy_guard.py", json.dumps(claude))
        self.assertIn("collect-logs --project user-ui --channel codex", json.dumps(codex))
        self.assertIn("collect-logs --project user-ui --channel claude", json.dumps(claude))
        self.assertNotIn("documentation-stop", json.dumps(codex))
        self.assertNotIn("documentation-stop", json.dumps(claude))
        central_prompt_hook = next(
            item
            for item in codex["UserPromptSubmit"]
            if "user-prompt codex" in item["hooks"][0]["command"]
        )
        self.assertEqual(central_prompt_hook["hooks"][0]["timeout"], 10)

    def test_render_is_deterministic(self) -> None:
        project = load_project("user-ui")
        self.assertEqual(render_project(project), render_project(project))

    def test_codex_legacy_hooks_are_removed_in_favor_of_common_guard(self) -> None:
        rendered = render_project(load_project("user-ui"))
        hooks = json.loads(rendered[".codex/hooks.json"])["hooks"]
        post_commands = [
            hook["command"]
            for registration in hooks["PostToolUse"]
            for hook in registration["hooks"]
        ]
        self.assertTrue(all("managed_policy_guard.py" in command for command in post_commands))
        self.assertTrue(any("post-tool codex" in command for command in post_commands))
        self.assertFalse(any(path.startswith(".codex/hooks/") for path in rendered))
        self.assertNotIn(b"HOOK_SHA256", b"\n".join(rendered.values()))
        self.assertIn(b"hooks = true", rendered[".codex/config.toml"])
        self.assertNotIn(b"codex_hooks", rendered[".codex/config.toml"])

    def test_opencode_plugin_contract_is_rendered(self) -> None:
        rendered = render_project(load_project("user-ui"))
        plugin = rendered[".opencode/plugins/agent-policy.js"].decode()
        self.assertIn('"tool.execute.before"', plugin)
        self.assertIn('"tool.execute.after"', plugin)
        self.assertIn('"chat.message"', plugin)
        self.assertIn("output.args", plugin)
        self.assertIn("session_id: sessionId(input)", plugin)
        self.assertIn("session-start", plugin)
        self.assertIn('event.type !== "session.idle"', plugin)
        self.assertNotIn("documentation-stop", plugin)
        self.assertIn('"experimental.session.compacting"', plugin)
        self.assertIn('"branch-context"', plugin)
        self.assertIn('"collect-logs"', plugin)
        self.assertIn('"opencode"', plugin)
        self.assertIn('const PROJECT_ID = "user-ui"', plugin)
        self.assertIn("client.app", plugin)
        self.assertIn("client.tui.showToast", plugin)
        self.assertNotIn("process.stderr.write", plugin)

        config = json.loads(rendered["opencode.json"])
        bash = config["permission"]["bash"]
        self.assertEqual(bash["*"], "allow")
        for command in ("npm run dev", "vite *"):
            self.assertEqual(bash[command], "ask")
        # Git은 공통 guard의 실제 argv 분류/승인을 사용한다. build에는 중복 승인하지 않는다.
        for command in ("git", "git *", "npm run build"):
            self.assertNotIn(command, bash)
        self.assertEqual(bash["vite build"], "allow")

    def test_rendered_role_contract_is_host_neutral(self) -> None:
        rendered = render_project(load_project("user-ui"))
        managed_text = b"\n".join(rendered.values())
        self.assertNotIn(b"Hephaestus", managed_text)
        self.assertNotIn(b"hephasetus", managed_text.lower())
        self.assertNotIn("Logic Session".encode(), managed_text)
        self.assertNotIn("production UI 전담".encode(), managed_text)
        self.assertIn(
            ".agent-policy/common/skills/policy/task-role-routing/SKILL.md".encode(),
            rendered["AGENTS.md"],
        )
        self.assertIn(
            ".agent-policy/common/skills/policy/task-role-routing/references/ui.md".encode(),
            rendered[".claude/agents/publisher.md"],
        )
        planner = rendered[".claude/agents/planner.md"]
        evaluator = rendered[".claude/agents/evaluator.md"]
        self.assertIn("역할을 제안".encode(), planner)
        self.assertIn("모든 산출물은 한국어".encode(), rendered[".codex/agents/planner.toml"])
        self.assertIn("장기".encode(), evaluator)

    def test_codex_agent_toml_uses_supported_schema(self) -> None:
        rendered = render_project(load_project("user-ui"))
        agent_paths = sorted(
            path for path in rendered if path.startswith(".codex/agents/")
        )
        self.assertTrue(agent_paths)
        for path in agent_paths:
            with self.subTest(path=path):
                agent = tomllib.loads(rendered[path].decode("utf-8"))
                self.assertEqual(
                    set(agent),
                    {"name", "description", "developer_instructions"},
                )
                self.assertTrue(agent["developer_instructions"])

    def test_request_clarity_gate_is_rendered_for_every_project(self) -> None:
        for project_id in ("user-ui", "admin-ui"):
            with self.subTest(project=project_id):
                rendered = render_project(load_project(project_id))
                common = rendered[".agent-policy/common/AGENT_POLICY.md"]
                routing = rendered[
                    ".agent-policy/common/skills/policy/task-role-routing/SKILL.md"
                ]

                self.assertEqual(rendered["AGENTS.md"], common)
                self.assertIn("사용자 요청 명확성 게이트".encode(), common)
                self.assertIn("육하원칙".encode(), common)
                self.assertIn(b"can_proceed: false", common)
                self.assertIn("다음 파이프라인 호출은 시작하지 않는다".encode(), routing)
                self.assertIn(b"needs_clarification", routing)
                self.assertIn("사용자 답변이 올 때까지".encode(), routing)

    def test_policy_and_strategy_docs_have_no_fixed_host_role_assignment(self) -> None:
        forbidden = (
            "Logic Session",
            "production UI 전담",
            "Claude UI 구현",
            "UI_COMPLETE",
        )
        roots = (
            CENTRAL_ROOT / "AGENTS.md",
            CENTRAL_ROOT / "CLAUDE.md",
            CENTRAL_ROOT / "README.md",
            CENTRAL_ROOT / "policy/common",
            CENTRAL_ROOT / "adapters",
            CENTRAL_ROOT / "docs",
        )
        files = []
        for root in roots:
            files.extend((root,) if root.is_file() else root.rglob("*.md"))
        for path in files:
            text = path.read_text(encoding="utf-8")
            for phrase in forbidden:
                self.assertNotIn(phrase, text, str(path.relative_to(CENTRAL_ROOT)))

    def test_branch_contract_is_rendered_once_for_every_host(self) -> None:
        rendered = render_project(load_project("user-ui"))
        runtime = rendered[".agent-policy/runtime/branch_guard.py"]
        self.assertIn(b'BASE_BRANCH = "sy-main"', runtime)
        for path in (
            ".codex/hooks/branch_guard.py",
            ".claude/hooks/branch_guard.py",
            ".opencode/plugins/branch_guard.py",
        ):
            self.assertNotIn(path, rendered)
        self.assertIn(
            b"git-branch-strategy",
            rendered["AGENTS.md"],
        )
        self.assertIn(
            b"def proposal(",
            rendered[
                ".agent-policy/common/skills/policy/git-branch-strategy/scripts/branch_workflow.py"
            ],
        )
        self.assertIn(b"FULL_SHA_PATTERN", runtime)
        self.assertIn(b"ALLOWED_ROLES", runtime)
        self.assertIn(b"def assignment_includes_branch(", runtime)
        strategy = rendered[".agent-policy/common/skills/policy/git-branch-strategy/SKILL.md"]
        # 이전 실행/복구 구현은 보존하지만 새 주입 문서가 V3 권한을
        # 요구하면 안 된다. 실제 V4 허용/차단은 shared Git 통합 검사로 검증한다.
        self.assertIn("모든 host·role·session".encode(), strategy)
        self.assertNotIn(b"proposal-sha256", strategy)
        self.assertNotIn("assignment 권한 root".encode(), strategy)
        self.assertIn(".agent-policy/runtime/shared_git.py", rendered)
        self.assertEqual(json.loads(rendered[".agent-policy/common/contracts/runtime-policy.json"])["version"], 4)
        self.assertEqual(json.loads(rendered[".agent-policy/common/contracts/runtime-policy.json"])["execution"], {
            "boundary": "session-project", "linked_worktrees": "same-git-common-directory",
            "outside_project": "deny-before-approval",
        })
        self.assertIn(".agent-policy/runtime/project_boundary.py", rendered)
        self.assertIn(
            b'git(root, "worktree", "add"',
            rendered[
                ".agent-policy/common/skills/policy/git-branch-strategy/scripts/branch_workflow.py"
            ],
        )

    def test_common_templates_are_identical_for_all_hosts(self) -> None:
        rendered = render_project(load_project("user-ui"))
        expected = (*EXPECTED_REQUIRED_ARTIFACTS, "handoff.md")
        for artifact in expected:
            stem = artifact.removesuffix(".md")
            for name in (artifact, f"{stem}.template.md"):
                common = rendered[f".agent-policy/common/templates/{name}"]
                for host in ("codex", "claude", "opencode"):
                    self.assertEqual(rendered[f".{host}/templates/{name}"], common)
        portfolio = rendered[".agent-policy/common/templates/portfolio-log.template.md"]
        for heading in (
            "문제 상황",
            "고민과 선택",
            "적용",
            "사용 기술과 구체적 목적",
            "결과",
            "이력서·포트폴리오 문구",
        ):
            self.assertIn(heading.encode(), portfolio)

    def test_central_source_contract_audit_passes(self) -> None:
        self.assertEqual(audit_source_contract(), ())

    def test_host_adapters_reference_neutral_common_contract(self) -> None:
        rendered = render_project(load_project("user-ui"))
        for path, content in rendered.items():
            if not path.startswith((".claude/", ".codex/agents/", ".opencode/agent/")):
                continue
            self.assertNotIn(b".agents/skills/policy/task-role-routing", content, path)
        self.assertNotIn(b"AGENTS.md", rendered["CLAUDE.md"])
        self.assertIn(
            b".agent-policy/common/AGENT_POLICY.md",
            rendered["CLAUDE.md"],
        )

    def test_project_overlay_renders_only_for_its_own_project(self) -> None:
        admin = render_project(load_project("admin-ui"))
        user = render_project(load_project("user-ui"))
        entry = "skills/reference/components/button/SKILL.md"
        for root in (".agents/", ".agent-policy/common/"):
            self.assertIn(f"{root}{entry}", admin)
            self.assertNotIn(f"{root}{entry}", user)

    def test_user_ui_overlay_renders_only_for_user_ui(self) -> None:
        # 11-19: user-ui 공용 자산(acpRoutes 등)도 프로젝트 overlay에 등록한다.
        # 실제 문서는 소비자 병합 뒤 등록하므로 임시 overlay로 렌더 경로만 검증한다.
        import agent_policy.core as core
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "user-ui/skills/reference/utils/sample-routes/SKILL.md"
            fixture.parent.mkdir(parents=True)
            fixture.write_text("---\nname: sample\ndescription: {{PROJECT_NAME}}의 샘플.\n---\n", encoding="utf-8")
            original = core.project_overlay_root
            with patch.object(core, "project_overlay_root",
                              lambda project: Path(directory) / project.id if project.id == "user-ui" else original(project)):
                user = render_project(load_project("user-ui"))
                admin = render_project(load_project("admin-ui"))
            entry = "skills/reference/utils/sample-routes/SKILL.md"
            for root in (".agents/", ".agent-policy/common/"):
                self.assertIn(f"{root}{entry}", user)
                self.assertNotIn(f"{root}{entry}", admin)
            self.assertIn(b"asan-metaverse-user-ui", user[f".agents/{entry}"])
            # reference 카탈로그 밖의 overlay는 여전히 거부한다.
            outside = Path(directory) / "user-ui/skills/policy/x/SKILL.md"
            outside.parent.mkdir(parents=True)
            outside.write_text("x", encoding="utf-8")
            with patch.object(core, "project_overlay_root", lambda project: Path(directory) / project.id), \
                    self.assertRaisesRegex(core.PolicyError, "승인된 reference 카탈로그 밖"):
                render_project(load_project("user-ui"))

    def test_user_ui_acp_routes_overlay_is_listed_under_common_config_index(self) -> None:
        # 11-20: 병합된 acpRoutes 문서는 user-ui overlay에만 두고, config 인덱스는 두 프로젝트 공통이다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        index = "skills/reference/config/SKILL.md"
        for root in (".agents/", ".agent-policy/common/"):
            # 12-04: 회원 탈퇴 경로 상수 문서도 같은 자리에 user-ui 전용으로 둔다.
            for entry in ("skills/reference/config/acp-routes/SKILL.md", "skills/reference/config/withdraw-routes/SKILL.md"):
                self.assertIn(f"{root}{entry}", user)
                self.assertNotIn(f"{root}{entry}", admin)
            self.assertIn(f"{root}{index}", user)
            self.assertIn(f"{root}{index}", admin)
        self.assertIn(b"`config/SKILL.md`", user[".agents/skills/reference/SKILL.md"])

    def test_user_ui_chip_group_overlay_matches_common_heroui_summary(self) -> None:
        # 11-30: ChipGroup 상세 계약은 user-ui overlay에 두고, 공통 heroui 문서의 요약도 병합 구현과 맞춘다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        entry = "skills/reference/components/chip-group/SKILL.md"
        for root in (".agents/", ".agent-policy/common/"):
            self.assertIn(f"{root}{entry}", user)
            self.assertNotIn(f"{root}{entry}", admin)
        heroui = user[".agents/skills/reference/libraries/heroui/SKILL.md"].decode()
        self.assertNotIn("Accordion·QuantityStepper·ChipGroup에는 전용 jsdom 테스트가 없다", heroui)
        self.assertNotIn("`overflow-x: auto`·스크롤바 숨김", heroui)
        # heroui 문서는 admin-ui에도 렌더되므로 user-ui 전용 문서로 링크하지 않는다.
        self.assertNotIn("](../../components/chip-group", heroui)

    def test_user_ui_loading_overlay_keeps_admin_ui_loading_contract_separate(self) -> None:
        # 12-08: user-ui Loading의 label 계약은 user-ui overlay에 두고, 같은 이름의 admin-ui 문서(isOverlay)와 섞지 않는다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        entry = ".agents/skills/reference/components/loading/SKILL.md"
        user_loading = user[entry].decode()
        admin_loading = admin[entry].decode()
        self.assertIn("loading-component--labeled", user_loading)
        self.assertIn("src/shared/ui/loading/loading.test.tsx", user_loading)
        self.assertNotIn("isOverlay`", user_loading.split("## 대상")[1])
        self.assertIn("isOverlay", admin_loading)
        self.assertNotIn("loading-component--labeled", admin_loading)
        for rendered in (user, admin):
            heroui = rendered[".agents/skills/reference/libraries/heroui/SKILL.md"].decode()
            self.assertIn("### Spinner(Loading)", heroui)
            self.assertIn("| `loading/loading.tsx` |", heroui)
            self.assertNotIn("](../../components/loading", heroui)

    def test_user_ui_address_search_overlay_and_common_postcode_library_are_registered(self) -> None:
        # 12-10: 주소 검색 팝업은 user-ui overlay, react-daum-postcode는 embla처럼 공통 libraries의 user-ui 절에 둔다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        component = ".agents/skills/reference/components/address-search/SKILL.md"
        self.assertIn(component, user)
        self.assertNotIn(component, admin)
        self.assertIn("src/shared/ui/address-search/address-search-popup.tsx", user[component].decode())
        library = ".agents/skills/reference/libraries/react-daum-postcode/SKILL.md"
        for rendered in (user, admin):
            self.assertIn(library, rendered)
            index = rendered[".agents/skills/reference/libraries/SKILL.md"].decode()
            self.assertIn("](react-daum-postcode/SKILL.md)", index)
            # 공통 문서는 admin-ui에도 렌더되므로 user-ui 전용 overlay 문서로 링크하지 않는다.
            self.assertNotIn("](../../components/address-search", rendered[library].decode())
        # sy-main에 병합되지 않은 새 창 hook 파일을 경로로 등록하지 않는다.
        self.assertNotIn("use-address-search.ts", user[component].decode())

    def test_admin_ui_response_validation_exception_is_documented_with_its_helper(self) -> None:
        # 12-10: admin-ui 운영 빌드의 응답 검증 완화는 공통 전송 계약의 admin-ui 예외 절과 utils helper 문서로 남긴다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        helper = ".agents/skills/reference/utils/response-schema-parse/SKILL.md"
        transport = ".agents/skills/recipe/api-authoring/references/transport-contracts.md"
        for rendered in (user, admin):
            self.assertIn(helper, rendered)
            self.assertIn("](response-schema-parse/SKILL.md)", rendered[".agents/skills/reference/utils/SKILL.md"].decode())
            contract = rendered[transport].decode()
            self.assertIn("### 응답 검증의 환경 예외(admin-ui)", contract)
            self.assertIn("user-ui에는 이 예외와 helper가 없다", contract)
            self.assertIn("](../../../reference/utils/response-schema-parse/SKILL.md)", contract)
            for entry in (".agents/skills/recipe/api-authoring/SKILL.md", ".agents/skills/recipe/data-dto/SKILL.md"):
                self.assertIn("응답 검증의 환경 예외(admin-ui)", rendered[entry].decode())
            self.assertIn("parseResponseSchema", rendered[".agents/skills/policy/review-checklist/SKILL.md"].decode())
        self.assertIn("src/shared/api/common/api-result/response-schema.parse.ts", admin[helper].decode())
        self.assertIn("src/entities/auth/api/auth.dto.ts", admin[helper].decode())

    def test_admin_ui_ec_inline_tag_overlay_and_image_file_input_category_row_are_current(self) -> None:
        # 12-14: 관리자-개선-9건 인계. EC 인라인 태그는 admin-ui overlay에 새로 두고,
        # EC 카테고리 폼이 안내 목록과 SVG 예외를 지운 것을 image-file-input 문서에 반영한다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        tag = ".agents/skills/reference/components/ec-inline-tag/SKILL.md"
        self.assertIn(tag, admin)
        self.assertNotIn(tag, user)
        text = admin[tag].decode()
        self.assertIn("name: component-ec-inline-tag", text)
        self.assertIn("asan-metaverse-admin-ui", text)
        self.assertIn("`src/widgets/ec/ui/ec.css`", text)
        self.assertIn("`flex-shrink: 0`", text)
        self.assertIn("`white-space: nowrap`", text)
        self.assertNotIn("세션 초안", text)
        image = admin[".agents/skills/reference/components/image-file-input/SKILL.md"].decode()
        self.assertIn("`ImageUploadGuide` 4개 파일", image)
        self.assertIn("accept 생략(공용 기본값 JPG·PNG)", image)
        self.assertNotIn("ICON_GUIDES", image)
        self.assertNotIn("카테고리의 SVG 허용", image)

    def test_user_ui_popup_dialog_overlays_and_address_search_width_follow_modal_shape(self) -> None:
        # 12-14: 공용-모달-모서리-폭 modal-shape 인계. user-ui Popup·Dialog는 user-ui overlay에 두고,
        # 주소 검색·우편번호 문서는 직접 입력 보조 버튼 제거(d9206b3)와 팝업 폭 327px(2ef9973)를 반영한다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        popup = ".agents/skills/reference/components/popup/SKILL.md"
        dialog = ".agents/skills/reference/components/dialog/SKILL.md"
        user_popup, user_dialog = user[popup].decode(), user[dialog].decode()
        self.assertIn("`src/shared/ui/popup/parts/popup-parts.tsx`", user_popup)
        self.assertIn("calc(min(var(--app-mobile-max), 100%) - 2 * var(--space-6))", user_popup)
        self.assertIn("calc(min(var(--app-mobile-max), 100%) - 2 * var(--space-6))", user_dialog)
        self.assertIn("`src/App.tsx`", user_dialog)
        for text in (user_popup, user_dialog):
            self.assertNotIn("세션 초안", text)
        # admin-ui는 자기 overlay의 Popup·Dialog 문서를 그대로 받는다.
        self.assertNotIn("popup-parts", admin[popup].decode())
        self.assertNotIn("--app-mobile-max", admin[dialog].decode())
        search = user[".agents/skills/reference/components/address-search/SKILL.md"].decode()
        self.assertIn("375px 화면에서 327px", search)
        for stale in ("343px", "setIsAddressSearchRequested", "setIsManualAddressInput"):
            self.assertNotIn(stale, search)
        for rendered in (user, admin):
            postcode = rendered[".agents/skills/reference/libraries/react-daum-postcode/SKILL.md"].decode()
            self.assertIn("embed 폭 327px(320px 화면 272px)", postcode)
            self.assertNotIn("343px", postcode)
            self.assertNotIn("(EC 결제는 \"직접 입력\" 보조 버튼)", postcode)
            hooks = rendered[".agents/skills/reference/custom-hooks/SKILL.md"].decode()
            self.assertIn("user-ui의 `useDialog` 계약", hooks)

    def test_user_ui_author_name_util_and_author_badge_overlay_are_registered(self) -> None:
        # 12-14: 공용-모달-모서리-폭 author-contract 인계. 공용 helper는 response-schema-parse처럼 공통 utils에
        # 적용 프로젝트를 밝혀 두고, user-ui AuthorBadge는 admin-ui overlay와 같은 author 폴더의 user-ui overlay에 둔다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        util = ".agents/skills/reference/utils/author-name/SKILL.md"
        for rendered in (user, admin):
            self.assertIn(util, rendered)
            self.assertIn("](author-name/SKILL.md)", rendered[".agents/skills/reference/utils/SKILL.md"].decode())
            text = rendered[util].decode()
            self.assertIn("`src/shared/lib/utils/author-name.util.ts`", text)
            self.assertIn("admin-ui에는 이 파일이 없으므로", text)
            # 공통 문서는 admin-ui에도 렌더되므로 user-ui 전용 overlay 문서로 링크하지 않는다.
            self.assertNotIn("](../../components/author", text)
        badge = ".agents/skills/reference/components/author/SKILL.md"
        user_badge = user[badge].decode()
        self.assertIn("UNIDENTIFIED_AUTHOR_NAME", user_badge)
        self.assertIn("미존재 계정", user_badge)
        self.assertNotIn("세션 초안", user_badge)
        # admin-ui는 자기 overlay의 AuthorBadge 문서를 그대로 받는다.
        self.assertNotIn("UNIDENTIFIED_AUTHOR_NAME", admin[badge].decode())

    def test_user_ui_acp_routes_document_separates_screen_paths_from_api_paths(self) -> None:
        # 12-14: ACP-스마트폴-이노베이션-API-연결 인계. 실제 API 연결(20b9c97)로 조회 경로가 화면 주소와 달라졌다.
        user = render_project(load_project("user-ui"))
        text = user[".agents/skills/reference/config/acp-routes/SKILL.md"].decode()
        self.assertIn("조회 API(`GET /smart-pole`, `GET /innovation`)", text)
        self.assertIn("`/acp/smart-pole` 화면은 `GET /smart-pole`을", text)
        self.assertIn("`bedf450`", text)
        for stale in ("`GET /acp/smart-pole`", "문자열이 같지만 별개다"):
            self.assertNotIn(stale, text)

    def test_user_ui_ec_routes_overlay_documents_inquiry_query_contract(self) -> None:
        # 12-14: API-계약-불일치-수정 ec-inquiry-product 인계. EC 구매자 경로 상수는 acp-routes처럼 user-ui config overlay에 둔다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        entry = ".agents/skills/reference/config/ec-routes/SKILL.md"
        self.assertNotIn(entry, admin)
        text = user[entry].decode()
        self.assertIn("name: config-ec-routes", text)
        self.assertIn("asan-metaverse-user-ui", text)
        self.assertIn("`src/shared/config/ecRoutes.ts`", text)
        self.assertIn("`inquiryCreateFor({ productId, orderId? })`", text)
        self.assertIn("`src/features/auth/model/authReturnLocation.ts`", text)
        self.assertNotIn("세션 초안", text)

    def test_user_ui_empty_text_util_is_registered_and_author_name_usage_is_current(self) -> None:
        # 12-14: API-계약-불일치-수정 api-null-safety 인계. 빈 제목·본문 helper는 author-name처럼 공통 utils에
        # 적용 프로젝트를 밝혀 두고, 같은 작업에서 늘어난 toAuthorDisplayName 사용처 3곳을 author-name 문서에 더한다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        util = ".agents/skills/reference/utils/empty-text/SKILL.md"
        for rendered in (user, admin):
            self.assertIn("](empty-text/SKILL.md)", rendered[".agents/skills/reference/utils/SKILL.md"].decode())
            text = rendered[util].decode()
            self.assertIn("`src/shared/lib/utils/empty-text.util.ts`", text)
            self.assertIn("admin-ui에는 이 파일이 없으므로", text)
            self.assertIn("12개 파일(사용처 9, 테스트 3)", text)
            self.assertNotIn("세션 초안", text)
            author = rendered[".agents/skills/reference/utils/author-name/SKILL.md"].decode()
            self.assertIn("20개 파일(사용처 9, 테스트 11)", author)
            self.assertIn("`src/features/meeting/hook/useMeetingEntry.ts`(`viewerName`)", author)
            self.assertNotIn("19개 파일(사용처 8", author)

    def test_admin_ui_api_page_response_util_documents_unpaged_list_factory(self) -> None:
        # 12-14: 관리자-개선-9건 list-api-count-audit 인계. 목록 envelope factory는 response-schema-parse처럼 공통 utils에
        # 적용 프로젝트를 밝혀 두고, 전송 계약의 admin-ui 목록 행이 새 factory와 이 문서를 가리킨다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        util = ".agents/skills/reference/utils/api-page-response/SKILL.md"
        for rendered in (user, admin):
            self.assertIn("](api-page-response/SKILL.md)", rendered[".agents/skills/reference/utils/SKILL.md"].decode())
            text = rendered[util].decode()
            self.assertIn("`src/shared/api/common/response.dto.ts`", text)
            self.assertIn("`createUnpagedListResponseSchema(itemSchema)`", text)
            self.assertIn("정수 **0 이상**(빈 목록 `size: 0`)", text)
            self.assertNotIn("세션 초안", text)
            # 공통 문서는 user-ui에도 렌더되므로 admin-ui 전용 overlay 문서로 링크하지 않는다.
            self.assertNotIn("](../../components/table", text)
            contracts = rendered[".agents/skills/recipe/api-authoring/references/transport-contracts.md"].decode()
            self.assertIn("`createUnpagedListResponseSchema(itemSchema)`(페이지 없는 전체 목록, 빈 결과 `size: 0`)", contracts)

    def test_admin_ui_table_row_number_and_list_query_follow_sort_direction(self) -> None:
        # 12-14: 관리자-개선-9건 list-index-desc 인계. 순번은 전체 개수부터 정렬 방향을 따르고(rowNumberOrder),
        # 방향은 list-query 계약의 direction에서 온다. list-query는 관리자-보강-15건의 정렬·크기·툴바 초안과 한 문서로 합친다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        table = admin[".agents/skills/reference/components/table/SKILL.md"].decode()
        for expected in ("| `rowNumberOrder` |", "| `getRowNumber` |", "`itemCount − 쪽 시작 위치 − rowIndex`",
                         "`rowNumberOrder={toolbar.sort?.direction}`", "`tests/table-row-number.test.mjs`"):
            self.assertIn(expected, table)
        self.assertNotIn("`resolveRowNumber`가 `page`, `pageSize`, `itemCount`, `rowsLength`로 계산한다", table)
        util = ".agents/skills/reference/utils/list-query/SKILL.md"
        for rendered in (user, admin):
            self.assertIn("](list-query/SKILL.md)", rendered[".agents/skills/reference/utils/SKILL.md"].decode())
            text = rendered[util].decode()
            for expected in ("`src/shared/lib/list-query/sort.ts`", "`src/widgets/admin-page-layout/ui/list-toolbar.tsx`",
                             "readonly direction: ListSortDirection;", "`toListPageSize`", "| `onBeforeChange` |"):
                self.assertIn(expected, text)
            self.assertNotIn("세션 초안", text)
            self.assertNotIn("](../../components/table", text)

    def test_user_ui_backlog_drafts_are_registered_against_current_sy_main(self) -> None:
        # 12-15: 미등록 초안 일괄 등록(user-ui). 시민증 경로 상수와 user-ui Thumbnail·ImageModal을 user-ui overlay에 두고,
        # 이미지 출처 허용 util 삭제(a3fdae2)와 탈퇴 성공 딥링크(df13b70)를 기존 문서에 반영한다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        routes = ".agents/skills/reference/config/citizen-card-routes/SKILL.md"
        self.assertNotIn(routes, admin)
        text = user[routes].decode()
        for expected in ("name: config-citizen-card-routes", "`src/shared/config/citizenCardRoutes.ts`", "`citizenCardScreenRoutes`"):
            self.assertIn(expected, text)
        thumbnail = ".agents/skills/reference/components/thumbnail/SKILL.md"
        self.assertIn("`src && src.trim() ? src : null`", user[thumbnail].decode())
        self.assertIn("`src/shared/ui/thumbnail/thumbnail.test.tsx`", user[thumbnail].decode())
        self.assertIn("`emptyLabel`", admin[thumbnail].decode())
        self.assertNotIn("cp-thumbnail", admin[thumbnail].decode())
        modal = ".agents/skills/reference/components/image-modal/SKILL.md"
        self.assertIn("`url.trim() ? url : null`", user[modal].decode())
        self.assertIn("셸 마운트", admin[modal].decode())
        self.assertNotIn("셸 마운트", user[modal].decode())
        withdraw = user[".agents/skills/reference/config/withdraw-routes/SKILL.md"].decode()
        self.assertIn("`oasisapp://login?withdraw=true`", withdraw)
        self.assertNotIn("(성공·실패)을 확인하면 `oasisapp://login`(쿼리 없음)", withdraw)
        for rendered in (user, admin):
            embla = rendered[".agents/skills/reference/libraries/embla-carousel/SKILL.md"].decode()
            self.assertIn("`image && image.src.trim() ? image.src : null`", embla)
            self.assertNotIn("이 폴더는 `b52a5bc` 이후 바뀌지 않았다", embla)
            for path, content in rendered.items():
                if path.endswith(".md"):
                    self.assertNotIn("세션 초안", content.decode(errors="ignore"), path) if "citizen-card-routes" in path or path in (thumbnail, modal) else None
                    for gone in ("resolveAllowedImageUrl", "VITE_PUBLIC_IMAGE_ORIGINS"):
                        self.assertNotIn(gone, content.decode(errors="ignore"), path)

    def test_admin_ui_backlog_date_event_and_heroui_drafts_are_registered(self) -> None:
        # 12-15: 미등록 초안 일괄 등록(admin-ui 관리자-보강-15건). 날짜·시각 2줄 표시와 이벤트 상세 탭·기본 정보 훅을
        # admin-ui overlay에 두고, 공통 date-format·heroui 문서의 admin-ui 절에 조각 분리와 Select 내용 폭을 더한다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        expected = {
            "components/date-time-text/SKILL.md": ("name: component-date-time-text", "`src/shared/ui/date-time-text/date-time-text.css`"),
            "components/event-detail-tab/SKILL.md": ("name: component-event-detail-tab", "`src/widgets/event-admin/ui/event-claim-log-tab.tsx`"),
            "custom-hooks/event-basic-fields/SKILL.md": ("name: hook-event-basic-fields", "`src/widgets/event-admin/hook/use-event-basic-fields.ts`"),
        }
        for entry, phrases in expected.items():
            path = f".agents/skills/reference/{entry}"
            self.assertNotIn(path, user)
            text = admin[path].decode()
            for phrase in phrases:
                self.assertIn(phrase, text)
            self.assertNotIn("세션 초안", text)
        self.assertIn("`useEventBasicFields`·`useEventInfo`(admin-ui)", admin[".agents/skills/reference/custom-hooks/SKILL.md"].decode())
        for rendered in (user, admin):
            date = rendered[".agents/skills/reference/utils/date-format/SKILL.md"].decode()
            self.assertIn("splitKstDateTimeDisplay(value)", date)
            self.assertIn("formatDateToLocalTimezone(value, format, timeZone?)", date)
            heroui = rendered[".agents/skills/reference/libraries/heroui/SKILL.md"].decode()
            self.assertIn("### Select 내용 폭(fitContent)", heroui)
            self.assertIn("`src/shared/ui/dropdown/dropdown.css`", heroui)
            for text in (date, heroui):
                self.assertNotIn("feature/table-shared-ui", text)

    def test_admin_ui_backlog_ec_admin_event_and_menu_route_drafts_are_registered(self) -> None:
        # 12-15: 미등록 초안 일괄 등록(admin-ui 12월 세션). 관리자 EC widget·이벤트 관리 hook·메뉴 경로 접근을 admin-ui overlay에,
        # 관리자 EC 표시 매핑을 공통 utils에 둔다. image-manager 사용처 확인 명령은 경로 키 변환 뒤 import 문자열로 고친다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        expected = {
            "components/widgets-ec-admin/SKILL.md": ("name: component-widgets-ec-admin", "`src/widgets/ec-admin/ui/ec-admin.css`"),
            "custom-hooks/event-admin-hooks/SKILL.md": ("EVENT_ADMIN_RESULT_MESSAGES", "hook-event-basic-fields"),
            # 메뉴 key → 경로 표는 설정이라 user-ui의 경로 상수 문서처럼 admin-ui overlay config에 둔다(12-15 사용자 선택).
            "config/side-navigation-menu-route/SKILL.md": ("name: config-side-navigation-menu-route", "resolveMenuRouteAccess(source, pathname, options?)", "`src/widgets/side-navigation/model/menu-route-map.ts`"),
        }
        for entry, phrases in expected.items():
            path = f".agents/skills/reference/{entry}"
            self.assertNotIn(path, user)
            text = admin[path].decode()
            for phrase in phrases:
                self.assertIn(phrase, text)
            self.assertNotIn("세션 초안", text)
        self.assertNotIn("onOrderOpen={null}", admin[".agents/skills/reference/components/widgets-ec-admin/SKILL.md"].decode())
        for rendered in (user, admin):
            self.assertIn("](ec-admin-display/SKILL.md)", rendered[".agents/skills/reference/utils/SKILL.md"].decode())
            display = rendered[".agents/skills/reference/utils/ec-admin-display/SKILL.md"].decode()
            self.assertIn("`src/features/ec-admin/model/ec-admin-display.ts`", display)
            self.assertIn("user-ui에는 없다", display)
            self.assertNotIn("](../../components/", display)
        manager = admin[".agents/skills/reference/components/image-manager/SKILL.md"].decode()
        self.assertIn("git grep -n \"~/features/image-manager\" -- src tests", manager)

    def test_admin_ui_backlog_list_screen_component_drafts_are_registered(self) -> None:
        # 12-15: 미등록 초안 일괄 등록(admin-ui 관리자-보강-15건 컴포넌트). 섹션 제목·표 카드·FilterBar를 admin-ui overlay에
        # 새로 두고, dropdown·pagination·timeline-list·definition-list·table 문서를 30bb23a 코드에 맞춘다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        expected = {
            "cp-section-heading": ("name: component-cp-section-heading", ".cp-section-heading--split h2"),
            "table-card": ("name: component-table-card", "`src/shared/ui/table-card/table-card.tsx`"),
            "filter-bar": ("name: component-filter-bar", "`src/widgets/admin-page-layout/ui/filter-bar.tsx`"),
            "dropdown": ("dropdown__measure", "`src/widgets/ec/ui/ec-select.tsx`"),
            "pagination": (".pagination__content", "`tests/table-pagination.test.mjs`"),
            "timeline-list": ("renderWholeDateTimeText(entry.at)",),
            "definition-list": ("renderWholeDateTimeText(item.value)",),
            "table": ("`showPagination`", "is-empty-value", "`src/shared/ui/table/utils/isEmptyTableCell.ts`", "| `rowNumberOrder` |"),
        }
        for asset, phrases in expected.items():
            path = f".agents/skills/reference/components/{asset}/SKILL.md"
            text = admin[path].decode()
            for phrase in phrases:
                self.assertIn(phrase, text, asset)
            self.assertNotIn("세션 초안", text, asset)
            if asset in ("cp-section-heading", "table-card", "filter-bar"):
                self.assertNotIn(path, user)
        self.assertNotIn("style-cp-section-heading", admin[".agents/skills/reference/components/cp-section-heading/SKILL.md"].decode())

    def test_held_entity_drafts_go_to_existing_categories(self) -> None:
        # 12-15 사용자 선택(기존 카테고리에 나눠 넣기): user-ui 내 정보 조회와 인증 세션은 user-ui overlay custom-hooks,
        # 회의 참여 상태는 공통 utils(user-ui 전용)에 두고, admin-ui 아이템 entity 초안은 data-dto 규칙 한 문장으로 대신한다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        me = ".agents/skills/reference/custom-hooks/use-me-query/SKILL.md"
        self.assertNotIn(me, admin)
        me_text = user[me].decode()
        for expected in ("name: hook-use-me-query", "nickname: z.string().nullable()", "`src/features/citizen-participation/api/me/me.dto.ts`"):
            self.assertIn(expected, me_text)
        self.assertNotIn("nickname: z.string(),", me_text)
        auth = ".agents/skills/reference/custom-hooks/use-auth/SKILL.md"
        user_auth = user[auth].decode()
        for expected in ("name: hook-use-auth", "`src/features/auth/model/authSession.ts`", "`src/features/withdraw/hook/useWithdrawController.ts`"):
            self.assertIn(expected, user_auth)
        self.assertNotIn("`commitSignInSession`", user_auth)
        # admin-ui는 자기 overlay의 use-auth 문서를 그대로 받는다.
        self.assertIn("`commitSignInSession`", admin[auth].decode())
        self.assertNotIn("`src/features/auth/model/authSession.ts`", admin[auth].decode())
        for rendered in (user, admin):
            status = rendered[".agents/skills/reference/utils/meeting-participant-status/SKILL.md"].decode()
            self.assertIn("name: util-meeting-participant-status", status)
            self.assertIn("**user-ui 전용**", status)
            self.assertIn("](meeting-participant-status/SKILL.md)", rendered[".agents/skills/reference/utils/SKILL.md"].decode())
            hooks = rendered[".agents/skills/reference/custom-hooks/SKILL.md"].decode()
            self.assertIn("`use-me-query`", hooks)
            self.assertIn("admin-ui의 `use-auth`는 이름만 같고", hooks)
            self.assertIn("화면 선택지 제한은 page의 config·controller가 맡고, entity의 enum·schema는 서버 계약대로 둡니다.",
                          rendered[".agents/skills/recipe/data-dto/SKILL.md"].decode())
            for text in (status, me_text, user_auth):
                self.assertNotIn("세션 초안", text)

    def test_user_ui_required_field_drafts_are_registered_against_merge_commit(self) -> None:
        # 12-17: user-ui dto-required-fields(sy-main 7c29ee6) 초안 등록. 필수 맵 util은 공통 utils에 user-ui 전용으로,
        # RequiredMark·SectionBlock은 user-ui overlay에 둔다. 작업 중 branch·묶음 번호·줄 번호는 문서에 남기지 않는다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        util = ".agents/skills/reference/utils/required-fields/SKILL.md"
        mark = ".agents/skills/reference/components/required-mark/SKILL.md"
        block = ".agents/skills/reference/components/section-block/SKILL.md"
        expected = {
            util: (
                "name: util-required-fields",
                "**user-ui 전용**",
                "`src/shared/lib/validation/required-fields.ts`",
                "`EMPTY_VALUE_CANDIDATES`",
                "`git grep -l \"~/shared/lib/validation\" -- src`",
                "`sy-main` `7c29ee6`",
            ),
            mark: (
                "name: component-required-mark",
                "`<span class=\"cp-field__required\" aria-hidden=\"true\"> *</span>`",
                "`src/shared/ui/required-mark/required-mark.css`",
                "`vo-field__required`",
            ),
            block: (
                "name: component-section-block",
                "`src/shared/ui/content/section-block.tsx`",
                "`HackathonFormSection`",
                "29개 파일",
            ),
        }
        for path, phrases in expected.items():
            text = user[path].decode()
            for phrase in phrases:
                self.assertIn(phrase, text, path)
            for stale in ("세션 초안", "중앙 등록 전", "task/dto-required-fields", "미커밋", "419행", "Watcher", "Q15", "Q14"):
                self.assertNotIn(stale, text, path)
            self.assertNotRegex(text, r"묶음 ?\d", path)
        self.assertNotIn(mark, admin)
        self.assertNotIn(block, admin)
        index = user[".agents/skills/reference/utils/SKILL.md"].decode()
        self.assertIn("[필수 필드 파생](required-fields/SKILL.md)", index)

    def test_admin_ui_multi_range_calendar_drafts_are_registered_against_merge_commit(self) -> None:
        # 12-18: admin-ui hackathon-period-calendar(sy-main 8e53ca6) 초안 등록. 표시 전용 MultiRangeCalendar를
        # admin-ui date-picker 문서와 공통 HeroUI 문서 admin-ui 절에 더하고, 작업 중 계획 번호·줄 번호는 남기지 않는다.
        user = render_project(load_project("user-ui"))
        admin = render_project(load_project("admin-ui"))
        picker = ".agents/skills/reference/components/date-picker/SKILL.md"
        heroui = ".agents/skills/reference/libraries/heroui/SKILL.md"
        picker_text = admin[picker].decode()
        for phrase in (
            "## MultiRangeCalendar",
            "`src/shared/ui/date-picker/multi-range-calendar.tsx`",
            "`src/shared/ui/date-picker/multi-range-calendar.value.ts`",
            "`--multi-range-fill-secondary`",
            "`tests/multi-range-calendar.test.mjs`",
            "`sy-main` `8e53ca6`",
            "화면은 공개 컴포넌트 네 개만 import한다.",
            "\"행사 운영 기간 단계별 설정\" 카드의 단계 7행",
        ):
            self.assertIn(phrase, picker_text)
        self.assertNotIn("행사 운영 7개 기간", picker_text)
        self.assertNotIn(picker, user)
        for rendered in (user, admin):
            text = rendered[heroui].decode()
            self.assertIn("인라인 `RangeCalendar`, 읽기 전용(`MultiRangeCalendar`)", text)
            self.assertIn("| `date-picker/multi-range-calendar.tsx` |", text)
        for text in (picker_text, admin[heroui].decode()):
            for stale in ("세션 초안", "중앙 미등록", "미커밋", "Watcher", "plan D", "plan.md", ".mjs:", "hackathon-period-calendar`, branch"):
                self.assertNotIn(stale, text)
            self.assertNotRegex(text, r"\b(?:C[13]|D(?:2[2-9]|3\d))\b")

    def test_project_overlay_is_rendered_with_project_metadata(self) -> None:
        # 공통 reference의 라이브러리·컴포넌트도 하위 폴더를 사용한다.
        # 디렉터리 깊이가 아닌 실제 프로젝트 overlay 원본을 검증한다.
        for project_id in ("admin-ui", "user-ui"):
            project = load_project(project_id)
            overlay_root = CENTRAL_ROOT / "projects/overlay" / project_id / "skills"
            if not overlay_root.is_dir():
                continue
            rendered = render_project(project)
            overlay_paths = tuple(".agents/skills/" + path.relative_to(overlay_root).as_posix()
                                  for path in overlay_root.rglob("SKILL.md"))
            self.assertTrue(overlay_paths, project_id)
            for path in overlay_paths:
                content = rendered[path]
                # JSX 예시의 `={{ ... }}`는 자리표시자가 아니다. 렌더 audit와 같은 이름 패턴으로 본다.
                self.assertIsNone(re.search(rb"\{\{[A-Z_]+\}\}", content), path)
                self.assertNotIn(b"synthoria", content.lower(), path)
                self.assertIn(project.name.encode(), content, path)

    def test_project_overlay_never_shadows_the_common_catalog_index(self) -> None:
        common_root = CENTRAL_ROOT / "policy/common/skills"
        common = {path.relative_to(common_root) for path in common_root.rglob("*.md")}
        for project_id in ("admin-ui", "user-ui"):
            overlay_root = CENTRAL_ROOT / "projects/overlay" / project_id / "skills"
            overlay = {path.relative_to(overlay_root) for path in overlay_root.rglob("*.md")}
            self.assertEqual(common & overlay, set(), project_id)

    def test_source_digest_includes_project_metadata(self) -> None:
        self.assertNotEqual(
            source_digest(load_project("user-ui")),
            source_digest(load_project("admin-ui")),
        )
