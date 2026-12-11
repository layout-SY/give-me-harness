# 멀티 호스트 보호 명령 승인 게이트와 역할 계약 확장 (2026-08-27)

## 0. 요약

- 커밋: `3a291fc feat: 멀티 호스트 승인 게이트와 역할 계약 확장` (29개 파일, +556/-93). 커밋 본문은 없다.
- 계기: 사용자가 user-ui·admin-ui에서 호스트가 다른 세션 4개를 동시에 열어 작업하는 구조가 가능한지 물었다. 에이전트가 가능하다고 답하면서 보완할 점 4가지를 제시했고, 사용자가 항목별로 결정했다.
- 사용자 결정(아래 rollout, 2026-08-26T14:37:05Z):
  > "1번 내용 타당하니 수정해, 2번 내용은 어차피 시스템 프롬프트 내용에 포함되어 있는 내용이니 건너뛸게. 근데 2번 내용 연장선으로 시스템에 지금은 클로드가 UI만 구현하고 있지만, 나중엔 UI 뿐 아니라 지금 codex가 하는 구현에 대한 기획/계획까지 도맡아 하게 될꺼야. 즉, 서브 에이전트에서 planner/evaluator의 역할을 맡게 되는 거지. (…) 3번 내용은 2번 내용에 연장선이므로 보류해, 4번은 opencode를 이러한 중앙화 시스템에서도 원활하게 사용할 수 있는 방법 연구해봐, git관련이나 빌드/개발 서버 관련은 어차피 실행하거나 하려고 하면 먼저 나한테 물어보라는 지시문과 hook 생성하고 이는 codex/claude/opencode 모두 마찬가지로 반영하고 내가 판단해서 핸들링 하는 걸로 할게"
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성
- 출처 표기
  - "rollout": `~/.codex/sessions/2026/08/26/rollout-2026-08-26T19-08-24-01a03d8a-d744-75f2-9033-a8fe15717afa.jsonl`. 이 커밋을 만든 Codex 세션이다. 작업 위치는 user-ui였다. 시각은 기록 그대로 UTC(`Z`)로 적는다.
  - "세션 산출물": `logs/projects/user-ui/logic/sessions/2026-08-26-multi-host-operation-gates/`. 같은 세션이 남긴 8종 문서의 중앙 사본이다.
  - 사용자 발언은 `~/.codex/history.jsonl`(세션 `01a03d8a…`)에도 같은 내용과 시각으로 남아 있다.
  - 기록에서 근거를 찾지 못한 해석은 **[추측]** 으로 표시한다.
- 용어: 이 커밋은 `Hephaestus`를 "Codex 또는 OpenCode가 맡는 기능 로직 세션"이라는 영문 역할 이름으로 바꿨다. 이 영문 이름은 이후 `cf2c1c6`에서 고정 역할 표현으로 금지됐다. `tests/test_rendering.py`가 `docs/`까지 검사하므로 이 문서에서는 "기능 로직 세션"이라고 쓴다. 같은 이유로 UI 완료 인계 블록의 표식 이름도 적지 않는다.

## 1. 목적

세션 산출물 `plan.md`의 "목표"에 세 가지가 적혀 있다.

1. 중앙 정책에서 `Hephaestus`라는 고유 이름을 없앤다. Codex 또는 OpenCode가 맡는 기능 로직 세션으로 일반화한다.
2. Claude 기본 구현 세션의 UI 소유권은 유지한다. 대신 Planner·Evaluator 서브 에이전트가 코드베이스 전체를 읽고 구현 계획·장기 평가를 할 수 있게 한다.
3. Codex·Claude Code·OpenCode 모두에서 Git 명령과 빌드·개발 서버 명령은 실행 전에 사용자가 명령 단위로 판단하게 한다.

## 2. 이전 설계

`3a291fc^` 기준이다.

