# 복구한 미확인 쓰기의 포맷 재차단 수정과 Stop 자동 포맷 (2026-09-30)

## 0. 요약

- 커밋: `b7c9d3a fix: 미확인 쓰기 포맷 복구와 종료 시 자동 포맷 보강` (8개 파일, +118/-15)
- 계기: user-ui EC 구매자 Logic 세션의 포맷이 같은 차단에 반복해서 막혔다.
  - 이미 복구한 과거 실패 호출이 "결과 미확인"으로 다시 나타났다.
  - 차단 문구에 같은 파일이 두 번 찍혔다.
  - 사용자가 붙여 넣은 소비자 출력: "코드 쓰기의 결과가 미확인되어 포맷 완료로 처리할 수 없습니다: …/ec-buyer-ui/src/pages/ec/ui/EcRoutes.tsx …/EcRoutes.tsx" (T 2026-09-30T02:38:49Z)
- 사용자 요청: "이건 왜 이런 거야? 쓰기 결과에 대한 판정에 문제가 있는 거야? 작업 후에 Stop 단계란 거는 작업이 완료되는 시점에 자동으로 포맷을 실행해야 하는 건데 왜 막히고 있는 지 모르겠어. 애초에 stop 단계에서 작업이 완료될 때 자동 포맷 동작이 설정되어 있는 지도 모르겠어" 그리고 "이 내용은 다른 세션에서 발생했던 문제야. 해결하고, …" (T 2026-09-30T02:38:49Z)
- 사용자 결정: 수정 방식을 고르는 결정 기록은 없다. 위 요청에 따라 에이전트가 구현했다.
- 커밋 요청: "작업 단위 커밋" (T 2026-09-30T06:01:40Z). 같은 요청의 6개 커밋 중 세 번째다.
- 기록 위치
  - T = `~/.codex/sessions/2026/09/28/rollout-2026-09-28T15-43-02-01a0e6c0-acbf-7793-9df5-586673fdf3b3.jsonl` (시각은 UTC)
  - R = `docs/policy-execution-review-2026-09-29.md` "EC 구매자 포맷 차단: 원인·현재 상태·수정" 절
  - H = `logs/projects/user-ui/codex/sessions/ec-buyer-logic/handoff.md` (소비자 인계 문서의 중앙 사본)
- 표시 규칙: 기록에서 근거를 찾은 내용은 출처를 적는다. 근거 없이 추측한 내용은 **[추측]** 으로 표시한다.
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성

## 1. 발생한 문제

- 소비자 세션의 `formatting.py apply`가 "결과 미확인 코드 쓰기를 먼저 확인한 뒤 포맷하세요."로 거부됐다. 이후 test·build도 진행하지 않았다 (H "차단 근거와 중앙 정책 후속").
- 막은 기록: `formatting/v1/calls/1879c356….json`의 과거 호출 `exec-eddc9579-5267-4562-a18e-bb76a4f95850`. 이 호출의 쓰기 복구 `7c19d02a…`는 이미 `stage: done`이었다 (H).
- 소비자 세션은 "현재 대화를 resume하지 말고 … 새 Logic 세션을 시작해" 달라고 안내했다 (사용자 인용, T 2026-09-30T02:38:49Z).
- 이 안내는 뒤에 정정됐다. 같은 세션에서 정상 저장 후 포맷·lint·대상 테스트 59개·build를 통과하고 `55194e6`으로 커밋했다 (H 15·21·26행, R 같은 절).
- 사용자는 Stop 단계에 자동 포맷이 있는지도 몰랐다 (0절 인용). 실제로 기존 Stop은 포맷 필요 여부만 검사했다 (R).

## 2. 원인

### 2.1 복구한 호출이 다시 미확인으로 보임

- 수정 전 `unconfirmed_calls`는 과거 미확인 호출을 매번 다시 판정했다. 다음 조건을 모두 만족할 때만 그 호출을 건너뛰었다.
  - 원래 호출의 활성 쓰기 예약이 없다.
  - 같은 주체의 최신 정상 저장 token이 그 호출의 token과 다르다.
  - 그 token이 현재 전역 writer token과 같다.
- 다른 UI assignment(`de67eb2a…`)가 같은 `EcRoutes.tsx`를 고치자 전역 writer가 바뀌었다. 그러자 마지막 조건이 깨져 이미 복구한 실패가 다시 살아났다 (H 68~69행, R).
- 소비자 세션도 같은 원인을 짚었다: "복구된 기록을 제외할 때 현재 assignment의 token과 전역 writer token 일치를 요구한다. 이후 다른 세션이 파일을 수정하면 과거 실패가 재활성화되는 구조다." (H)

### 2.2 같은 파일이 두 번 표시됨

