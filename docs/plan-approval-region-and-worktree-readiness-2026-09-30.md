# 계획 승인 영역과 worktree별 구현 준비 분리 (2026-09-30)

## 0. 요약

- 커밋: `aa7a2e4 fix: 계획 승인 영역과 워크트리별 구현 준비 분리` (10개 파일, +290/-11)
- 계기: 중앙 정책 세션에서 사용자가 현행 guard 동작을 질문하면서 세 가지 문제가 드러났다.
  1. `plan.md`에 진행 상황만 적어도 구현 승인이 풀렸다.
  2. `plan.md`가 없어도 준비 기록 세 개만 채우면 소스 변경이 허용됐다.
  3. 같은 세션이 다른 worktree로 옮겨도 처음 worktree의 준비 기록을 그대로 썼다.
- 사용자 결정
  - 계획 해시: "해시에 포함할/제외 할 내용을 분리해서 plan 템플릿 수정 작업 진행해" (T 2026-09-30T02:38:49Z)
  - plan 존재 검사: "계획서(plan.md)는 필요한 게 맞기 때문에 존재 여부 검증이 필요하긴 해." (T 2026-09-29T07:37:37Z)
  - worktree별 준비: "바뀐 워크트리에서 작업할 땐 해당 준비 조건을 새로 갱신하는 방식으로 하면 되지 않을까?" (T 2026-09-30T02:38:49Z), 이어서 "일단 필요한 작업 진행하고, orchestration의 에이전트는 나중으로 미루자." (T 2026-09-30T05:27:09Z)
  - 스킬·탐색 적합성 문구: "1번 : 그 내용 추가하면 돼." (T 2026-09-29T07:37:37Z)
- 커밋 요청: "작업 단위 커밋" (T 2026-09-30T06:01:40Z). 같은 요청에서 6개 커밋이 만들어졌고 이 커밋은 그중 두 번째다.
- 기록 위치
  - T = `~/.codex/sessions/2026/09/28/rollout-2026-09-28T15-43-02-01a0e6c0-acbf-7793-9df5-586673fdf3b3.jsonl` (중앙 정책 Codex 세션, 시각은 UTC)
  - R = `docs/policy-execution-review-2026-09-29.md` (같은 세션이 쓴 검토 문서, `354ed19`로 커밋)
- 표시 규칙: 기록에서 근거를 찾은 내용은 출처를 적는다. 근거 없이 추측한 내용은 **[추측]** 으로 표시한다.
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성

## 1. 발생한 문제

### 1.1 진행 기록만 바꿔도 구현 승인이 풀림

- 사용자 질문: "승인 당시 plan.md 해시가 있으면 내용 변경을 감지해 승인을 무효화합니다. … 이 내용은 plan 자체에 대한 내용 변경을 의미하는 거야?" (T 2026-09-29T04:16:57Z)
- 에이전트 답변: 전체 파일 해시를 비교하므로 "수정 대상에 결제 API 추가" 같은 범위 변경과 "탐색 완료" 체크 같은 진행 갱신이 똑같이 승인을 푼다 (T 2026-09-29T04:21:49Z).
- 사용자 지적: "plan에 진행상황을 갱신하는 것만으로 해당 세션을 막을 수 있다는 것은 규모가 큰 작업 내용에 대한 작업 파이프라인이 존재하는 경우 1차 작업 뒤에 plan 수정 시 해당 세션을 사용할 수 없다는 거잖아." (T 2026-09-29T07:37:37Z)
- 정정: 세션이 막히는 것이 아니라 구현 승인만 풀린다. 같은 세션에서 재승인하면 이어갈 수 있다 (T 2026-09-29T08:17:02Z, R 2절).

### 1.2 plan.md 없이도 소스 변경 허용

- 에이전트가 임시 저장소에서 확인했다: 계획서와 UI 자산 문서가 없어도 세 준비 기록을 채우면 소스 변경이 허용된다 (사용자가 T 2026-09-29T04:16:57Z에 인용한 이전 답변).
- 세 준비 기록은 문서가 아니라 이벤트 상태다: `implementation_approved`, `skill_confirmed`, `exploration_completed`(UI 역할은 `ui_exploration_completed`) (T 2026-09-29T04:21:49Z, R 3절).

### 1.3 다른 worktree가 첫 worktree의 준비를 빌려 씀