- 역할
  - `adapters/claude/CLAUDE.template.md`의 제목은 "Claude Code UI 작업 계약"이었다. Claude Code를 프로덕션 UI 작업자로 정하고, 기능 로직은 `Hephaestus`가 맡는다고 적었다.
  - `.claude/agents/planner.md`는 "Claude Code가 담당할 UI 범위의 오케스트레이터"였다. Explore 내장 에이전트를 2~3개 병렬로 실행하고, 파이프라인이 끝날 때까지 상주하도록 요구했다.
  - `.claude/agents/evaluator.md`는 사용자가 평가를 명시적으로 요청한 경우에만 실행됐다.
- guard: `policy/guards/managed_policy_guard.py`는 중앙 관리 파일 편집 차단과 drift 검사만 했다. Git·빌드·개발 서버 명령에는 승인 절차가 없었다.
- OpenCode: 소비자에 `opencode.json`을 렌더하지 않았다.
- 조사에서 확인한 모순(세션 산출물 `exploration.md`): 기존 Planner는 `Agent` 도구가 없는데도 Explore 서브 에이전트를 실행하고 파이프라인 끝까지 상주해야 했다. 호출 단위 서브 에이전트라는 실제 구조와 맞지 않았다. 에이전트는 이 모순을 구현 중에 발견해 함께 고쳤다(rollout 2026-08-26T14:57:31Z).

## 3. 검토한 방안과 선택

에이전트가 4세션 운영의 보완점으로 제시한 항목(rollout 2026-08-26T14:28:41Z)과 사용자 결정(14:37:05Z)이다.

| 항목 | 에이전트 제안 | 사용자 결정 |
|---|---|---|
| 1 | `Hephaestus`를 Codex/OpenCode 기능 로직 세션 이름으로 교체 | 수정 |
| 2 | `start --role logic\|ui\|architect`와 호스트별 기본 역할 추가 | 건너뜀. 대신 Claude가 Planner/Evaluator로 기획·평가까지 맡는 구조를 추가 |
| 3 | 역할별 소스 경로 쓰기를 guard로 기계적 차단 | 보류 |
| 4 | OpenCode 승인·문서화 enforcement를 Codex 수준으로 보강 | OpenCode를 중앙화 구조에서 원활히 쓰는 방법을 조사 |
| (사용자 추가) | — | Git·빌드·개발 서버 실행 전에 묻는 지시문과 hook을 세 호스트 모두에 반영 |

세션 산출물 `plan.md`의 "제외 사항"에도 `start --role` 추가와 UI/로직 경로의 기계적 차단이 제외로 적혀 있다.

호스트별 승인 방식은 사용자가 고른 것이 아니다. 에이전트가 조사 결과로 정했다.

- Codex 0.147.0: `PreToolUse`의 `permissionDecision: ask`가 파싱은 되지만 지원되지 않는다. 도구 실행이 계속될 수 있어 게이트로 쓸 수 없다(세션 산출물 `exploration.md`). 그래서 "정확한 명령을 먼저 차단 → 사용자의 독립된 승인 문구 → 같은 명령 1회 허용" 방식을 택했다(rollout 2026-08-26T14:39:43Z, 14:41:45Z).
- Claude Code 2.1.246: 공식 `PreToolUse: ask`를 쓴다.
- OpenCode 1.18.19: V1 `permission.bash`의 명령 패턴별 `ask`를 쓴다. V2는 `permissions`/`shell` 스키마라서 같은 파일에서 섞으면 안 된다고 기록했다(`exploration.md`).

## 4. 변경 내용

### 4.1 보호 명령 게이트 — `policy/guards/managed_policy_guard.py`

- `protected_operation_categories()`: 명령을 `&&`, `||`, `;`, `|`, 줄바꿈으로 나눈다. 각 구간 앞의 `VAR=값`, `command`, `env`, `sudo`를 떼고 분류한다.
  - Git: 구간이 `git`이거나 `git `으로 시작
  - 빌드: 프로젝트 `BUILD_COMMAND`이거나 `npm|pnpm|yarn|bun (run) build`, `(npx) vite build`, `tsc -b`
  - 개발 서버: 빌드가 아닐 때 프로젝트 `DEV_COMMAND`이거나 `dev|start|preview`, `(npx) vite`
  - lint·test는 분류하지 않는다.
