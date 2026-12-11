# Git 명령 승인과 실행 예약의 시간 만료 제거 (2026-09-28)

## 0. 요약

- 커밋: `302dda7 fix: Git 승인과 실행 예약의 시간 만료 제거` (6개 파일, +110/-4)
- 작업일과 커밋일이 다르다.
  - 작업: 2026-09-11 Codex 중앙 세션(아래 "9/10 기록")
  - 커밋: 2026-09-28 다른 Codex 중앙 세션(아래 "9/28 기록")이 쌓여 있던 미커밋 변경을 작업 단위로 나눠 커밋했다. 사용자 지시(9/28 기록 L659, 11:34): "작업 단위로 커밋 진행해. 이전에 작업했던 항목들 있으면 그거 먼저 커멋하고, 너가 지금 작업했던 내용을 가장 마지막으로 커밋하는 순서대로 진행하면 돼"
- 계기: 사용자 요청. 소비자 세션의 구체적인 사례 기록은 찾지 못했다.
- 사용자 결정
  - 2026-09-11 11:59:02 (`~/.codex/history.jsonl`): "그리고 시간초 지나서 \"명령 실행 승인\" 무효화 하는 거 없" (문장이 끝나기 전에 전송됨)
  - 2026-09-11 11:59:34 (9/10 기록 L1666): "\"명령 실행 승인\"에 대한 유효 기간 없애"
  - 1회 실행 제한과 변경 재확인을 유지한 것은 에이전트가 정해 알렸다(L1669). 이 부분을 사용자가 따로 승인한 기록은 없다.
- 자료
  - 9/10 기록: `~/.codex/sessions/2026/09/10/rollout-2026-09-10T12-10-44-01a0894b-da80-7cc0-a2af-ff2148efa9d8.jsonl`
  - 9/28 기록: `~/.codex/sessions/2026/09/28/rollout-2026-09-28T10-17-36-01a0e596-bcba-7072-9759-8e18126f33ce.jsonl`
  - L은 JSONL의 0부터 센 줄 번호다. 시각은 KST다.
- 표시 규칙: 근거가 있는 내용은 출처를 적는다. 근거 없이 추측한 내용은 **[추측]** 으로 표시한다.
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성

## 1. 발생한 문제

- Codex·OpenCode에서 보호 Git 실행은 guard가 먼저 막고, 사용자가 `명령 실행 승인`을 입력해야 풀린다.
- 이 승인에는 두 개의 시간 제한이 있었다(9/10 기록 L1706: "승인 요청·응답 기록은 30분, 승인 후 실행 예약은 120초가 지나면 무효가 됩니다").
  - 승인 요청·응답 상태 파일: 30분
  - 승인 후 실행 예약(`<작업 ID>.grant.json`): 120초
- 사용자가 늦게 답하거나 승인 뒤 실행이 늦어지면 같은 승인을 다시 요구받았다. **[추측]** 사용자의 첫 메시지("시간초 지나서 … 무효화")로 보아 실제로 겪은 것으로 보인다. 어느 세션에서 겪었는지는 기록에 없다.

## 2. 원인

- `policy/guards/runtime_config.py`의 `APPROVAL_MAX_AGE_SECONDS = 30 * 60`
  - `approval_policy.load_approval_state`가 `load_json_state(path, max_age=APPROVAL_MAX_AGE_SECONDS)`로 읽었다. 30분이 지나면 빈 상태가 되어 승인이 사라졌다.
  - 처음 들어온 커밋: `3a291fc`(2026-08-27 "feat: 멀티 호스트 승인 게이트와 역할 계약 확장"). `git log -S`로 확인했다.
- `policy/guards/git_operations.py`의 `_execute`
  - `state.read(grant_path, max_age=120)`. 120초가 지나면 "이 작업의 사용자 승인과 도구 실행 예약이 필요합니다."로 실행을 거부했다.
  - 처음 들어온 커밋: `42a43ef`(2026-09-10 "feat: 세션 독립 브랜치 관계와 안전한 완료 통합 구현").
- 두 제한을 왜 30분·120초로 정했는지는 커밋 메시지와 `docs/`에 기록이 없다. **[추측]** 오래된 승인이 바뀐 상태에 재사용되는 것을 막는 안전장치로 보인다. 같은 목적은 작업 fingerprint·HEAD 재검사가 이미 맡고 있다.

## 3. 검토한 방안과 선택

둘 이상의 방안을 비교한 기록은 없다. 에이전트는 "시간 제한을 제거하겠습니다. 승인 후 대상이나 변경 내용이 달라졌을 때 재확인하는 검사는 유지하겠습니다."라고 알리고 바로 진행했다(9/10 기록 L1669).

## 4. 변경 내용

