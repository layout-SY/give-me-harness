# 세션 산출물 폴더 이름 선택과 충돌 방지 (2026-09-28)

## 0. 요약

- 커밋: `4827f0d feat: 세션 산출물 이름 선택과 충돌 방지 지원` (14개 파일, +274/-23)
- 작업일과 커밋일이 다르다.
  - 작업: 2026-09-15 10:54~11:30 Codex 중앙 세션(아래 "9/10 기록")
  - 커밋: 2026-09-28 다른 Codex 중앙 세션(아래 "9/28 기록")이 미커밋 변경을 작업 단위로 나눠 커밋했다(9/28 기록 L659의 사용자 지시).
- 계기: 사용자 요청. 사용자는 Claude만 언급했지만 변경은 세 host에 같이 적용된다.
- 사용자 결정(2026-09-15 10:54, 9/10 기록 L3468)
  > 그리고 claude의 세션 산출물 위치가 어떤 일련번호 아니면 안되는 거 같아. 직접 세션 산출물을 생성하는 세션에서 지정한 명칭으로 세션 산출물을 저장하는 폴더명을 지정할 수 있게 해줘.
- 이름 충돌 검사, 재개 시 `--session-dir` 거부, 예약 해제 결함 수정은 에이전트가 정해 진행했다. 사용자가 따로 승인한 기록은 없다.
- 자료
  - 9/10 기록: `~/.codex/sessions/2026/09/10/rollout-2026-09-10T12-10-44-01a0894b-da80-7cc0-a2af-ff2148efa9d8.jsonl`
  - 9/28 기록: `~/.codex/sessions/2026/09/28/rollout-2026-09-28T10-17-36-01a0e596-bcba-7072-9759-8e18126f33ce.jsonl`
  - L은 JSONL의 0부터 센 줄 번호다. 시각은 KST다.
- 표시 규칙: 근거가 있는 내용은 출처를 적는다. 근거 없이 추측한 내용은 **[추측]** 으로 표시한다.
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성

## 1. 발생한 문제

- 세션 산출물 폴더 이름을 세션이 정할 수 없었다.
- launcher가 정한 자동 경로 `{host 경로}/{YYYY-MM-DD}-{task slug 또는 role}-{assignment 앞 8자}`만 쓸 수 있었다.
  - 중앙 archive에 이 형식의 폴더가 남아 있다. 예: `logs/projects/*/claude/sessions/2026-09-09-ui-598b9af7`, `2026-09-14-ui-91a69efa`, `logs/projects/*/codex/sessions/2026-09-08-logic-1e866cae`.
  - 폴더 이름만으로는 어떤 작업인지 알기 어렵다. **[추측]** 사용자가 "일련번호 아니면 안되는 거 같아"라고 한 것은 이 형식을 본 결과로 보인다.
- 에이전트가 회귀 테스트로 재현한 증상(9/10 기록 L3538): "원하는 이름으로 첫 문서를 쓰면 '다른 세션의 산출물'로 잘못 차단되는 현상".

## 2. 원인

에이전트의 판단(9/10 기록 L3504): "원인은 일련번호 형식 제한이 아니라, 실행기가 자동 생성한 폴더를 처음부터 해당 세션의 유일한 저장 위치로 고정하는 데 있습니다."

- `shared_git.protected_path`는 binding 기록이 없으면 환경 변수 `ASAN_SESSION_DIR`를 이 세션의 폴더로 보았다. 그 밖의 폴더에 쓰면 "다른 세션의 산출물은 읽기 전용입니다"로 막았다.
- 이름 형식 제한도 있었다. `runtime_config.SESSION_NAME_PATTERN = [A-Za-z0-9][A-Za-z0-9._-]{1,127}`
  - 한글을 받지 않았다.
  - 2자 이상만 받았다. `예약`, `A` 같은 짧은 이름은 거부됐다.
  - `cli.normalized_session_dir`(`--session-dir`)도 같은 정규식을 썼다.
- 이 제한을 둔 이유는 기록에 없다. 같은 정규식은 최초 구축 커밋 `1fc8070`(2026-08-26)부터 있다. `cf2c1c6`(2026-09-03)에서 `SESSION_NAME_PATTERN`이라는 이름이 됐다(`git log -S`).

## 3. 검토한 방안과 선택

둘 이상의 방안을 비교한 기록은 없다. 에이전트가 알린 방향은 다음이다(L3504).