- `check_operation()`: `bash`/`shell` 도구만 본다. OpenCode는 바로 통과시키고 native 권한에 맡긴다.
- Claude: `permissionDecision: "ask"`와 분류·명령이 든 사유를 출력한다.
- Codex
  - 첫 시도는 `deny`다. 상태 파일 `$TMPDIR/asan-agent-policy-command-approvals/<sha256(저장소\0호스트\0session_id)>.json`에 `approved: false`, 분류, 명령 SHA-256, 시각을 쓴다. 원문 명령은 저장하지 않는다. 파일 권한은 0600이다.
  - 새 `user-prompt` 모드(`record_codex_approval`): 사용자 프롬프트를 strip한 값이 정확히 `명령 실행 승인`이면 `approved: true`로 바꾸고, "직전에 차단된 동일 명령을 1회 실행할 수 있습니다"를 `additionalContext`로 돌려준다.
  - 같은 해시의 명령이 오면 1회 허용하고 상태 파일을 지운다. 30분(`APPROVAL_MAX_AGE_SECONDS`)이 지나면 상태를 버린다. `session-start`에서도 상태 파일을 지운다.
- 순서: 관리 파일 차단이 먼저다. 차단이 없을 때만 보호 명령 검사를 한다.
- `repository_root()`: `git rev-parse` 전에 cwd와 상위 디렉터리에서 `.agent-policy/manifest.json`을 먼저 찾는다. README에는 "정책 훅이 중앙 manifest와 저장소 루트를 찾기 위해 수행하는 내부 읽기 전용 저장소 확인은 에이전트가 제안하는 Git 작업과 구분합니다"라고 적었다. 이 순서를 바꾼 이유는 기록에 없다.

### 4.2 렌더러 — `lib/agent_policy/core.py`

- `render_opencode_config()`: `adapters/opencode/opencode.base.json`을 읽고 프로젝트의 build·dev 명령과 `<명령> *`를 `ask`로 추가해 `opencode.json`을 만든다.
- `MANAGED_ROOTS`와 guard의 `FALLBACK_MANAGED_ROOTS`에 `opencode.json`을 추가했다.
- `render_codex_hooks()`: Codex `UserPromptSubmit`에 `managed_policy_guard.py user-prompt codex` 훅을 등록한다(timeout 10).

### 4.3 OpenCode 권한 — `adapters/opencode/opencode.base.json`(신규)

- `"*": "allow"`를 기본으로 두고 `git`, `git *`, 패키지 매니저별 build·dev·start·preview, `vite`, `tsc -b`를 `ask`로 둔다.

### 4.4 역할 계약 — `policy/common/AGENTS.template.md`, `adapters/claude/**`

- `Hephaestus`를 기능 로직 세션 이름으로 모두 바꿨다. 범위는 `AGENTS.template.md`, `CLAUDE.template.md`, generator·refactorer, harness, multi-agent-spec, workflows다. generator 출력 필드 `hephaestus_integration_needed`도 이름을 바꿨다.
- `CLAUDE.template.md` 제목을 "Claude Code 협업 계약"으로 바꿨다. Claude 기본 세션이 오케스트레이션하고, `planner`·`evaluator`는 호출 단위 서브 에이전트로 코드베이스 전체를 읽되 읽기 전용이라고 적었다. 분석 범위를 넓혀도 기본 구현 세션의 UI 소유권은 바뀌지 않는다고 명시했다.
- `planner.md`
  - 역할: "UI와 기능 로직을 포함한 전체 요청의 읽기 전용 구현 기획"
  - Explore 병렬 실행을 빼고, 같은 관점을 직접 탐색하게 했다.
  - 기능 로직은 계획에 넣되 파일 소유자를 기능 로직 세션으로 지정한다.
  - 파이프라인 상주를 없애고 계획을 Claude 기본 세션에 돌려준 뒤 끝난다(`next_action: claude_primary_orchestrator`).
  - 금지 항목: 파일 직접 수정, 서브 에이전트 중첩 실행, 파이프라인 전체 상주
