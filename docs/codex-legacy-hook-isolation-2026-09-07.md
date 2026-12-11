# Codex inject 세션의 소비자 레거시 훅 비활성화 (2026-09-07)

## 0. 요약

- 커밋: `1054b22 fix: Codex inject 소비자 레거시 훅 격리` (3개 파일, +216/-1). 커밋 본문은 없다.
- 계기: user-ui의 Codex inject 세션에서 소비자 저장소에 남은 구형 `.codex/hooks`가 중앙 guard와 함께 실행돼 정상적인 소스 수정을 막았다. 사용자가 전달한 요청(2026-09-07T07:45:34Z): "user-ui의 Codex inject 세션에서 소비자 legacy .codex/hooks가 함께 실행되어 정상적인 worktree 소스 수정을 차단한다. 중앙 guard를 유지하면서 legacy hook 등록을 정리하고, 실제 수정 대상 worktree와 V3 계약을 검사하도록 최소 변경을 준비해줘. 기존 primary checkout과 citizen-discussion-api worktree 모두 확인하고, 배포 전에 diff를 제시해줘."
- 사용자 결정
  - 1차 계획(sync 수정 포함)을 본 뒤 질문(08:09:27Z): "근데 난 inject 방식으로 시작했는데 왜 sync 관련 문제가 발생한거야?"
  - 범위를 inject 경로로 좁힌 2차 계획 뒤(08:15:00Z): "수정해"
  - 커밋 지시(13:37:51Z): "main으로 merge하고, …"
  - 출처: `~/.codex/sessions/2026/09/04/rollout-2026-09-04T16-11-52-01a06b42-756d-71d3-9bac-844a146a3575.jsonl`(이하 R2). 시각은 기록의 UTC 값이다.
- 이 방식은 하루 뒤 `80b8000`에서 제거되고 "소비자 정책이 남아 있으면 시작 거부"로 바뀌었다(7절).
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성

## 1. 발생한 문제

- user-ui 세션이 primary checkout에서 시작된 뒤, 절대 경로로 `citizen-discussion-api` worktree 파일을 수정했다(R2 08:01:13Z).
- primary에 남은 구형 hook이 `apply_patch` 본문 전체를 shell 명령처럼 분석했다. TypeScript의 `=> {`를 `>` 리다이렉션으로 오인해 막았다.
- 중앙 guard는 패치의 `*** Update File:` 같은 헤더만 읽고, 실제 대상 worktree의 Git root·branch·V3 scope를 검사하도록 이미 구현돼 있었다(같은 메시지).
- 같은 날 admin-ui에서도 비슷한 보고가 있었다(사용자 전달, 13:37:51Z): 프로젝트의 구형 검사기 `.codex/hooks/branch_guard.py:170`이 "승인 요청 식별자가 분기 계약과 일치하지 않습니다"로 거부했다. 이 세션은 수정 전 번들(`codex-logic-999b…`)을 쓰고 있었다(13:39:33Z 확인).

## 2. 원인과 이전 설계

### 2.1 이전 설계

- V3 작업(2026-09-03)은 이미 이 위험을 알고 있었다. `.codex/logs/sessions/2026-09-03-host-neutral-branch-v3/exploration.md` 133~136행(커밋 `cf2c1c6`, `241f971`):
  - "Codex는 matching hook을 모두 실행하므로 legacy deny는 계속 유효하다."
  - 해법: legacy 기능을 공통 구현에 포함하고, "legacy hook 파일과 이벤트 등록을 제거해 공통 구현만 실행한다."
- 같은 세션의 `evaluation-log.md` 4.4절은 소비자 쪽 legacy 퇴역을 별도 retire 승인 항목으로 남겼다. "중앙 source에서 legacy 등록은 제거했어도 소비자 파일은 별도 retire 없이는 남는다."
- inject launcher는 Codex용 `CODEX_HOME`을 따로 만들고 프로젝트 경로를 `trust_level="untrusted"`로 덮어썼다. 이것으로 소비자 hook이 로드되지 않을 것으로 봤다(R2 07:46:53Z).

### 2.2 원인

R2 08:11:29Z~08:13:45Z의 확인 결과다.

