# OpenCode inject 시작 지연과 터미널 출력 수정 (2026-09-04)

## 0. 요약

- 커밋: `a978763 fix: OpenCode inject 런타임과 알림 안정화` (4개 파일, +113/-7). 커밋 본문은 없다.
- 계기: OpenCode로 inject 세션을 시작하면 화면이 뜨지 않았다. 사용자 보고(2026-09-04T01:35:34Z): "bin/agent-policy start --project user-ui --host opencode --mode inject --role logic (--responsibility owner)를 하면 실행이 안되고 무한 로딩 되는 거 같아. codex는 정상적으로 바로 실행되는데 host가 opencode일 떄 문제가 발생하는 거 같아. 확인해봐."
- 사용자 결정
  - 다른 에이전트의 진단을 전달하며(03:02:46Z): "다른 에이전트에서는 이게 원인이라는데 확인 한 번 해봐"
  - 재검증 결과와 계획을 본 뒤(03:12:32Z): "수정해"
  - 커밋 지시(R2 07:32:53Z): "일단 커밋 하고 main으로 merge 한 다음에 …"
  - 출처: `~/.codex/sessions/2026/09/04/rollout-2026-09-04T09-49-33-01a069e4-6de9-7ef2-90d4-17db7d862e02.jsonl`(이하 R1), 커밋은 `~/.codex/sessions/2026/09/04/rollout-2026-09-04T16-11-52-01a06b42-756d-71d3-9bac-844a146a3575.jsonl`(이하 R2). 시각은 기록의 UTC 값이다.
- 이 커밋의 `tests/test_rendering.py`에는 [요청 명확성 게이트](request-clarity-gate-2026-09-04.md)의 테스트도 함께 들어 있다. 파일 단위로 커밋을 나눈 결과다.
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성

## 1. 발생한 문제

- `start --host opencode --mode inject`로 시작하면 빈 화면에서 오래 멈췄다.
- OpenCode 로그는 `loading path=<bundle>/opencode.jsonc` 뒤에 멈췄다. 설정 로드 뒤 `init`까지 약 92초가 걸린 실행과 `NpmInstallFailedError`가 남은 실행이 있었다(R1 01:46:03Z, 02:01:35Z).
- 같은 진단 중 두 문제가 더 보였다.
  - 플러그인이 `process.stderr.write`로 TUI 화면에 직접 글을 썼다.
  - 같은 스킬이 두 경로에서 발견돼 `duplicate skill name` 경고가 났다. 정상 inject 실행에서 14건이었다(R1 03:11:59Z).

## 2. 원인

R1의 진단 결과(02:01:35Z, 03:11:59Z)를 정리한다.

1. **의존성 캐시 삭제와 재설치 반복(주원인)**
   - launcher는 번들의 `opencode-home`을 `OPENCODE_CONFIG_DIR`로 준다.
   - OpenCode 1.18.27은 이 디렉터리에 `@opencode-ai/plugin`, `package.json`, lockfile, `node_modules`를 자동 설치한다. 외부 플러그인을 import하기 전에 설치 완료를 기다린다. 에이전트는 OpenCode v1.18.27의 `config.ts`, `plugin/index.ts` 소스를 근거로 들었다.
   - 그런데 `_bundle_is_valid`는 manifest에 없는 파일이나 symlink가 하나라도 있으면 번들을 손상으로 본다.
   - 그래서 다음 `start`가 번들을 통째로 교체하며 설치된 의존성을 지웠다. 매 실행이 cold install이 됐다.
   - 확인: `start --print-only` 한 번 뒤 `.gitignore`, `package.json`, `package-lock.json`, `node_modules/`가 사라지고 `opencode.json`만 남았다.
2. **`stderr.write`는 단독 원인이 아님**
   - 다른 에이전트는 시작 시 `process.stderr.write` 두 줄이 원인이라고 보고했다(03:02:46Z 사용자 전달).
   - 재검증(03:11:59Z): 그 A/B 실험은 cold/warm 캐시 상태가 섞였다. `stderr` 두 줄을 지운 플러그인도 cold 상태에서 약 5분 멈췄다. 원본 플러그인도 warm 상태에서는 정상 렌더링됐다.
   - 다만 `stderr.write`가 TUI 화면을 일시적으로 침범하는 것은 확인됐다.
3. **중복 스킬**: OpenCode가 번들 스킬 외에 소비자 저장소의 `.agents/skills`도 자동 검색했다.

## 3. 검토한 방안과 선택

| 방안 | 판단 | 출처 |
|---|---|---|
| `--pure`로 실행 | 중앙 guard 플러그인까지 꺼지므로 해결책이 아님 | R1 02:01:35Z |
| `OPENCODE_FAST_BOOT=1` | guard 준비 전에 UI가 열릴 수 있어 적용하지 않음 | R1 02:01:35Z |
| `stderr.write`만 제거(다른 에이전트 제안) | 다음 cold start에서 다시 멈출 수 있어 불완전 | R1 03:11:59Z |
| **캐시 허용 목록 + 구조화 알림 + 외부 스킬 차단 (채택)** | 같은 정책 digest에서 반복 설치가 사라짐 | R1 03:11:59Z, 사용자 "수정해" 03:12:32Z |
| 불변 정책 번들과 쓰기 가능한 OpenCode runtime home 분리 | 완전한 cold start 제거가 필요할 때의 장기안으로만 언급. 채택하지 않음 | R1 02:01:35Z |