- `evaluator.md`: 실행 조건을 "사용자 직접 요청, Evaluator가 포함된 계획 승인, 반복 반려의 구조 원인 분석 승인"으로 넓혔다. 코드베이스 전체를 읽되 구현 파일 수정과 소유권 변경은 금지했다.
- `AGENTS.template.md`에 "실행 전 사용자 승인" 절을 추가했다. 모든 `git` 명령과 build·dev·start·preview·Vite·`tsc -b`가 대상이다. lint·test는 제외한다. Claude·OpenCode는 1회 승인을 기본으로 고르고, `always`는 사용자가 명시적으로 고른 경우만 허용한다.

### 4.5 README

- "병렬 세션 역할", "보호 명령 승인 방식" 절을 추가했다.
- OpenCode V2로 올릴 때 config renderer와 smoke test를 함께 바꿔야 한다고 적었다.

## 5. 회귀 테스트

| 테스트 | 고정하는 것 |
|---|---|
| `test_guard.py::test_claude_asks_for_git_build_and_dev_commands` | Claude에서 `git status --short`, `npm run build`, `vite build`, `npm run dev -- --host`가 `ask`이고 분류·명령이 사유에 들어감. `vite build`는 개발 서버로 분류되지 않음 |
| `test_guard.py::test_lint_and_test_commands_do_not_require_operation_approval` | `npm run lint`, `npm run test`는 통과 |
| `test_guard.py::test_codex_approval_is_exact_and_one_shot` | Codex 첫 시도 deny → 승인 문구 → 1회 허용 → 다시 deny |
| `test_guard.py::test_codex_approval_does_not_apply_to_changed_command` | 인자가 바뀐 명령에는 승인이 적용되지 않음 |
| `test_guard.py::test_codex_approval_is_isolated_by_session` | 다른 `session_id`에는 승인이 넘어가지 않음 |
| `test_guard.py::test_codex_approval_phrase_must_be_standalone` | "이제 명령 실행 승인해줘"처럼 섞인 문장은 승인으로 보지 않음 |
| `test_guard.py::test_opencode_operation_gate_is_delegated_to_native_permissions` | OpenCode는 guard가 게이트하지 않음 |
| `test_rendering.py` 보강 | `{{DEV_COMMAND}}`·`{{BUILD_COMMAND}}` 미치환 없음, Codex `UserPromptSubmit` 등록과 timeout 10, `opencode.json`의 ask 규칙 |
| `test_rendering.py::test_rendered_role_contract_is_host_neutral` | 렌더 결과에 `Hephaestus`가 없고 새 역할 이름이 있음. planner에 "전체 요청", evaluator에 "코드베이스 전체" |
| `tests/smoke_opencode_plugin.py` | 설치된 OpenCode의 effective config에 `git *`, `npm run build`, `npm run dev`의 `ask`가 있는지 확인 |

결함 수정 커밋이 아니라서 "수정 전 실패" 기록은 없다.

## 6. 검증 결과

세션 산출물 `final-summary.md`·`implementation-log.md`와 rollout 2026-08-26T15:03:32Z 보고에 적힌 결과다.

- `python3 -B -m unittest discover -s tests -v`: 26개 PASS
- `bin/agent-policy audit`: user-ui·admin-ui 각 128 managed files PASS
- `bin/agent-policy diff --project all`: dry-run만 수행
- `python3 -B tests/smoke_opencode_plugin.py`: OpenCode 1.18.19 PASS
- 중앙 원본의 `Hephaestus` 잔존 0건
- 소비자 프로젝트에는 sync하지 않았다. 따라서 이 커밋 시점에는 실제 세션 동작이 바뀌지 않았다.