- 첫 산출물을 쓸 때 세션이 이름을 고른다.
- 기존 산출물 경로 예약·보호 기능을 재사용해 이름 충돌과 덮어쓰기를 막는다.
- 한 번 저장한 위치는 재개 후에도 유지한다.
- `--session-dir`로 직접 지정한 경로는 그대로 존중한다.

## 4. 변경 내용

### 4.1 이름 규칙

- 새 파일 `policy/guards/artifact_names.py`. launcher와 guard가 같이 쓴다.
  - `valid_session_name`: NFC 정규화 후 1~128자, UTF-8 255바이트 이하, 첫 글자는 문자나 숫자, 나머지는 문자·숫자·`._-`.
  - `name_key`: NFC 정규화 후 `casefold`. 대소문자·Unicode 표현만 다른 이름을 같은 이름으로 본다.
- `runtime_config.SESSION_NAME_PATTERN`을 지우고 `artifact_policy`의 세 곳이 `valid_session_name`을 쓰게 했다.
- `lib/agent_policy/runtime.py`의 `load_runtime`이 `artifact_names`를 불러올 수 있게 했다.

### 4.2 launcher

- `lib/agent_policy/injection.py`
  - 새 환경 변수 `ASAN_SESSION_DIR_MODE`. `--session-dir`를 줬거나 공유 Git 접근 bundle이 아니면 `explicit`, 그 밖은 `suggested`.
  - 자동 경로는 이제 "충돌 없는 추천값"이다(코드 주석).
  - 재개(`resume_assignment`)에 `--session-dir`를 주면 거부한다. 저장된 위치를 덮어쓰지 않기 위해서다.
- `lib/agent_policy/cli.py`: `run_start`가 `ASAN_SESSION_DIR`를 따로 덮어쓰던 코드를 지웠다. `--session-dir` 검사를 `valid_session_name`으로 바꿨다.

### 4.3 guard

- `shared_git.protected_path`: 새 인자 `selecting`. PreTool 쓰기 검사이고 `suggested` 모드이며 아직 binding이 없으면 추천 경로에 묶지 않는다.
- `shared_git.artifact_name_denial`(새 함수): binding이 없는 첫 쓰기에서만 검사한다.
  - 다른 세션의 claim이 같은 이름(`name_key` 기준)을 갖고 있으면 거부한다.
  - 같은 세션의 claim이면 통과한다. 실패한 쓰기의 일부 파일을 계속 복구할 수 있게 하기 위해서다.
  - 프로젝트의 모든 worktree의 산출물 폴더와 중앙 `logs/projects/<project>/<host>/sessions/`에 같은 이름이 있으면 "이미 기록이 있는 산출물 이름입니다"로 거부한다.
- `artifact_policy.complete_binding`: 실패한 쓰기의 이름 예약 해제 조건을 고쳤다.
  - 에이전트가 테스트 중 발견한 기존 결함이다(L3615): "같은 폴더에 두 쓰기가 진행 중일 때 먼저 실행한 쓰기가 실패하면, 남은 쓰기의 이름 보호까지 풀릴 수 있었습니다."
  - 이제 같은 이름의 진행 중 쓰기가 없고, 성공한 binding도 그 이름을 쓰지 않을 때만 해제한다.
- `artifact_policy.session_directory_context`(새 함수): SessionStart와 branch-context(압축 시 문맥)에 다음 중 하나를 출력한다.
  - 저장된 경로와 마지막 기록 위치. "재개·압축·worktree 이동 후에도 이 폴더 이름을 유지하세요."
  - `suggested` 모드에서 아직 이름을 안 정했으면 추천 경로와 "날짜·일련번호는 필수가 아닙니다"
  - `managed_policy_guard`의 `check_session`과 `branch-context`가 이를 호출한다.
- 문서 안내의 `{YYYY-MM-DD-task-slug}`를 `{session-name}`으로 바꿨다.

### 4.4 문서

- `README.md`, `policy/common/AGENT_POLICY.template.md`, `policy/common/skills/policy/documentation/SKILL.md`, `adapters/claude/CLAUDE.template.md`: 이름 선택 규칙, 예시(`회의실-예약-UI`), 충돌 시 다른 이름 선택, 기존 폴더를 옮기거나 이름을 바꾸지 않는다는 규칙을 적었다.

## 5. 회귀 테스트

`tests/test_injection.py`