- 수정 전에는 준비 기록이 세션 하나에 하나였다. 같은 세션이 linked worktree로 옮겨도 기존 기록을 그대로 썼다 (T 2026-09-29T04:21:49Z 표 "같은 세션 → 같은 프로젝트의 다른 linked worktree: 기존 세션 기록을 유지할 수 있음").
- R의 재현: agent A의 Skill, agent B의 Read, root의 Proceed 뒤 agent C가 다른 worktree를 Edit하는 것이 허용됐다 (R "Claude orchestration" 절).

## 2. 원인 (이전 설계)

- 계획 해시
  - `e60ade9`(2026-09-09)에서 들어왔다. 당시 보고 F05: "기존 plan.md 내용 변경과 child의 구현 범위 확대는 구현 재승인 필요" (`docs/runtime-remediation-2026-09-08.md` 49행).
  - 목적은 "승인 뒤 계획·작업 범위가 달라졌는데 이전 승인을 계속 사용하는 것을 방지"였다 (T 2026-09-29T08:17:02Z).
  - `3184d3b`의 V4 전환이 branch 소유권을 없앨 때도 이 비교는 유지됐다 (R 2절).
  - 진행 표시까지 승인을 풀어야 한다는 별도 요구는 찾지 못했다 (R 2절).
- 수정 전 `approval_scope`는 `plan.read_bytes()` 전체의 SHA-256을 썼다 (`git show aa7a2e4^:policy/guards/approval_policy.py`).
- plan이 없으면 digest가 빈 문자열이었다. `load_harness_state`는 승인 당시 digest가 있을 때만 비교했다. 그래서 plan 없이 받은 승인은 나중에 만든 plan에도 그대로 유효했다.
- 준비 기록(`skill_confirmed` 등)은 세션 단위 harness state 하나에 기록됐다. `shared_git.pre_tool`은 세션 root 하나로 `implementation_gate_denial`을 한 번만 불렀다. 쓰기 대상 worktree는 따로 보지 않았다.

## 3. 검토한 방안과 선택

| 방안 | 출처 | 결과 |
| --- | --- | --- |
| 계획 해시 자체를 없앤다 | 사용자 제안 "일단 이 내용은 무효화 해야 할 거 같아" (T 2026-09-29T07:37:37Z) | 채택 안 함 |
| 템플릿에 해시 대상 영역을 두고 진행 기록은 제외 | 사용자 제안, 에이전트 권장 "말씀하신 분리 방식이 적절합니다" (T 2026-09-29T08:17:02Z) | **채택** (T 2026-09-30T02:38:49Z) |

- 에이전트는 "템플릿만 변경하면 현재 전체 파일 비교가 계속 작동하므로, 템플릿과 해시 계산을 함께 수정해야 합니다"라고 했다 (T 2026-09-29T08:17:02Z).
- worktree별 준비는 사용자가 방식을 직접 제안했다 (0절 인용). 다른 방안을 비교한 기록은 없다.
- 미커밋 코드 내용을 준비 해시에 넣는 방식은 "매 편집마다 준비가 해제되는 구조"라서 쓰지 않았다 (R 3절).

## 4. 변경 내용

### 4.1 계획 템플릿

- `policy/common/templates/plan.template.md`
  - `<!-- asan-plan:approval:start:v1 -->`와 `<!-- asan-plan:approval:end:v1 -->` 표식을 넣었다.
  - 표식 안: 목표, 작업 유형, 범위(대상 repository·branch·worktree), 제외, 제약, 역할, 스킬, 계약, 검증, 위험.
  - 표식 밖: 새 절 "진행 기록 (해시 제외)"와 "승인".
- `policy/common/templates/plan.md`: 표식 규칙, 같은 세션 재승인, 표식 없는 기존 계획은 전체 파일 비교 유지, 여러 worktree를 다룰 때 대상 명시.

### 4.2 `policy/guards/approval_policy.py`

- `plan_fingerprint` 추가
  - 파일이 없거나 symlink거나 비면 오류 "현재 세션의 plan.md 작성".
  - 표식이 있으면 각각 한 줄에 정확히 한 번, 시작이 끝보다 앞이어야 한다. 아니면 오류.
  - 영역 안 줄의 끝 공백을 지우고 앞뒤 공백을 정리한 뒤 `asan-plan-approval-v1\n` 접두와 함께 SHA-256.
  - 영역이 비면 오류.
  - 표식이 없으면 기존처럼 전체 파일 해시.
