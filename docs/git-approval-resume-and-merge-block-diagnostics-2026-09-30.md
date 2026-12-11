# Git 실행 전 차단 후 승인 재개와 병합 차단 진단 (2026-09-30)

## 0. 요약

- 커밋: `7b614ef fix: 미실행 Git 승인 재개와 병합 차단 진단 개선` (8개 파일, +225/-8)
- 계기
  1. admin-ui 문의 controller 세션의 commit이 Git 실행 전에 막혔다. 원인을 해소하고 재시도하자 이미 받은 승인을 다시 요구했다.
     - 사용자가 붙여 넣은 소비자 보고: "기존 커밋 승인 기록이 남아 있는데도 중앙 훅이 재실행을 차단했습니다." 사용자 요청: "원인 추적하고, 관련해서 해결법 얘기해봐" (T 2026-09-29T01:19:39Z)
  2. 병합이 막혔을 때 이유와 선택지를 사용자가 알 수 없었다.
- 사용자 결정
  - 병합 차단 보고: "단순 거부로 끝내는 게 아니라. 다만, 쓰기 권한이나 assignment 같은 중앙 정책 자체적으로 수정해야 하는 항목들은 사용자에게 명시해주면 되는 거고." (T 2026-09-30T02:38:49Z)
  - 직접 부모 검사 유지: "완료 병합 땐 직접 부모를 검사하긴 해야 돼." (T 2026-09-29T04:16:57Z)
  - 기준 branch 동기화: "sy-min 브랜치에 있는 추가 커밋이 현 내 작업에 영향을 끼치는 게 아니라면 merge를 시도하지 않게끔 해." (T 2026-09-30T02:38:49Z)
  - 승인 재개 구현 착수: "일단 필요한 작업 진행하고, orchestration의 에이전트는 나중으로 미루자." (T 2026-09-30T05:27:09Z)
- 커밋 요청: "작업 단위 커밋" (T 2026-09-30T06:01:40Z). 같은 요청의 6개 커밋 중 네 번째다.
- 기록 위치
  - T = `~/.codex/sessions/2026/09/28/rollout-2026-09-28T15-43-02-01a0e6c0-acbf-7793-9df5-586673fdf3b3.jsonl` (시각은 UTC)
  - R = `docs/policy-execution-review-2026-09-29.md` 9절·10절·"inquiry-ui 삭제 관계와 로그 수집" 절
  - H = `logs/projects/admin-ui/codex/sessions/inquiry-controller-completion/handoff.md` "2026-09-29 Git 실행 차단 상태" 절
- 표시 규칙: 기록에서 근거를 찾은 내용은 출처를 적는다. 근거 없이 추측한 내용은 **[추측]** 으로 표시한다.
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성

## 1. 발생한 문제

### 1.1 실행하지 않은 Git 작업의 재승인 요구

H의 순서는 다음과 같다.

1. commit 작업 `c18ac37c5b7fd609a4ad94d6a508c658`(15개 파일 `git add` + `git commit`)에 사용자 `명령 실행 승인`을 받았다.
2. 최초 실행이 Git stage 전에 멈췄다. 같은 세션의 실패한 문서 편집 호출이 쓰기 예약으로 남아 있었기 때문이다.
3. 그 예약을 공식 복구 작업 `4da0beaa…`로 해소했다. 이 복구도 별도 승인을 받았다.
4. 같은 `execute`를 다시 부르자 PreToolUse 훅이 "명령 실행 승인으로 답하세요"로 막았다. `show`에는 같은 fingerprint와 기존 `authorized` 기록이 남아 있었고 stage는 `prepared`였다.
5. `recover`도 "승인받아 시작한 동일 완료 작업만 복구할 수 있습니다"로 막혔다.

- 결과: "commit·merge 모두 미실행" (H).
- 소비자 세션은 이것이 Git 정책의 "승인된 같은 작업 묶음은 다시 질문하지 않는다"와 충돌한다고 보고했다 (H, T 2026-09-29T01:19:39Z).

### 1.2 병합 차단의 원인을 알 수 없음

