# 필수 산출물 중앙 로그 미러링 (2026-08-27)

## 0. 요약

- 커밋: `827c8fb feat: 필수 산출물 중앙 로그 미러링 추가` (12개 파일, +364/-5). 커밋 본문은 없다.
- 계기: 사용자 요청(아래 rollout, 2026-08-26T15:03:32Z)
  > "그리고 필수 산출물 발생 시 현재는 프로젝트 내부에 logs 폴더 내에 반영되는데, 이를 중앙화된 시스템에서도 해당 logs 폴더에 필수 산출물이 들어가면 그대로 복사 붙여넣기 해서 중앙화 시스템에도 log가 들어가도록 해줘.
  > 즉, 프로젝트와 별개의 git에서도 로그를 따로 관리하자는 거지."
- 사용자 결정
  - 에이전트가 구현 계획을 제시했다(rollout 2026-08-26T15:07:20Z). 사용자는 "작업 진행"으로 승인했다(2026-08-27T00:46:12Z).
  - 커밋은 "작업 단위에 맞게 커밋 작업해"(2026-08-27T02:36:24Z)에 따라 둘로 나눴다. 이 커밋은 기능이고, 기존 로그 사본은 `cb41349 docs: 기존 필수 산출물 중앙 로그 이관`에 따로 담았다.
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성
- 출처 표기
  - "rollout": `~/.codex/sessions/2026/08/26/rollout-2026-08-26T19-08-24-01a03d8a-d744-75f2-9033-a8fe15717afa.jsonl`. 이 커밋을 만든 Codex 세션이다. 작업 위치는 user-ui였다. 시각은 기록 그대로 UTC(`Z`)로 적는다.
  - "세션 산출물": `logs/projects/user-ui/logic/sessions/2026-08-27-central-log-mirror/`. 같은 세션이 남긴 8종 문서의 중앙 사본이다.
  - 사용자 발언 세 개는 `~/.codex/history.jsonl`(세션 `01a03d8a…`)에도 남아 있다. 첫 요청의 history 시각은 2026-08-26T15:03:18Z로, rollout 기록보다 14초 이르다.
  - 기록에서 근거를 찾지 못한 해석은 **[추측]** 으로 표시한다.

## 1. 목적

- 소비자 프로젝트의 필수 세션 산출물 8종을 중앙 저장소 Git에도 따로 보관한다.
- 프로젝트별, 채널별로 나눠 보관한다.
- 세 호스트의 세션 종료 시점에 자동으로 복사한다.
- Git add·commit과 소비자 sync는 자동화하지 않는다(세션 산출물 `plan.md` "결론").

## 2. 이전 설계

`827c8fb^` 기준이다.

- 산출물은 소비자 프로젝트에만 있었다. Codex·OpenCode는 `.codex/logs/sessions/`, Claude는 `.claude/logs/sessions/`에 썼다.
- user-ui는 `.gitignore`의 `.codex/*` 규칙 때문에 이 산출물이 프로젝트 Git에도 추적되지 않았다(rollout 2026-08-27T02:33:04Z). 그래서 중앙 사본이 사실상 유일한 Git 이력이 된다.
- `central_is_clean()`은 중앙 저장소의 미커밋 변경이 하나라도 있으면 `sync`를 막았다. 중앙에 로그를 쌓으면 새 로그가 생길 때마다 정책 배포가 막히는 구조였다(세션 산출물 `exploration.md` "발견한 충돌과 결정").

## 3. 검토한 방안과 선택

사용자에게 둘 이상의 방안을 놓고 고르게 한 기록은 없다. 에이전트가 계획 하나를 제시했고 사용자가 승인했다. 계획 안에서 에이전트가 정한 결정과 근거는 `exploration.md`와 rollout 15:07:20Z 계획에 남아 있다.

| 결정 | 기록된 근거 |
|---|---|
| 필수 8종만 복사. transcript·이미지 제외 | "전체 대화 transcript나 이미지까지 복사하면 중앙 저장소가 빠르게 커지고 민감한 내용이 포함될 가능성이 있습니다"(rollout 15:07:20Z) |
| 원본 삭제를 중앙에 전파하지 않음 | "소스 로그 삭제를 중앙에 전파하면 아카이브 목적과 충돌한다"(`exploration.md`) |
| 자동 Git add·commit 없음 | "사용자 승인 정책과 충돌하고 병렬 세션 간 Git 잠금 위험이 생긴다"(`exploration.md`) |
| `logs/**`만 바뀐 상태는 sync 청결 판정에서 제외 | 로그가 생길 때마다 정책 배포가 막히기 때문(`exploration.md`) |
| `collect-logs` 실패는 종료 코드 1 | "Codex Stop 훅의 오류 코드 `2`는 반복 실행 의미와 충돌할 수 있으므로"(`exploration.md`) |
| 심볼릭 링크는 건너뛰거나 거부 | 허용 경로 밖 파일이 복사될 수 있기 때문(`exploration.md`) |
| Codex·OpenCode는 같은 `logic` 채널 | 두 호스트가 같은 `.codex/logs/sessions/` 원본을 쓰기 때문(`implementation-log.md`) |