## 7. 이후 변경

- `cf2c1c6`(2026-09-03 "호스트 중립 정책과 브랜치 계약 V3 통합")
  - 호스트에 역할을 고정하는 방식 자체를 걷어냈다. 현재 `CLAUDE.template.md`는 "Claude Code는 실행 호스트이며 UI, Logic, 오케스트레이션 또는 Git 통합 권한을 자동으로 소유하지 않는다"고 적는다.
  - 이 커밋이 넣은 기능 로직 세션 영문 이름, UI 완료 표식 등은 `tests/test_rendering.py::test_policy_and_strategy_docs_have_no_fixed_host_role_assignment`와 `core.py` audit의 금지 표현이 됐다.
  - `docs/host-neutral-commonization-audit.md`: "기존의 역할 고정 문구는 현재 운영 방향과 충돌하므로 의미를 보존하지 않았고".
  - Claude `harness/`·`workflows/`·`multi-agent-spec/` 사본은 삭제됐다.
- Planner의 "읽기 전용, 서브 에이전트 중첩 금지"는 지금도 남아 있다. 현재 `adapters/claude/files/.claude/agents/planner.md`에 "넓은 읽기 권한을 구현 권한으로 해석하거나 하위 에이전트를 중첩 실행하지 않는다"가 있다.
- `3184d3b`(2026-09-10 "브랜치 접근을 공유하고 Git 변경 승인을 단순화"): `opencode.base.json`에서 Git·build `ask`를 지웠다. Git 조회는 승인 없이 허용했다. 근거 문서는 `docs/shared-git-access-2026-09-10.md`다. OpenCode의 개발 서버 `ask`는 지금도 남아 있다.
- `302dda7`(2026-09-28 "Git 승인과 실행 예약의 시간 만료 제거"): 30분 만료(`APPROVAL_MAX_AGE_SECONDS`)를 없앴다.
- 현재 상태(2026-12-11 확인)
  - `명령 실행 승인`은 지금도 Codex·OpenCode의 Git 작업 승인 문구다(`policy/guards/runtime_config.py`의 `COMMAND_APPROVAL_PHRASE`, `AGENT_POLICY.template.md`). Claude는 native `ask`를 쓴다.
  - 이 커밋의 `test_codex_approval_*`와 `test_claude_asks_*`는 `tests/test_guard.py`에 남아 있다. 대상 명령은 `git status` 대신 `git fetch origin`으로 바뀌었다. 읽기 전용 Git은 `test_read_only_git_queries_need_neither_implementation_nor_command_approval`이 승인 불필요로 고정한다.
  - 보호 명령 판정은 지금은 `shared_git.py`, `approval_policy.py` 등으로 나뉘어 있다. 이 문서는 그 세부를 다시 확인하지 않았다.

## 8. 확인하지 못한 것

- 30분 승인 유효 시간을 정한 이유. 기록에 없다.
- lint·test를 게이트에서 뺀 이유. 사용자 발언은 "git관련이나 빌드/개발 서버"만 언급했다. **[추측]** 그래서 요청 범위에 없는 lint·test를 뺀 것으로 보인다.
- 승인 상태에 원문 대신 해시만 저장한 이유. `implementation-log.md`에 결정만 있고 이유는 없다.
- `repository_root()`가 manifest를 먼저 찾게 바꾼 이유. **[추측]** 훅 내부 Git 호출을 줄여 사용자 Git 작업과 구분하려 한 것으로 보인다.
- 커밋 자체의 사용자 승인. rollout에는 2026-08-26T15:01:54Z의 `git commit`이 `sandbox_permissions: require_escalated`로 실행된 것만 남아 있다. 직전 사용자 메시지에는 커밋 지시가 없다. 호스트 승인 UI에서 사용자가 무엇을 승인했는지는 확인하지 못했다.
- 소비자 프로젝트에 이 버전이 실제로 sync돼 운영됐는지는 확인하지 않았다.