1. Codex는 여러 설정 출처의 hook을 합쳐 모두 실행한다. 에이전트는 OpenAI 공식 Hooks·Config 문서를 근거로 들었다.
2. `CODEX_HOME` 교체는 사용자 설정 경로만 격리한다. 세션 cwd의 `.codex` 탐색은 막지 못한다.
3. inject 조건으로 `codex doctor`를 돌리자, `untrusted` override가 있어도 Codex 0.153.2가 primary의 `codex_hooks`, `.codex/agents/*.toml`, 이미 승인된 project hook 상태를 계속 읽었다.
4. 사용자 전역 설정에 상위 경로가 `trusted`로 등록돼 있었고, primary legacy hook의 승인 해시도 남아 있었다.
5. primary checkout에는 `.gitignore`로 숨겨진 legacy `hooks.json`과 Python hook이 남아 있었다. `citizen-discussion-api` worktree에는 등록 파일이 없었다(07:52:48Z).

sync는 실행되지 않았고 원인도 아니었다(08:13:45Z). 1차 계획이 sync를 함께 다룬 것은 "영구 정리 수단"까지 묶어 설명했기 때문이라고 에이전트가 정정했다.

## 3. 검토한 방안과 선택

| 단계 | 내용 | 결과 |
|---|---|---|
| 1차 계획 (08:01:13Z) | `core.py`의 기본 sync가 legacy 파일을 보존한 채 관리 파일 배포를 허용하고, `--retire-legacy`일 때만 삭제. 승인된 sync로 primary의 `.codex/hooks.json`을 중앙 등록으로 교체 | 사용자가 "inject로 시작했는데 왜 sync 문제냐"고 물음(08:09:27Z) |
| 2차 계획 (08:13:45Z, 채택) | sync 변경은 제외. inject 시작 시 소비자 `.codex/hooks.json`의 handler를 세션 한정 `enabled=false`로 끔. 중앙 guard는 유지. 회귀 테스트 추가. deprecated `codex_hooks` 경고 제거는 소비자 배포 문제로 분리 | "수정해"(08:15:00Z) |

## 4. 변경 내용

### `lib/agent_policy/injection.py`

- `_codex_hook_event_key(event_name)`: `SessionStart` → `session_start`처럼 CamelCase를 snake_case로 바꾼다.
- `_consumer_hook_disable_overrides(project)`
  - `project.path/.codex/hooks.json`을 읽는다. 없거나 JSON이 깨졌으면 아무것도 하지 않는다.
  - 이벤트·그룹·handler마다 `hooks.state."<hooks.json 절대 경로>:<이벤트>:<그룹 번호>:<handler 번호>".enabled=false` override를 만든다.
- `_prepare_codex_home`: `untrusted` override 뒤에 위 override들을 붙인다.
- 중앙 `CODEX_HOME/hooks.json`의 guard 등록은 건드리지 않는다.
- `start --worktree`로 시작하면 `project.path`가 선택한 worktree다. 그래서 그 worktree의 `hooks.json`을 기준으로 계산한다.
- 소비자 파일과 sync 동작은 바꾸지 않았다.

## 5. 회귀 테스트

| 테스트 | 고정하는 것 |
|---|---|
| `test_injection.py::test_codex_disables_consumer_hooks_but_keeps_central_guard` | 소비자 `hooks.json`의 SessionStart·PreToolUse 2개·Stop handler 4개가 모두 `enabled=false`가 됨. 중앙 `hooks.json`에 `managed_policy_guard.py`가 있고, 중앙 hook을 끄는 override는 없음 |
| `test_injection.py::test_start_worktree_must_match_repository_and_branch` (보강) | worktree로 Codex를 준비하면 `ASAN_AGENT_POLICY_PROJECT_PATH`와 `untrusted` override 경로가 그 worktree임 |
| `test_guard.py::test_codex_apply_patch_uses_absolute_v3_worktree_without_shell_parsing` | 렌더된 중앙 guard에서, primary cwd로 절대 경로 worktree에 `=> {`가 든 파일을 `apply_patch`로 추가. scope 안이면 허용, scope 밖이면 "승인된 작업 범위 밖"으로 거부. 이를 위해 `configure_v3_branch`에 `worktree` 인자를 더함 |