알림 방식(03:15:12Z): 시작 단계 진단은 서버 로그로 남기고, 사용자가 조치해야 하는 오류는 TUI toast로 보인다.

## 4. 변경 내용

### `lib/agent_policy/injection.py`

- `OPENCODE_RUNTIME_FILES`: `opencode-home/` 아래 `.gitignore`, `bun.lock`, `package-lock.json`, `package.json`
- `OPENCODE_NODE_MODULES`: `opencode-home/node_modules`
- `_bundle_is_valid`: 위 파일과 `node_modules/` 아래 경로는 symlink 검사보다 먼저 건너뛴다. 그래서 `node_modules/.bin`의 symlink도 번들을 무효로 만들지 않는다. 그 밖의 예상 밖 파일은 지금처럼 번들을 무효로 만든다.
- `prepare_injection`: OpenCode 환경에 `OPENCODE_DISABLE_EXTERNAL_SKILLS=1`을 더했다. 소비자 `.agents/skills` 자동 검색을 끈다.

### `adapters/opencode/files/.opencode/plugins/agent-policy.js`

- 플러그인이 `client`를 받는다.
- `logDiagnostic`: `client.app.log`로 `service: "agent-policy"` 로그를 남긴다. 실패는 무시한다.
- `showNotification`: 로그를 남긴 뒤 `client.tui.showToast`를 시도한다. TUI가 없으면 toast 실패를 무시한다.
- 출력 위치 변경

| 상황 | 이전 | 이후 |
|---|---|---|
| 시작 시 `session-start` stdout | `process.stderr.write` | warn 로그만 |
| 시작 시 `session-start` stderr | `process.stderr.write` | error 로그만 |
| 산출물 차단 판정 | `process.stderr.write` | warning toast "산출물 확인 필요" |
| 판정 결과 해석 실패 | `process.stderr.write` | error toast "산출물 판정 오류" |
| 중앙 로그 수집 실패 | `process.stderr.write` | error toast "중앙 필수 산출물 로그 수집 실패" |

## 5. 회귀 테스트

| 테스트 | 고정하는 것 |
|---|---|
| `test_injection.py`의 기존 OpenCode 실행 테스트 | `OPENCODE_DISABLE_EXTERNAL_SKILLS=1`이 환경에 있음 |
| `test_injection.py::test_opencode_runtime_dependencies_do_not_invalidate_bundle` | `.gitignore`·`package.json`·`package-lock.json`·`node_modules`(파일과 `.bin` symlink)가 있어도 같은 번들을 재사용하고 파일이 남음. `unexpected.txt`가 생기면 번들을 복구하며 의존성도 지워짐 |
| `test_rendering.py`의 OpenCode 렌더 테스트 | 렌더된 플러그인에 `client.app`, `client.tui.showToast`가 있고 `process.stderr.write`가 없음 |

- `bun.lock`은 허용 목록에 있지만 테스트하지 않는다.
- 수정 전 실패를 확인한 기록은 찾지 못했다. R1 03:16:49Z에는 테스트로 확인할 세 가지만 적혀 있다.

## 6. 검증 결과

모두 R1 기록이다.

- 03:17:35Z: 대상 테스트 32개와 JavaScript 구문 검사 통과
- 03:19:08Z: 전체 테스트 101개 통과
- 05:12:45Z 최종 보고
  - `bin/agent-policy audit` 전체 PASS
  - 실제 OpenCode 최초 cold start: 약 2분 22초 뒤 정상 `init`
  - `start --print-only` 재실행 뒤 캐시 파일 inode가 같음(캐시 보존)
  - 같은 캐시로 두 번째 부팅: 설정 로드부터 `init`까지 약 8.5초
  - 실제 TUI에서 스플래시, 입력창, 에이전트·모델, MCP, 상태바 렌더링 확인
  - duplicate skill 경고 없음
  - 소비자 `sync`는 실행하지 않음
- 남은 한계(R1 03:11:59Z): 정책 digest가 바뀐 뒤 첫 실행은 다시 cold install이 될 수 있다.

## 7. 이후 변경

- 현재(2026-12-11) `lib/agent_policy/injection.py`에 `OPENCODE_RUNTIME_FILES`·`OPENCODE_NODE_MODULES`와 번들 검사 예외, `OPENCODE_DISABLE_EXTERNAL_SKILLS=1`이 그대로 있다.
- 플러그인은 지금도 `logDiagnostic`·`showNotification`을 쓴다. 이후 커밋(`855fb80`, `e60ade9`, `42a43ef`, `f8f1c2f`)이 플러그인을 고쳤고 같은 알림 함수를 다른 안내에도 쓴다(예: "작업 계열 안내").
- 테스트 세 개 모두 현재 `tests/test_injection.py`, `tests/test_rendering.py`에 남아 있다.
- 2.1의 장기안(불변 번들과 runtime home 분리)을 구현한 커밋은 이번 조사에서 확인하지 않았다.

## 8. 확인하지 못한 것

- `bun.lock`을 허용 목록에 넣은 근거. **[추측]** OpenCode가 bun으로 설치할 때 생기는 lockfile을 미리 넣은 것으로 보인다.
- OpenCode 1.18.27 이후 버전에서도 같은 설치 대기 동작이 있는지.
- 수정 전 테스트가 실패했는지.