- 사용자 요구: 병합 전 검사에서 문서와 실제가 다르면 "sy-main 브랜치에 어떤 차이가 있다 실제 문서와 이런 차이가 있다를 사용자에게 명시하며 어떻게 할 지를 선택하게끔 유도하는 게 나을 거 같아." (T 2026-09-30T02:38:49Z)
- 수정 전 `prepare_completion`·`validate`의 오류는 "검토한 저장소 또는 변경이 달라졌습니다. 재검토하세요." 한 줄이었다. 어느 branch의 무엇이 바뀌었는지 없었다 (diff).

### 1.3 이미 삭제된 branch의 관계 기록

- 다른 소비자 세션의 안내: "feature/inquiry-ui가 아직 '삭제되지 않음'으로 남아 있을 수 있습니다." (사용자 인용, T 2026-09-30T02:38:49Z)
- 조사 결과 실제 ref·worktree는 없었다. 중앙 graph UUID `9de70896…`도 이미 `deleted: true`였다. 추가 retire는 하지 않았다 (R "inquiry-ui 삭제 관계와 로그 수집" 절).

## 2. 원인

에이전트 분석 (T 2026-09-29T01:26:44Z, R 10절)은 다음과 같다.

- `git_operations._execute`가 실행 예약(grant 파일)을 먼저 지웠다.
- 그 뒤 `validate`·`assert_idle`을 검사했다. 미확인 쓰기를 발견하면 Git 시작 전에 예외로 끝났다. 승인은 이미 소모된 상태였다.
- 재시도 때 `shared_git.pre_tool`은 저장된 `authorized`를 재개 근거로 쓰지 않았다. 새 승인을 요구했다.
- `recover`는 완료·병합 작업만 허용했다. 일반 commit 작업은 복구할 수 없었다.
- 에이전트는 Codex와 OpenCode에서 같은 순서를 임시 저장소로 재현했다 (T 2026-09-29T01:26:44Z).
- 사용자는 세션을 잘못 닫은 것이 원인인지 물었다 (T 2026-09-30T02:38:49Z). 답: 강제 종료가 아니라 Git 실행 전 검사 실패에서 예약을 먼저 소모한 결함이다 (T 2026-09-30T03:37:37Z, R 10절).

## 3. 검토한 방안과 선택

에이전트가 제시한 방향 (T 2026-09-29T01:26:44Z):

| 방안 | 판단 |
| --- | --- |
| 작업 승인과 도구 호출 1회의 실행 예약을 분리. 실행 전 상태·같은 fingerprint·미철회·같은 주체를 확인하면 기존 승인으로 예약을 다시 발급 | 권장 |
| `prepared` 상태의 실행 전 실패와 일부 실행된 중단을 구분 | 함께 적용. 일부 실행은 명령 전체를 자동 반복하지 않음 |
| 검사 순서만 바꿔 쓰기 예약을 먼저 검사 | "순서 변경만으로는 이미 소모된 승인이나 실행 직전 실패를 해결하지 못하므로 재개 경로도 필요합니다" |

- 사용자가 이 중 하나를 고른 기록은 없다. 이후 "일단 필요한 작업 진행하고" (T 2026-09-30T05:27:09Z)로 착수했다.
- 다른 세션으로의 승계에 대한 사용자 질문: "A 세션에서 작업했던 git 작업들은 B 세션에서 이어서 하려면 A 세션에서 첫 실행 때 받았던 승인 … 들을 다시 받고 이어서 B 세션이 작업하는 흐름인거지?" (T 2026-09-30T02:38:49Z)
  - 구현은 다른 세션·주체의 자동 승계를 막는 쪽이다 (R 10절).

## 4. 변경 내용

### 4.1 승인 재개 (`policy/guards/git_operations.py`)

- `consent_path`, `consent_context`
  - 세션별 `operation-consent` 상태를 둔다.
  - 동의 맥락은 host·assignment·native session·철회 세대(epoch)다.
- `revoke_consent`: epoch를 1 올린다. 저장된 동의와 이미 발급한 ticket이 무효가 된다.
- `resumable`: 다음을 모두 만족할 때만 참이다. 마지막에 `validate`로 현재 대상·변경을 다시 확인한다.
  - kind가 `git`이다.
  - stage가 `prepared`다.
  - `results`가 비어 있다.
  - `authorized.fingerprint`가 현재 fingerprint와 같다.
  - session id가 있다.
  - `authorized.consent`가 현재 동의 맥락과 같다.