- `record_before`가 한 patch 안의 같은 대상을 중복으로 기록했다. 그래서 차단 목록에도 두 번 나왔다 (R).
- 같은 파일을 한 patch에서 두 번 다루는 사례: admin-ui `inquiry-controller-completion`의 handoff Delete/Add patch가 `multiple operations target`으로 끝났다 (`logs/projects/admin-ui/codex/sessions/inquiry-controller-completion/handoff.md` 155행).

### 2.3 apply_patch의 명시적 실패를 성공·실패로 판정하지 못함

- 수정 전 `event_protocol.tool_outcome`은 apply_patch 결과가 `Success. Updated the following files:`로 시작할 때만 판정했다. `apply_patch verification failed:` 같은 명시적 실패는 결과 미확인으로 남았다 (diff).
- 에이전트가 찾은 관련 사례: maintenance-api의 "같은 파일의 Delete/Add 패치 실패 후 미확인 기록이 남아 포맷 차단" (T 2026-09-29T08:17:02Z).

### 2.4 Stop은 검사만 함

- 기존 `format-stop`은 `formatting.check`만 불렀다. 포맷이 필요하면 알리기만 하고 실제 Prettier는 실행하지 않았다 (diff, R).

## 3. 검토한 방안과 선택

- 방안을 비교한 기록은 없다.
- R에 적힌 제외 원칙: "단순히 pending 상태를 전부 지우거나 다른 작성자의 파일을 덮어쓰는 해결은 하지 않는다."
- 소비자 세션이 요청한 회귀 사례(H): "실패 도구 기록 → 승인 복구 → 정상 수정·포맷 → 다른 assignment의 같은 파일 정상 수정·커밋 → 원 assignment에서 다른 기능 포맷. 이 마지막 단계가 재차 차단되지 않아야 한다."

## 4. 변경 내용

### 4.1 `policy/guards/formatting.py`

- `resolve_superseded_calls` 추가
  - 기존 `unconfirmed_calls` 안의 판정 조건을 옮겼다. 파일 hash가 최신 정상 저장과 같다는 조건을 더했다.
  - 조건이 맞으면 옛 호출 기록에 `resolved_by`(대체 call·token·sha256·사유 `completed-write-supersedes-recovered-call`)를 영구히 남긴다.
  - 같은 주체(owner)의 기록만 다룬다. 다른 주체의 수정으로는 해소하지 않는다.
- 호출 위치
  - `record_after`(성공 확인 시)
  - `require_before_validation`(등록된 검증 명령 직전)
  - `apply`(포맷 직전, lock 안)
  - Stop 자동 포맷
- `unconfirmed_calls`: 이제 `resolved_by`가 있고 활성 예약이 없으면 건너뛴다. 결과 목록의 중복을 없앤다.
- `record_before`: 같은 호출 안의 중복 대상 경로를 token 만들기 전에 합친다.

### 4.2 `policy/guards/event_protocol.py`

- apply_patch 결과가 `apply_patch verification failed:`, `Failed to find expected lines`, `Invalid patch:`로 시작하면 실패로 판정한다.
- tool 이름의 접두(`xxx.apply_patch`)도 인식한다.
- 부분 변경이 있을 수 있는 결과는 여전히 미확인이다 (R).

### 4.3 `policy/guards/managed_policy_guard.py` — Stop 자동 포맷

- `format-stop`에서 공통 formatter가 켜져 있고 `stop_hook_active`가 아니면 다음 순서로 실행한다.
  1. 50초 alarm을 건다.
  2. events lock 안에서 `resolve_superseded_calls`를 부른다.
  3. 미확인 호출과 포맷 대기 파일의 worktree 목록을 구한다.
  4. 미확인 호출이 없으면 lock 밖에서 worktree마다 `formatting.apply`를 부른다. apply가 전후 상태를 다시 검사한다.
  5. 예외는 `_format_stop_error`에 담는다.
- `dispatch`의 `format-stop`: `_format_stop_error`가 있으면 그 문구를 쓴다. `check`의 예외도 "Stop 포맷 미완료: …"로 바꿔 보고한다.
- 첫 Stop 실패는 차단해 원인을 알린다. 반복 Stop(`stop_hook_active`)은 미완료를 알리고 종료 순환을 끊는다 (`AGENT_POLICY.template.md` 변경 문구).

### 4.4 host 시간 제한

- `adapters/claude/events.json`, `adapters/codex/events.json`의 `format-stop` timeout: 15 → 60초.
- `adapters/opencode/.../agent-policy.js`: `format-stop`도 60000ms.
- R: "host timeout도 맞췄다." **[추측]** Stop에서 Prettier를 실제로 돌리게 되어 내부 50초 제한보다 긴 host 제한이 필요했던 것으로 보인다.

### 4.5 문서