- 첫 전체 실행에서 새 테스트 하나가 실패했다. macOS가 `/var`와 `/private/var`를 다르게 표현한 차이였다. launcher가 받은 절대 경로 문자열을 그대로 쓰는 규칙에 맞춰 기대값을 고쳤다(R2 08:23:50Z).
- 수정 전 구현에서 테스트가 실패하는지 확인한 기록은 찾지 못했다.
- 이 테스트들은 생성된 명령 인자만 확인했다. 실제 Codex 세션에서 소비자 hook이 실행되지 않는지는 검사하지 않았다. 에이전트도 나중에 이 점을 인정했다(R2 14:35:53Z): "앞선 테스트는 '생성된 inject 명령에 중앙 hook이 들어 있는가'와 Codex legacy handler 몇 개만 확인했지, … 세 호스트가 그것을 전혀 로드하지 않는가를 검증하지 않았습니다."

## 6. 검증 결과

- R2 08:19:17Z~08:19:53Z
  - 새 테스트 3개 통과
  - `codex --enable hooks --config 'hooks.state."…:pre_tool_use:0:0".enabled=false' doctor --json`: `config.load` 결과가 "config loaded"(status warning, overallStatus fail). 설정 문법은 받아들였다. hook이 실제로 꺼졌는지는 이 결과로 알 수 없다.
  - primary로 `--print-only`: session_start·pre_tool_use·stop 세 override가 명령에 들어감
  - `citizen-discussion-api` worktree로 `--print-only`: cwd와 `untrusted` 경로가 worktree. 그 worktree에는 hook 등록이 없어 override가 없음
- R2 08:29:45Z: 전체 테스트 113개 통과, 중앙·admin-ui·user-ui audit PASS, `git diff --check` PASS. 소비자 sync는 실행하지 않음
- R2 13:39:33Z: admin-ui 번들을 다시 만들자(`codex-logic-5ea9…`) legacy SessionStart·PreToolUse·Stop 비활성화 인자가 모두 들어감

## 7. 이후 변경

- 커밋 직후 사용자가 같은 문제를 다시 보고했다(R2 14:23:15Z): "inject 방식으로 세션을 실행하면 모든 hook이나 내용들은 중앙 정책을 사용하도록 하라고. 근데 왜 도대체 로컬에 있는(sync처럼) 자기가 가지고 있는 hook을 실행하고 있냐고". 같은 메시지에서 sync 동작을 아예 없애라고 지시했다.
- 에이전트 답변
  - 14:23:30Z: "Codex의 `.codex/hooks.json`만 개별 비활성화했고, inject의 핵심 계약인 '소비자 정책·hook을 전부 배제하고 중앙 번들만 사용'을 세 호스트 공통으로 완성하지 못했습니다."
  - 14:31:33Z: "개별 handler를 끄는 방식은 누락 가능성이 있고, inject 전용 실행 환경에서 소비자 설정 자체를 탐색하지 못하게 해야 합니다."
- `80b8000` (2026-09-08, refactor: 중앙 정책을 inject 전용 구조로 전환)
  - `_codex_hook_event_key`, `_consumer_hook_disable_overrides`와 이 커밋의 `test_codex_disables_consumer_hooks_but_keeps_central_guard`를 지웠다.
  - 대신 `consumer_policy_sources`로 소비자 정책·프롬프트·hook 잔존물을 찾고, 남아 있으면 시작을 거부한다. 메시지는 "inject 세션은 소비자 저장소의 정책·프롬프트·훅을 함께 로드하지 않습니다."(현재 `lib/agent_policy/cli.py` 372행)
  - 새 테스트: `test_start_rejects_stale_consumer_policy_for_every_host`, `test_codex_command_has_no_consumer_hook_disable_workaround` 등
- 현재(2026-12-11): 이 커밋의 handler 비활성화 동작은 없다. `test_guard.py::test_codex_apply_patch_uses_absolute_v3_worktree_without_shell_parsing`은 남아 있다.

## 8. 확인하지 못한 것

- `hooks.state` 키 형식(`<경로>:<이벤트>:<그룹>:<handler>`)의 근거. **[추측]** 2.2의 전역 설정에 남은 hook 승인 항목 형식을 보고 만든 것으로 보인다. 기록에는 "전역 `config.toml`에 primary legacy hook의 승인 해시도 남아 있었다"(08:13:45Z)는 문장만 있다.
- 이 override로 실제 Codex 세션에서 legacy hook이 실행되지 않았는지. 실제 세션 확인 기록이 없다.
- Claude·OpenCode에서 같은 혼입이 있었는지는 이 커밋 범위 밖이었다.