- `grant`: ticket에 동의 맥락을 함께 저장한다.
- `_execute`
  - git lock 안에서 ticket의 동의 맥락이 현재와 같은지 먼저 본다. 다르면 "Git 실행 승인이 취소·철회되었습니다."
  - `validate`를 통과한 뒤에 `authorized`(동의 맥락 포함)를 저장하고 grant를 지운다. 실행 전 검사에서 실패하면 예약이 남는다.
  - 재시도 전 실패 이유 `reason`은 `previous_failure`로 옮긴다. 성공한 실행에 옛 차단 이유가 남지 않는다 (R 10절).

### 4.2 재시도 흐름 (`shared_git.py`, `event_protocol.py`, `approval_policy.py`)

- `shared_git.pre_tool`
  - stage가 `prepared`가 아닌 operation의 execute는 막는다. 안내: "이미 시작하거나 완료된 실행입니다. show로 실제 결과를 확인하세요."
  - `resumable`이 참이면 grant를 새로 발급하고 `emit_operation_resume`으로 알린다.
- `event_protocol.emit_operation_resume`
  - Claude에는 `permissionDecision: "allow"`를 돌려준다. 다시 native 권한을 묻지 않는다.
  - 다른 host에는 안내만 한다.
- `approval_policy.record_user_prompt`
  - `명령 실행 승인 취소`, `git 승인 취소`, `revoke git approval`, `cancel git approval` 입력을 받으면 동의를 철회한다.
  - 대기 중 승인이 있을 때 거절 표현이 오면 역시 철회한다.
- Claude의 native 승인 요청 전에 생긴 grant만으로는 동의가 되지 않는다. 실제 runner 진입에서만 `authorized.consent`가 생긴다 (R 10절).

### 4.3 병합 차단 진단 (`integration_review.py`, `git_operations.py`)

- `integration_review.change_message` 추가. 검토 snapshot과 현재 snapshot을 비교한다. 바뀐 항목마다 다음을 출력한다.
  - branch 이름, 기대 HEAD·현재 HEAD
  - 두 HEAD 사이 `diff --name-status`(최대 20개)
  - worktree 상태 변화
  - 관계·하위 작업·통합 기록 변화
  - 마지막 줄: "재검토하여 새 검토를 승인받거나 병합을 보류하세요. 기존 승인을 반복해도 이 차이는 해소되지 않습니다."
- `prepare_completion`: 저장소 불일치와 snapshot 변경 오류를 나눴다. snapshot 변경이면 `change_message`를 쓴다.
- `validate`의 completion 분기: `change_message`에 operation ID·stage와 "이전 실행·검증 결과는 show로 확인하세요"를 붙인다.

### 4.4 `git-branch-strategy/SKILL.md`

- `prepared`에서 막힌 일반 Git의 같은 `execute <id>` 재시도 규칙과 범위를 추가했다. 관계 변경·완료 병합은 자동 재예약 대상이 아니다.
- 외부 삭제 후 남은 관계 기록 확인 절차를 추가했다. `git branch --list`·`git worktree list --porcelain`·`graph`를 대조한다. 이미 `deleted: true`면 다시 retire하지 않는다 (1.3).
- 기준 branch 동기화 전 영향 조사를 추가했다. 영향이 없으면 merge를 준비·요청·실행하지 않는다 (0절 사용자 결정).
- 병합 차단 보고 항목을 추가했다: 실제 오류, 검사 기준, 기대값·현재값, 병합 실행 여부, 남은 결과, 다음 조치. 같은 승인을 반복해서 해결되는 문제로 설명하지 않는다.
- 쓰기 예약은 worktree 편집 독점 잠금이 아니라고 적었다. 에이전트가 재현한 내용이다: "A의 예약이 남아 있어도 B의 소스 편집 요청이 허용되는 것을 재현했습니다." (T 2026-09-29T08:17:02Z)