- `AGENT_POLICY.template.md`의 Stop/idle 설명
  - 자기 코드 변경을 실제 포맷한다.
  - 미확인 쓰기·다른 작성자의 변경·stage된 파일·문법 오류는 포맷 완료로 보지 않는다.
  - 포맷은 lint·test·build 성공을 대신하지 않는다.

## 5. 회귀 테스트

| 테스트 (`tests/test_formatting.py`) | 고정하는 것 |
| --- | --- |
| `test_recovered_call_stays_resolved_after_another_session_edits_and_commits` | 2.1의 소비자 사례. 복구·정상 저장 뒤 다른 세션이 같은 파일을 수정·커밋해도 원래 세션의 새 파일 포맷이 통과 |
| `test_stop_persists_recovery_evidence_for_legacy_calls_even_without_pending_files` | `resolved_by`가 없는 기존 기록도 Stop에서 근거를 남김. 포맷 대기 파일이 없어도 동작 |
| `test_stop_runs_formatter_without_a_validation_command` | 세 host에서 Stop만으로 기본·linked worktree 파일이 실제 포맷되고 차단하지 않음 |
| `test_duplicate_patch_targets_have_one_unknown_diagnostic_and_known_failure_releases_them` | 같은 대상 두 번인 patch는 진단에 한 번만 표시. `apply_patch verification failed` 결과로 예약이 풀림 |
| 기존 심볼릭 링크 테스트 보강 | 첫 Stop은 `block`. 반복 Stop은 차단 없이 사유만 표시 |

- R "검증과 적용" 절은 "복구 호출의 재발, 중복 patch 대상, Stop 포맷 미실행"을 "실패 재현 후 수정한 회귀 검사"로 적었다. 테스트별 수정 전 실패 출력은 남아 있지 않다.

## 6. 검증 결과

- 포맷 수정은 1차 작업에 포함됐다: "EC 포맷 문제는 복구한 과거 쓰기 기록이 다른 세션의 수정 뒤 다시 미확인으로 나타나는 오류였습니다. 이를 수정했고, 기존에 검사만 하던 Stop에서 실제 자동 포맷을 실행하도록 변경했습니다." 그 시점에 "전체 371개 테스트, 중앙 audit, diff 검사 모두 통과" (T 2026-09-30T03:37:37Z)
- 최종 상태(6개 커밋 합계): 381개 테스트, audit, diff 검사 통과 (T 2026-09-30T06:01:16Z, R "검증과 적용").
- 커밋 뒤 audit 통과 (T 2026-09-30T06:10:52Z).
- 실제 EC 소비자 세션에 새 bundle로 다시 적용해 본 기록은 없다. 그 세션은 이미 구 bundle로 해결을 마친 상태였다 (H).

## 7. 이후 변경

- 같은 날 커밋 직후 다른 포맷 차단이 보고됐다: "이거 계속 포멧 관련 에러가 발생하네." (T 2026-09-30T06:51:04Z, admin-ui 판매자 UI)
  - 원인은 이 커밋과 다르다. Claude의 실행 전 거절(`PermissionDenied`)을 adapter가 받지 못한 것이었다 (R "2026-09-30 판매자 UI의 반복 포맷 차단" 절).
  - `5cfad5e`(2026-10-06) "Claude 실행 전 쓰기 거절의 예약 복구"로 고쳤다.
- `95723a1`(2026-10-12): 충돌 병합 중에는 Stop 포맷을 병합 commit 뒤로 미룬다(`formatting.merging`). `docs/merge-format-deadlock-2026-10-12.md`.
- `2bd24bf`(2026-10-22): 포맷 lock 구간의 Git 조회 공유. PostToolUse 시간 제한 조정. `docs/write-reservation-timeout-2026-10-22.md`.
- `9f58e3c`(2026-10-26): Stop 자동 포맷이 worktree 하나의 실패로 멈추지 않는다. 실패를 모아 보고하고 막은 쓰기 예약을 보여 준다. `docs/stop-format-blocking-reservation-2026-10-26.md`.
- `d149601`(2026-10-29): 대화 기록이 없는 에이전트의 쓰기 예약 자동 해소.
- 현재 상태(2026-12-11 `main` 확인)
  - `resolve_superseded_calls`와 `resolved_by` 판정이 그대로 있다.
  - apply_patch 실패 문구 인식이 그대로 있다.
  - Stop 자동 포맷이 있다. 위 변경으로 병합 중 연기와 worktree별 실패 수집이 더해졌다.
  - claude·codex `format-stop` timeout은 60초 그대로다.

## 8. 확인하지 못한 것

- 각 테스트의 수정 전 실패 출력.
- 이 커밋 단독 상태의 테스트 결과. 검증은 6개 커밋을 합친 최종 상태 기준이다.
- format-stop 내부 50초·host 60초 값을 고른 근거.
- 사용자가 Stop에서 실제 포맷을 실행하는 방식을 따로 승인한 기록. 0절의 요청 문장 외에는 없다.
