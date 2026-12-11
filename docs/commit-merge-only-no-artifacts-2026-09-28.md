# commit·merge만 하는 요청의 세션 문서 생략 (2026-09-28)

## 0. 요약

- 커밋: `29dcb08 feat: 기존 변경의 Git 완료 작업에서 문서 생성 생략` (12개 파일, +144/-13)
- 작업일과 커밋일이 다르다.
  - 작업: 2026-09-11 10:19~10:51 Codex 중앙 세션(아래 "9/10 기록")
  - 커밋: 2026-09-28 다른 Codex 중앙 세션(아래 "9/28 기록")이 미커밋 변경을 작업 단위로 나눠 커밋했다(9/28 기록 L659의 사용자 지시).
- 계기: 사용자 요청. 소비자 세션의 구체적인 사례 기록은 찾지 못했다.
- 사용자 결정(2026-09-11 10:19, 9/10 기록 L850)
  > 그리고 단순한 merge 작업이나 커밋 작업 자체적인 필수 산출물은 작성하지 않게끔 해.
  > 그러니까 어떤 작업 후에 그 작업에 대한 필수 산출물을 생성하며 거기에 merge/커밋 작업까지 한 걸 작성하는 건 문제가 안되는데 아예 새로운 세션에서 특정 브랜치의 merge/commit 작업만 진행할 땐 필수 산출물을 생성하지 않고, merge/commit 작업만 하도록
- 병합 검토 JSON을 파일 없이 넘기는 `--report-json`은 사용자가 요청하지 않았다. 에이전트가 필요하다고 보고 함께 추가했다(L922). 이 추가를 사용자가 따로 승인한 기록은 없다.
- 자료
  - 9/10 기록: `~/.codex/sessions/2026/09/10/rollout-2026-09-10T12-10-44-01a0894b-da80-7cc0-a2af-ff2148efa9d8.jsonl`
  - 9/28 기록: `~/.codex/sessions/2026/09/28/rollout-2026-09-28T10-17-36-01a0e596-bcba-7072-9759-8e18126f33ce.jsonl`
  - L은 JSONL의 0부터 센 줄 번호다. 시각은 KST다.
- 표시 규칙: 근거가 있는 내용은 출처를 적는다. 근거 없이 추측한 내용은 **[추측]** 으로 표시한다.
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성

## 1. 목적

- 새 세션에서 기존 변경을 commit하거나 기존 branch를 merge하는 일만 할 때는 `plan.md`·`final-summary.md`·`handoff.md`·portfolio를 만들지 않게 한다.
- 구현 작업 뒤에 이어서 commit·merge한 경우는 그 작업의 산출물에 Git 결과를 함께 적는 기존 흐름을 유지한다.

## 2. 이전 설계

- 에이전트의 조사 결과(9/10 기록 L888): "현재 Git 실행기는 문서 없이도 commit·merge를 처리할 수 있지만, 공통 지침과 일부 스킬이 계획서·최종 요약·handoff를 일괄 요구하고 있습니다."
  - 즉 guard가 문서를 강제하지는 않았다. 문서를 쓰게 만든 것은 프롬프트와 스킬의 문장이었다.
  - 공통 정책 "산출물 책임" 절은 `owner`에 `plan.md`·`final-summary.md`를, `contributor`에 `handoff.md`를 예외 없이 요구했다.
  - `portfolio` 스킬 설명은 "변경 작업 완료 후 필수 `portfolio-log.md`"였다. 반면 공통 정책은 portfolio를 이미 "작업 규모나 사용자 요청에 따라 선택"으로 두고 있었다.
- 병합 완료 명령의 제약(L922): `git_operations.py complete`는 `--report <파일>`만 받았다. 그래서 병합만 하는 세션도 검토 JSON을 프로젝트 안 파일로 써야 했다.

## 3. 검토한 방안과 선택

둘 이상의 방안을 비교한 기록은 없다. 에이전트가 정해 알린 기준은 다음이다(L922).

- "예외는 세션에 고정하지 않고 현재 요청에 적용하겠습니다. 이후 기능 수정이나 오류 해결까지 맡게 되면 일반 작업의 산출물 규칙을 적용하도록 하겠습니다."
- 검토 내용을 명령 인자로 전달할 수 있게 해 "새 세션에서 문서 파일을 만들지 않고도 형제 브랜치 검토와 승인을 거쳐 병합"하게 한다.

## 4. 변경 내용

### 4.1 정책 문서

- `policy/common/skills/policy/documentation/SKILL.md`: "commit·merge만 수행하는 요청" 절을 맨 앞에 더했다.
  - `owner`·`contributor`, 새 세션 여부와 관계없이 필수 산출물, 선택 로그, 빈 세션 디렉터리를 만들지 않는다. 사용자가 문서를 명시적으로 요청하면 그 기록만 쓴다.
  - 상태 확인·stage·형제 검토·검증·Git 승인·정리는 요청에 포함된다. 결과는 대화로 보고한다.
  - Git 승인·관계·검토·실행의 runtime 기록은 유지한다.
  - 같은 작업에서 코드·문서·설정을 바꿨다면 정상 산출물을 쓴다. 새 세션이 이전 작업의 누락 문서를 대신 채우지 않는다.
  - 판단은 현재 요청의 실제 수행 내용으로 한다. 전용 role·세션 모드·branch 제한을 만들지 않는다.
  - 예시: "A branch의 기존 변경만 commit해줘"는 문서 없음. "A 기능을 수정하고 commit·merge까지 해줘"는 A 산출물에 함께 기록.