## 5. 회귀 테스트

| 테스트 | 고정하는 것 |
| --- | --- |
| `test_git_approval_resume.py::test_preflight_failure_reuses_same_approval_once_for_all_hosts` | 세 host에서 승인 → 쓰기 예약으로 실행 전 차단 → 예약 해소 → 재승인 없이 실행. Claude는 `allow`. 성공 뒤 같은 ID 재실행은 거부 |
| `test_git_approval_resume.py::test_resume_cannot_transfer_to_another_actor_or_an_executing_operation` | 다른 host·session·assignment, `executing`, 부분 결과, 동의 맥락 없는 과거 `authorized`는 재개 불가 |
| `test_git_approval_resume.py::test_revocation_invalidates_saved_consent_and_an_already_issued_ticket` | `명령 실행 승인 취소`가 저장 동의와 발급된 ticket을 무효화. 새 승인 뒤에는 실행 가능 |
| `test_git_approval_resume.py::test_unexecuted_native_permission_request_is_not_durable_consent` | Claude에서 권한 요청만 하고 실행하지 않은 grant는 동의가 아님. 재시도는 다시 `ask` |
| `test_git_approval_resume.py::test_changed_contents_cannot_resume_even_with_saved_consent` | 저장 동의가 있어도 HEAD가 바뀌면 재개하지 않음 |
| `test_relation_operations.py::test_stale_merge_review_reports_branch_expected_and_current_head` | 검토 뒤 부모가 바뀌면 오류에 branch 이름·기대/현재 HEAD·변경 파일·"재검토"·"보류"가 나옴 |

- R "검증과 적용" 절은 "오래된 병합 검토의 불명확한 진단, Git 미실행 차단 후 재승인 요구, Claude 재시도의 native 허용 응답 누락"을 "실패 재현 후 수정한 회귀 검사"로 적었다. 테스트별 수정 전 실패 출력은 남아 있지 않다.

## 6. 검증 결과

- 최종 상태(6개 커밋 합계): 381개 테스트, audit, diff 검사 통과 (T 2026-09-30T06:01:16Z, R "검증과 적용").
- R: "Git 관계 40개 … 유지하고 Git 승인 재개 5개 … 추가".
- 실제 과거 operation `c18ac37c…`의 state를 고치거나 다시 실행하지 않았다 (R 10절). 그 작업이 새 bundle로 재개됐는지는 이 세션 기록에 없다.

## 7. 이후 변경

- `9290291`(2026-10-06) "병합된 작업의 파일 보존과 사후 정리 지원"
  - 새 `post_merge_cleanup.py`의 `recover`가 이 커밋의 `consent_context`로 원래 주체의 철회되지 않은 승인을 확인한다.
- `9dbbfaa`(2026-10-26): 병합 검토 보고의 항목 형식 오류를 항목별로 알린다.
- `e58e05d`(2026-11-19): 실행기 출력 요약. `docs/board-wait-merge-and-runner-summary-2026-11-19.md`.
- 현재 상태(2026-12-11 `main` 확인)
  - `resumable`, `consent_context`, `revoke_consent`, `emit_operation_resume`, `previous_failure`, `change_message`가 남아 있다.
  - `resumable`과 `_execute`의 동의 검사 구간은 이 커밋 이후 바뀌지 않았다(`git log -L` 기준).
  - SKILL.md의 재시도·관계 기록·동기화 전 영향 조사 문단도 그대로 있다.

## 8. 확인하지 못한 것

- 각 테스트의 수정 전 실패 출력.
- 이 커밋 단독 상태의 테스트 결과. 검증은 6개 커밋을 합친 최종 상태 기준이다.
- 철회 문구 네 개를 누가 정했는지. 사용자가 정한 기록은 없다. **[추측]** 에이전트가 기존 승인 문구 `명령 실행 승인`에 맞춰 정했다.
- 거절 표현이 오면 대기 승인과 함께 저장 동의까지 철회하는 동작을 사용자가 따로 확인한 기록.
- 이 수정 뒤 admin-ui 문의 controller commit이 실제로 어떻게 마무리됐는지. 중앙 사본 H에는 차단 상태까지만 있다.
