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