- `policy/common/AGENT_POLICY.template.md`: 작업 흐름 9단계, "산출물 책임" 절, handoff 절에 같은 예외를 적었다.
- `policy/common/skills/policy/git-branch-strategy/SKILL.md`: 예외 문단을 더했다. 병합 절차 3·4단계를 `--report-json` 기준으로 바꿨다.
- `policy/common/skills/policy/portfolio/SKILL.md`: "필수"를 "선택하거나 요청받았을 때"로 바꿨다. 이 수정은 같은 작업에서 했다(9/10 기록 L938, 10:25). **[추측]** 공통 정책의 "선택" 규정과 맞추려는 수정으로 보인다.
- `policy/common/templates/README.md`, `handoff.md`, `handoff.template.md`, `adapters/claude/CLAUDE.template.md`, `lib/agent_policy/cli.py`의 `--responsibility` 도움말: 같은 예외를 적었다.

### 4.2 병합 완료 명령

- `policy/guards/git_operations.py`의 `complete`
  - `--report`와 `--report-json`을 상호 배타 필수 인자로 바꿨다.
  - `--report`는 기존처럼 현재 프로젝트 안의 파일만 받는다.
  - `--report-json`은 JSON 객체 문자열을 그대로 받는다.
- `policy/guards/integration_review.py`의 `require_report`: 보고가 JSON 객체가 아니면 "검토 보고는 JSON 객체여야 합니다."로 거부한다. 이후 `evidence_digest`와 필수 항목 검사는 그대로다.

## 5. 회귀 테스트

`tests/test_relation_operations.py`

| 테스트 | 고정하는 것 |
| --- | --- |
| `test_commit_existing_changes_without_creating_session_artifacts` | 세 host × `owner`·`contributor`. 보호 실행기로 기존 변경을 commit해도 `.{host}/logs`가 생기지 않는다 |
| `test_inline_merge_review_preserves_approval_without_session_artifacts` | `--report-json`으로 준비한 병합이 세 host guard를 통과한다. 승인 전 `execute`는 거부되고, 승인 후 병합된다. 어떤 host 로그 디렉터리도 생기지 않는다 |
| `test_inline_merge_review_rejects_invalid_or_incomplete_evidence` | 깨진 JSON, 배열, `null`, 빈 객체, 오래된 digest, 빈 필수 항목을 종료 코드 2로 거부한다. traceback이 없다 |
| `test_file_merge_report_keeps_project_boundary_and_excludes_inline_input` | 프로젝트 밖 `--report` 파일은 거부한다. 두 인자를 함께 주면 거부한다. 기존 프로젝트 안 보고 파일은 계속 쓸 수 있다 |

- 이 테스트들은 실행기와 guard 동작만 고정한다. "commit·merge만 할 때 문서를 쓰지 않는다"는 프롬프트 규칙이라 기계적으로 검사하지 않는다.

## 6. 검증 결과

- 수정 전: "병합 명령이 보고 파일 없이는 실패하는 것을 확인"(9/10 기록 L964, 10:26).
- 수정 후: 전체 289개 테스트와 audit 통과(L1303, 10:51). 두 프로젝트의 세 host inject 프롬프트에 예외가 들어간 것도 확인했다(L1022).
- 스킬 형식 검사 도구는 PyYAML이 없어 실행하지 못했다(L1111, L1303).
- 커밋 시점(9/28 기록 L826): 커밋 단계마다 CLI 실행, audit, 테스트 import(이 단계 294개)만 확인했다.

## 7. 이후 변경

- `--report-json`
  - `4a71a45`(2026-10-29 "feat: 오케스트레이션 작업별 승인 조회와 보고 틀·집계 스크립트 실행 허용")와 `6631e53`(2026-12-07 "feat: 오케스트레이션 세션의 반복 차단과 토큰 낭비를 줄이는 guard·문서 개선")이 관련 코드를 고쳤다.
  - 현재 `git_operations.py`에도 `--report`/`--report-json` 상호 배타 인자가 그대로 있다(2026-12-11 확인).
- 문서 예외
  - `ed79c48`(2026-09-30 "feat: UI 자산 선정과 선행 구현별 컨트롤러 계약 정책 추가")가 같은 문구 주변을 고쳤다.
  - 현재 `documentation/SKILL.md` 8행의 "commit·merge만 수행하는 요청" 절과 `AGENT_POLICY.template.md` 51·91·116행의 예외가 남아 있다.
- 이 동작은 지금도 유지된다.

## 8. 확인하지 못한 것

- 중앙 저장소의 이 작업 세션 산출물. `.codex/logs/sessions/`·`.claude/logs/sessions/`에는 2026-09-03·09-07·09-17(API 패턴) 세션과 오케스트레이션 현황판 기록만 있고 이 작업의 기록은 없다.
- 사용자가 이 요청을 하게 된 소비자 세션 사례
- `--report-json` 추가와 portfolio "필수" 문구 변경에 대한 사용자의 별도 승인
- 커밋 `29dcb08`의 트리 그대로의 전체 테스트 결과. 9월 11일 작업 순서는 이 작업이 먼저였고, 커밋 순서는 `302dda7`(승인 만료 제거)가 먼저다.