- `approval_scope`: 공유 Git 모드에서 `plan_error`를 함께 돌려준다.
- `load_harness_state`: 공유 Git 모드에서는 승인 당시 digest가 비어 있어도 현재 digest와 다르면 승인을 푼다. plan 없이 받은 승인이 나중 plan에 이어지지 않는다.
- worktree별 준비 기록 추가
  - `preparation_path`: `readiness-worktree-<worktree 경로 해시>` 상태 파일.
  - `load_preparation`: 기록의 scope(worktree·branch·HEAD·역할)가 현재와 다르면 빈 기록으로 본다. checkout이나 commit으로 HEAD가 바뀌면 다시 준비해야 한다.
  - `record_preparation`: 성공한 도구 호출을 실행 위치와 읽은 대상의 worktree별로 기록한다. 스킬 근거는 실행 위치(cwd·workdir)의 worktree에만 기록한다. 다른 worktree를 읽은 기록이 현재 worktree의 준비를 덮어쓰지 않는다.
  - `record_post_tool`: 공유 Git 모드에서는 세션 state 대신 `record_preparation`만 부른다.
- `readiness_context`·`implementation_gate_denial`: 누락 항목에 `plan_error`를 더한다. 차단 문구와 SESSION_READINESS에 대상 worktree 경로를 표시한다.

### 4.3 `policy/guards/shared_git.py`

- 구조화된 쓰기의 대상 경로를 확인하지 못하면 막는다.
- 대상 worktree마다 `implementation_gate_denial`을 부른다. 세션 산출물 경로는 뺀다. 한 patch가 두 worktree를 고치면 둘 다 검사한다.

### 4.4 문서

- `AGENT_POLICY.template.md` 5단계
  - hook은 스킬 적합성, 조사 충분성, 재사용 비교의 타당성을 판정하지 않는다고 적었다.
  - 에이전트는 hook 허용만으로 준비가 충분하다고 보고하지 않는다고 적었다.
- `AGENT_POLICY.template.md`에 추가한 내용
  - 계획 산출물은 승인 전에 세션 로그에 쓸 수 있다.
  - worktree가 바뀌면 그 위치에서 다시 확인한다.
  - PreTool은 plan 존재와 승인 영역 해시를 본다.
- `review-checklist/SKILL.md`: 스킬 호출·경로 탐색 성공은 준비 기록일 뿐 품질 검증이 아니다. 근거가 없으면 FAIL.
- 이 문서 변경은 사용자의 "스킬 항목이나 시스템 프롬프트에 명시하거나 hook으로 구현할 수 있으면 구현해봐" (T 2026-09-29T04:16:57Z)와 "그 내용 추가하면 돼" (T 2026-09-29T07:37:37Z)에 대응한다.

## 5. 회귀 테스트

| 테스트 | 고정하는 것 |
| --- | --- |
| `test_plan_approval.py::test_progress_updates_keep_approval_but_scope_changes_require_same_session_reapproval` | 진행 기록 변경은 승인 유지. 승인 영역 변경은 승인 해제. 같은 세션 `Proceed`로 다시 허용 |
| `test_plan_approval.py::test_plan_is_required_even_when_all_three_preparation_events_succeed` | 준비 세 개가 있어도 plan 없으면 차단 |
| `test_plan_approval.py::test_plan_created_after_approval_needs_approval_for_that_plan` | plan 없이 받은 승인은 나중에 만든 plan에 쓰이지 않음 |
| `test_plan_approval.py::test_malformed_or_empty_approval_region_cannot_be_approved` | 표식 누락·순서 뒤바뀜·중복·빈 영역 차단 |
| `test_plan_approval.py::test_legacy_plan_keeps_full_document_comparison` | 표식 없는 계획은 전체 비교 유지 |
| `test_worktree_readiness.py::test_each_worktree_needs_its_own_evidence_but_can_reuse_the_approved_plan` | 세 host에서 둘째 worktree는 자기 스킬·탐색이 필요. 계획 승인은 재사용. 다른 위치 탐색이 첫 worktree 준비를 지우지 않음 |
| `test_worktree_readiness.py::test_checkout_or_head_change_requires_fresh_target_exploration` | branch 전환·commit 뒤 다시 탐색 필요 |
| `test_worktree_readiness.py::test_patch_cannot_borrow_preparation_from_the_first_worktree` | 두 worktree를 고치는 patch는 미준비 쪽 때문에 차단 |
| `test_shared_git_access.py` 기존 2개 | 새 규칙에 맞춰 plan 작성과 대상 worktree 탐색을 fixture에 추가 |
| `test_formatting.py` fixture | 포맷 테스트가 plan 검사에 막히지 않도록 plan 작성 단계 추가 |