- `policy/guards/runtime_config.py`: `APPROVAL_MAX_AGE_SECONDS`를 지웠다.
- `policy/guards/approval_policy.py`의 `load_approval_state`: 시간 제한 없이 읽는다. 주석은 "Command approval is consumed or revoked by events, never by elapsed time."이다.
- `policy/guards/git_operations.py`의 `_execute`: 실행 예약을 시간 제한 없이 읽는다. 다음 검사는 그대로다.
  - 예약의 `fingerprint`가 작업과 같아야 한다.
  - 예약의 host·assignment가 현재 실행 주체와 같아야 한다("다른 도구 실행의 승인 예약입니다").
  - 실행하면 예약 파일을 지운다. 같은 예약으로 다시 실행할 수 없다.
- 승인이 무효가 되는 경우는 이제 이벤트뿐이다: 사용자 취소, 1회 사용, HEAD 등 대상 상태 변경, 다른 실행 주체.
- 문서
  - `policy/common/AGENT_POLICY.template.md` hook 절: "명령 승인 요청·응답과 승인 후 실행 예약은 경과 시간만으로 만료되지 않는다."
  - `policy/common/skills/policy/git-branch-strategy/SKILL.md`: 답변이나 실행이 늦어졌다는 이유로 같은 승인을 다시 요구하지 않는다는 문단을 더했다.

## 5. 회귀 테스트

`tests/test_relation_operations.py`. 공통 도우미 `backdate_state`는 상태 파일의 `created_at`을 0으로 바꿔 오래된 기록을 만든다.

| 테스트 | 고정하는 것 |
| --- | --- |
| `test_command_approval_does_not_expire_before_or_after_user_response` | Codex·OpenCode. 요청 후 오래돼도 승인이 기록되고, 승인 후 오래돼도 pre-tool이 허용하고 실행된다. 두 번째 실행은 거부된다 |
| `test_execution_reservation_does_not_expire_or_allow_reuse` | 세 host. 오래된 실행 예약으로 실행되고, 예약 파일이 지워지며, 재실행은 거부된다 |
| `test_old_command_approval_still_honors_revocation_and_changed_state` | Codex·OpenCode. 오래된 승인이라도 취소나 HEAD 변경 뒤에는 거부된다 |
| `test_old_execution_reservation_keeps_identity_and_change_checks` | 다른 host·assignment는 "다른 도구 실행"으로 거부되고 예약은 남는다. HEAD가 바뀌면 거부된다 |

## 6. 검증 결과

- 수정 전(9/10 기록 L1725, 12:04): 앞의 두 테스트가 실패했다.
  - 승인 테스트(Codex·OpenCode): `AssertionError: False is not true`. 오래된 요청 뒤 승인이 기록되지 않았다.
  - 예약 테스트(세 host): `Git 작업: 이 작업의 사용자 승인과 도구 실행 예약이 필요합니다.`
- 수정 중 Codex가 차단을 종료 코드 0과 JSON `"deny"`로 돌려줄 수 있음을 확인해 테스트 판정을 맞췄다(L1748).
- 수정 후 새 테스트 4개 통과(L1765). 전체 294개와 audit 통과(L2106, 12:33).
- 커밋 시점(9/28 기록 L826): 각 커밋 단계에서 CLI 실행, audit, 테스트 import만 확인했다. 이 커밋 단계는 테스트 290개가 import됐다. 커밋 단계마다 전체 테스트를 다시 돌리지는 않았다.
- 작업 순서와 커밋 순서가 다르다. 9월 11일에는 "commit·merge 전용 요청의 문서 생략"(`29dcb08`) 작업을 먼저 했고, 커밋은 이 변경이 먼저다. 그래서 이 커밋의 트리 그대로 전체 테스트를 돌린 기록은 없다.

## 7. 이후 변경

- `7b614ef`(2026-09-30 "fix: 미실행 Git 승인 재개와 병합 차단 진단 개선"): `명령 실행 승인 취소` 등 취소 문구와 `revoke_consent`를 더했다. 시간 만료는 다시 넣지 않았다.
- 현재 코드(2026-12-11 확인)
  - `approval_policy.load_approval_state`는 같은 주석과 함께 시간 제한 없이 읽는다.
  - `git_operations._execute`도 시간 제한 없이 예약을 읽는다.
  - `policy/guards`에서 `max_age`는 `runtime_state.read`의 정의에만 남아 있다.
- 이 동작은 지금도 유지된다.

## 8. 확인하지 못한 것

- 중앙 저장소의 이 작업 세션 산출물. `.codex/logs/sessions/`·`.claude/logs/sessions/`에는 2026-09-03·09-07·09-17(API 패턴) 세션과 오케스트레이션 현황판 기록만 있고 이 작업의 기록은 없다.
- 사용자가 승인 만료를 겪은 소비자 세션과 그 시각
- 30분·120초 제한을 처음 둔 이유
- 커밋 `302dda7`의 트리 그대로의 전체 테스트 결과