계획에는 "향후 필요하면 중앙 로그 전용 브랜치나 보관 기간 정책을 추가할 수 있지만, 현재는 도입하지 않습니다"라는 언급도 있다(rollout 15:07:20Z).

## 4. 변경 내용

### 4.1 수집기 — `lib/agent_policy/log_mirror.py`(신규)

- `REQUIRED_ARTIFACTS`: `plan.md`, `exploration.md`, `implementation-log.md`, `grill-me-review.md`, `review-log.md`, `evaluation-log.md`, `final-summary.md`, `portfolio-log.md`
- `CHANNEL_SOURCES`: `logic` → `.codex/logs/sessions`, `claude` → `.claude/logs/sessions`
- `collect_project_logs(project, channel, logs_root=None)`
  - 원본 디렉터리가 없으면 오류 없이 `source_missing=True`를 돌려준다.
  - 원본 루트가 심볼릭 링크이거나 디렉터리가 아니면 `PolicyError`를 낸다.
  - 세션 디렉터리 바로 아래의 8종 일반 파일만 읽는다. 세션·파일 심볼릭 링크는 건너뛴다.
  - 대상은 `logs/projects/{project}/{channel}/sessions/{session}/{파일}`이다. 내용이 byte 단위로 같으면 건너뛴다. 다르면 `atomic_write`로 바꾼다. 대상이 심볼릭 링크면 거부한다.
  - 원본에서 지워진 파일은 중앙에서 지우지 않는다.
  - `OSError`·`ValueError`는 `PolicyError`로 바꿔 프로젝트·채널과 함께 보고한다.

### 4.2 CLI — `lib/agent_policy/cli.py`

- `collect-logs --project {all|user-ui|admin-ui} --channel {all|logic|claude} [--quiet]`를 추가했다.
- 정상이면 프로젝트·채널별로 `ok`/`source-missing`, `copied`, `unchanged`를 출력한다.
- `PolicyError`의 종료 코드는 `collect-logs`만 1이고 나머지 명령은 기존대로 2다.

### 4.3 호스트 연결

- `lib/agent_policy/core.py`
  - `log_collection_command()`: `python3 "<중앙>/bin/agent-policy" collect-logs --project <id> --channel <channel> --quiet`
  - Codex `hooks.json`: `Stop` 맨 앞에 `logic` 채널 수집을 등록했다(timeout 30). 기존 Codex Stop에는 문서 완성도 검사 훅이 있었다. 수집 훅은 이와 따로 등록했다. 검사가 종료를 막아도 다음 Stop에서 변경분만 다시 복사되므로 멱등하다(rollout 2026-08-27T00:51:51Z).
  - Claude `settings.json`: `Stop`에 `claude` 채널 수집을 등록했다(timeout 30).
- `adapters/opencode/files/.opencode/plugins/agent-policy.js`: `session.idle` 이벤트에서 `logic` 채널을 수집한다. 실패하면 "중앙 필수 산출물 로그 수집 실패: …"를 stderr에 쓴다. `{{CENTRAL_ROOT}}`, `{{PROJECT_ID}}` 상수를 추가했다.

### 4.4 sync 청결 판정 — `lib/agent_policy/core.py`

- `central_is_clean()`: `git status` 항목이 모두 `logs` 또는 `logs/` 아래일 때만 깨끗하다고 본다(`central_status_entry_is_log_only`).
- rename은 양쪽 경로가 모두 `logs/` 아래여야 한다. `policy/old.md -> logs/old.md`는 깨끗하지 않다.
- 오류 문구를 "중앙 저장소"에서 "중앙 정책 소스"로 바꿨다.

### 4.5 문서

- `AGENTS.md`: 산출물 아카이브 위치를 적었다. 로그 원본은 소비자에 두고 중앙은 추가·변경만 반영하는 사본이라고 적었다. 중앙 로그를 자동 삭제하거나 add·commit하지 않는다고 적었다.
- `README.md`: `collect-logs` 사용법과 "중앙 로그 운영" 절을 추가했다.
- `logs/README.md`(신규): 디렉터리 구조와 복사 규칙을 적었다.
- `policy/common/AGENTS.template.md`: "중앙 로그 미러링" 절을 추가했다. 실패 시 사용자에게 알리고 다음 종료 때 재시도한다고 적었다.
- `adapters/claude/CLAUDE.template.md`: Claude Stop 훅의 복사 위치를 한 줄 추가했다.

## 5. 회귀 테스트