- R "검증과 적용" 절은 다음을 "실패 재현 후 수정한 회귀 검사"로 적었다: 진행 문구 변경의 승인 해제, plan 없이 source 허용, 잘못된 승인 표식, 계획 생성 전 승인 재사용, worktree 준비 공유. 테스트별 수정 전 실패 출력은 남아 있지 않다.

## 6. 검증 결과

- 에이전트 보고: "전체 테스트 381개, 중앙 audit, diff 검사를 통과했습니다." (T 2026-09-30T06:01:16Z)
- R "검증과 적용" 절: 381/381 통과. 23개 파일을 4개 프로세스로 나눠 실행했다(967.873초). central-contract·admin-ui·user-ui audit PASS.
- 커밋 뒤: "검증된 최종 파일과 일치하며, 커밋 후 audit도 통과했습니다." (T 2026-09-30T06:10:52Z)
- 이 검증은 6개 커밋을 합친 최종 상태 기준이다.

## 7. 이후 변경

- `7408f15`(2026-10-09) "한 세션의 여러 작업을 위한 작업 ID별 계획 승인과 재개": 오케스트레이션 작업 ID마다 계획 승인을 둔다. 현재 `board_tasks`·`task_scope`도 같은 `plan_fingerprint`를 쓴다.
- `6631e53`(2026-12-07), `docs/orchestration-repeated-improvements-2026-12-04.md`
  - B8+B9
    - 이 커밋의 "스킬 근거는 실행 위치가 그 worktree일 때만" 규칙이 Claude 하위 에이전트에서 문제가 됐다. Bash 호출마다 cwd가 기본 checkout으로 돌아가기 때문이다.
    - `chained_reads`를 추가했다. `cd <worktree> && cat <SKILL.md>`처럼 `&&`로만 이은 읽기도 그 worktree의 근거로 인정한다.
    - worktree·HEAD 단위 기록 자체는 유지했다.
  - B4
    - `plan_fingerprint`에서 `content_fingerprint`를 분리했다.
    - 승인한 계획의 승인 영역을 바꾸는 쓰기를 막는다. 사용자가 `계획 수정`을 입력하면 풀린다.
    - 진행 기록은 별도 `progress.md`로 옮겼다.
- 현재 상태(2026-12-11 `main` 확인)
  - `PREPARATION_FLAGS`, `readiness-worktree-` 경로, scope(worktree·branch·HEAD·역할) 비교가 그대로 있다.
  - 표식 판정 규칙(한 줄 한 번, 빈 영역 거부, 표식 없으면 전체 해시)이 그대로 있다.
  - 이 커밋의 회귀 테스트 두 파일은 이후 수정 없이 남아 있다.

## 8. 확인하지 못한 것

- 각 테스트의 수정 전 실패 출력. R에 "실패 재현 후 수정"이라고만 있다.
- 6개 커밋을 나눈 뒤 이 커밋 단독 상태에서 테스트를 돌린 기록은 없다. 에이전트는 "한 파일에 섞인 변경도 해당 단위로 나누고, 검증된 최종 파일 내용은 유지하겠습니다"라고 했다 (T 2026-09-30T06:04:37Z).
- 소비자 세션에서 진행 기록 갱신 때문에 실제로 승인이 풀린 사례 기록. 사용자의 지적은 설명을 듣고 한 추론이었다. 재현은 임시 저장소에서만 했다 (T 2026-09-29T08:17:02Z).
- 해시 접두 `asan-plan-approval-v1`와 정규화 규칙(줄 끝 공백 제거)을 고른 이유. 기록이 없다. **[추측]** 편집기 차이로 승인이 풀리지 않게 하려는 것으로 보인다.