| 테스트 | 고정하는 것 |
| --- | --- |
| `test_artifact_directory_default_is_suggested_and_explicit_name_is_preserved` | 기본은 `suggested`. `회의실-예약-UI`, `예약`, `A`, `reservation-ui`를 `--session-dir`로 주면 그대로 쓰고 `explicit`이다 |
| `test_artifact_directory_rejects_unsafe_names` | `..`, 숨김 이름, 경로 구분자, 역슬래시, 줄바꿈, NUL, `$(pwd)`, 129자, 255바이트 초과(`가` 86자)를 거부한다 |
| `test_resume_does_not_override_saved_artifact_directory` | 재개에 `--session-dir`를 주면 거부한다 |

`tests/test_shared_git_access.py`(실제 렌더된 guard를 새 프로세스로 실행)

| 테스트 | 고정하는 것 |
| --- | --- |
| `test_session_can_choose_artifact_name_on_first_write_and_keep_it_after_restart` | 세 host가 첫 쓰기에서 이름을 고른다. 기본 checkout과 linked worktree 모두에서 다른 이름 쓰기는 막힌다. SessionStart가 고른 이름을 알린다 |
| `test_artifact_name_reservation_blocks_other_sessions_and_aliases_before_file_creation` | 파일이 생기기 전이라도 다른 세션의 같은 이름·대소문자만 다른 이름을 막는다 |
| `test_failed_first_artifact_write_releases_name_for_retry` | 첫 쓰기가 실패하면 예약이 풀려 다른 이름을 고르거나 다른 세션이 쓸 수 있다 |
| `test_artifact_name_stays_reserved_until_all_pending_writes_fail` | 두 쓰기 중 하나만 실패하면 예약이 남는다(L3615 결함) |
| `test_custom_name_does_not_adopt_unowned_history_in_any_worktree` | 어느 worktree에든 남은 이전 세션 폴더 이름은 쓰지 않는다. 원본은 그대로다 |
| `test_custom_name_does_not_reuse_archived_directory` | 중앙 archive에 있는 이름은 쓰지 않는다 |
| `test_explicit_artifact_name_and_other_host_boundary_remain_enforced` | `explicit`이면 지정한 이름만 쓴다. 다른 host 경로는 여전히 막힌다 |
| `test_custom_artifact_name_flows_to_assignment_log_mirror` | 고른 이름이 assignment 로그 수집과 중앙 archive 경로(`회의실-예약-UI`)로 그대로 이어진다 |

## 6. 검증 결과

- 수정 전: 원하는 이름의 첫 쓰기가 "다른 세션의 산출물"로 막히는 것을 재현했다(9/10 기록 L3538). 예약 해제 결함도 재현했다(L3615). 실패 출력 원문은 이 문서 작성 중 따로 추출하지 않았다.
- 수정 후: 전체 325개 테스트와 audit 통과(L3922, 11:30).
- 커밋 시점(9/28 기록 L826): 커밋 단계마다 CLI 실행, audit, 테스트 import(이 단계 325개)만 확인했다.
- 커밋 순서: 9/28 세션은 이 커밋보다 `f443a1d`(세션 재개 진단과 원본 번들 보존)를 먼저 커밋했다. 이유는 "Resume introduces the shared bundle context used by the other two features"였다(9/28 기록 L770의 `prepare.py` 주석).

## 7. 이후 변경

- `e9f9757`(2026-10-06 "fix: 프로젝트별 Codex 내장 세션 재개 복구"): `runtime_state.py`가 재개할 때 `ASAN_SESSION_DIR_MODE`를 다루게 했다(현재 `runtime_state.py` 201·232행).
- `artifact_names.py`와 `artifact_name_denial`은 이 커밋 뒤로 바뀌지 않았다(`git log -S`, 2026-12-11 확인).
- 중앙 archive에는 `회원가입-페이지`, `EC-구매자-API-연결` 같은 한글 이름 폴더가 쌓여 있다. 기능이 쓰이고 있다.
- 이 동작은 지금도 유지된다.

## 8. 확인하지 못한 것

- 중앙 저장소의 이 작업 세션 산출물. `.codex/logs/sessions/`·`.claude/logs/sessions/`에는 2026-09-03·09-07·09-17(API 패턴) 세션과 오케스트레이션 현황판 기록만 있고 이 작업의 기록은 없다.
- 사용자가 이 요청을 하게 된 소비자 세션
- 이전 정규식(영문·2자 이상)을 정한 이유
- 수정 전 실패 테스트의 원래 출력
- 충돌 검사 범위(claim·모든 worktree·중앙 archive)를 사용자가 확인했는지