| 테스트 | 고정하는 것 |
|---|---|
| `test_log_mirror.py::test_only_required_regular_files_are_copied_byte_for_byte` | 8종 일반 파일만 byte 그대로 복사. `transcript.md`와 심볼릭 링크는 제외 |
| `test_log_mirror.py::test_collection_is_incremental_and_never_deletes_central_copy` | 재실행 시 `copied=()`·`unchanged=1`, 원본 변경 시 갱신, 원본 삭제 시 중앙 유지 |
| `test_log_mirror.py::test_missing_source_is_nonfatal_and_channels_are_separated` | 원본 없음은 오류가 아님. `claude` 채널 수집이 `logic` 경로를 만들지 않음 |
| `test_sync.py::test_central_clean_check_ignores_only_central_logs` | `logs/` 아래 미추적 파일만 있으면 clean. 정책 파일 변경과 `policy → logs` rename은 clean이 아님 |
| `test_rendering.py` 보강 | Codex·Claude 설정에 `Stop`과 채널별 `collect-logs` 명령. OpenCode plugin에 `session.idle`, `"collect-logs"`, `PROJECT_ID` 치환 |

결함 수정 커밋이 아니라서 "수정 전 실패" 기록은 없다.

## 6. 검증 결과

세션 산출물 `implementation-log.md`·`review-log.md`와 rollout 보고에 적힌 결과다.

- `python3 -B -m unittest discover -s tests -v`: 30개 PASS
- `bin/agent-policy audit`: user-ui·admin-ui 각 128 managed files PASS
- `node --check` plugin 구문 검사와 OpenCode 1.18.19 smoke PASS. `collect-logs --help` 확인
- 최초 수집 567개: user-ui logic 332, user-ui claude 31, admin-ui logic 187, admin-ui claude 17. 바로 다시 실행하면 `copied=0`, `unchanged=567`(rollout 2026-08-27T01:32:39Z)
- 함께 만든 `cb41349`에는 575개가 들어갔다. 커밋 직전에 다른 user-ui 세션(`2026-08-27-dev-port-2000`)의 산출물 8개가 추가로 수집됐기 때문이다(rollout 2026-08-27T03:24:25Z).
- 10개 파일에 "EOF에 빈 줄이 하나 더 있음" 경고가 있었다. 원본 byte를 그대로 보존하려고 중앙본을 고치지 않았다(rollout 2026-08-27T03:02:50Z).
- 소비자 sync는 실행하지 않았다. 자동 수집 훅은 sync 후 새 세션부터 동작한다고 기록했다.

## 7. 이후 변경

- `cf2c1c6`(2026-09-03 "호스트 중립 정책과 브랜치 계약 V3 통합")
  - 채널이 호스트 이름(`codex`, `claude`, `opencode`, `unknown`)으로 바뀌었다.
  - `logic`은 "2026-09-02 이전 수동 수집 명령과 중앙 archive를 위한 호환 alias"로만 남았다(현재 `log_mirror.py` 주석).
  - 수집 대상은 공통 runtime 계약의 `artifacts.required`와 `handoff.md`로 바뀌었다. 세션의 `unknown/` 디렉터리도 수집한다.
  - 그래서 지금 `logs/projects/*/`에는 `logic/`(이전 사본)과 `codex/`·`claude/`가 함께 있다.
- `80b8000`(2026-09-08 "중앙 정책을 inject 전용 구조로 전환"): `sync`와 `central_is_clean()`, `central_status_entry_is_log_only()`가 삭제됐다. 4.4의 청결 판정은 더 이상 없다. 현재 `CLAUDE.md`는 "`logs/**`는 정책 source digest에서 제외한다"고 적는다.
- `e60ade9`(2026-09-09): `collect_project_logs()`가 `session_sources`를 받게 됐다. 호스트 훅 등록은 `adapters/{codex,claude}/events.json`의 `collect-logs` 항목으로 옮겨졌다.
- `3184d3b`(2026-09-10): 선택 산출물까지 수집하도록 `COLLECTED_ARTIFACTS`를 추가했다.
- `7408f15`(2026-10-09), `84405d9`(2026-10-10): 작업 ID별 `tasks/` 디렉터리도 수집한다.
- 현재 상태(2026-12-11 확인)
  - `collect-logs` CLI와 Stop/`session.idle` 자동 수집은 남아 있다. 보호 Git 실행기(`policy/guards/git_operations.py`)와 `branch_workflow.py`도 이 명령을 부른다.
  - "자동 삭제하지 않음, 자동 add·commit하지 않음"은 지금도 `CLAUDE.md` 규칙이다.
  - 이 커밋의 `test_log_mirror.py` 세 테스트는 그대로 남아 있다. 채널 관련 테스트가 더 붙었다.

## 8. 확인하지 못한 것

- 대상 산출물을 8종으로 정한 것은 당시 정책의 필수 산출물 목록을 따른 것이다. 별도로 고려한 다른 범위는 기록에 없다.
- Stop 훅 timeout 30초의 근거. 기록에 없다.
- 소비자 프로젝트에 이 버전이 언제 sync돼 자동 수집이 실제로 동작하기 시작했는지는 확인하지 않았다.
- **[추측]** 채널을 호스트가 아닌 `logic`/`claude`로 나눈 것은 당시의 호스트별 고정 역할(기능 로직 세션 대 Claude UI 세션)을 그대로 따른 결과로 보인다. 이 구분은 `cf2c1c6`의 호스트 중립화로 바뀌었다.
