# 누락된 Codex harness state 원본 추적 (2026-09-03)

## 0. 요약

- 커밋: `07ae20e fix: 누락된 Codex harness state 원본 추적` (1개 파일, +4)
- 계기(커밋 본문): `adapters/codex/files/.codex/harness/state/README.md`가 중앙 `.gitignore`의 `state/` 패턴에 걸려 한 번도 커밋되지 않았다. 렌더 결과에는 이 파일이 들어가므로, 새로 clone한 저장소에서는 managed 파일이 183개가 아니라 182개가 된다. 그러면 manifest와 audit 결과가 조용히 달라진다.
- 사용자 결정: 확인한 기록 없음
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성
- 기록에서 근거를 찾지 못한 해석은 **[추측]** 으로 표시한다.

## 1. 발생한 문제

- 중앙 작업 트리에는 `adapters/codex/files/.codex/harness/state/README.md`가 있었다. 렌더러는 이 파일을 소비자의 `.codex/harness/state/README.md`로 내보냈다.
- 이 파일은 Git에 없었다. 같은 커밋을 새로 받은 곳에서는 렌더 결과가 한 개 적었다.
- 작성 시점에 다시 확인했다. 커밋 직전 `6c9ed1e`와 이 커밋 `07ae20e`를 `git archive`로 깨끗하게 풀어 `render_project()`를 실행했다.

  | 커밋 | user-ui | admin-ui | `.codex/harness/state/README.md` 포함 |
  |---|---:|---:|---|
  | `6c9ed1e` | 182 | 182 | 없음 |
  | `07ae20e` | 183 | 183 | 있음 |

- 당시 작업 트리에서는 파일이 디스크에 있어 183개로 보였다. 그래서 로컬 검증으로는 문제가 드러나지 않았다. 근거는 다음 두 곳이다.
  - 같은 날 Codex 세션의 audit 보고: "admin-ui PASS — 183 managed files", "user-ui PASS — 183 managed files"(`~/.codex/sessions/2026/09/01/rollout-2026-09-01T17-14-09-01a05c08-64ec-7d30-9e70-777d114548a7.jsonl`, 2026-09-03T06:09:58Z)
  - 중앙 저장소의 V3 세션 산출물(`.codex/logs/sessions/2026-09-03-host-neutral-branch-v3/`, `cf2c1c6`·`241f971`에서 커밋): `final-summary.md`·`review-log.md`·`implementation-log.md`에 모두 "183 managed files" PASS가 적혀 있다. 182개 문제는 언급하지 않는다.

## 2. 원인

- `.gitignore` 변경 이력
  - `1fc8070`(2026-08-26): `state/` 규칙이 없었다.
  - `cf2c1c6`(2026-09-03 15:09): `build/`, `state/`를 추가했다. 앞에 `/`가 없어 모든 깊이의 `state/` 디렉터리를 무시했다. 그래서 `adapters/codex/files/.codex/harness/state/`도 무시됐다.
  - `b7b4082`(2026-09-03 16:50): `/build/`, `/state/`로 저장소 루트에 고정했다. 커밋 본문은 "아카이브 하위의 동명 디렉터리가 함께 무시되지 않도록 했다"이다.
- 원본 파일의 이력
  - `1fc8070`과 `3a291fc` 트리에는 `adapters/codex/files/.codex/harness/` 아래 다른 문서 5개만 있었고 `state/README.md`는 없었다.
  - V1 때 이 파일은 소비자의 legacy 파일로 감사됐다. 2026-08-31 Codex 세션의 `diff` 출력에 `L .codex/harness/state/README.md (sha256-ok)`가 있다(`~/.codex/sessions/2026/08/31/rollout-2026-08-31T10-32-49-01a05572-9d51-7d60-83ea-31b1dc038d86.jsonl`, 2026-08-31T01:34:07Z).
  - 2026-09-02T13:59Z에는 중앙의 `find policy/common adapters` 결과에 이 원본이 있었다(위 2026-09-01 rollout).
  - `cf2c1c6`은 다른 `.codex/harness/*.md` 5개를 지웠지만 이 파일은 커밋하지 않았다.
- **[추측]** 이 원본은 `cf2c1c6` 작업 중에 디스크에 만들어졌다. 같은 커밋에서 추가된 `state/` 규칙에 걸려 stage되지 않은 것으로 보인다. `b7b4082`가 규칙을 루트로 고정하자 이 파일이 미추적 파일로 드러났고, 6분 뒤 이 커밋에서 추가됐다. 발견 경위를 적은 기록은 커밋 본문 말고는 찾지 못했다.

## 3. 검토한 방안과 선택

방안을 비교한 기록은 없다.

## 4. 변경 내용

- `adapters/codex/files/.codex/harness/state/README.md`를 Git에 추가했다. 내용(4줄)은 다음 한 문단이다. 런타임 마커는 프로젝트 밖 `$TMPDIR/codex-harness-state-v2/<root-hash>/`에 저장한다. 이 디렉터리는 상태 계약 설명용이며 런타임 상태를 담지 않는다.
- `.gitignore`는 이 커밋에서 바꾸지 않았다. 루트 고정은 직전 `b7b4082`에서 이미 했다.
- 커밋 당시 branch는 `task/host-neutral-policy-branch-v3`였다(2026-09-01 rollout, 2026-09-03T09:36:43Z의 `git log` 출력).

## 5. 회귀 테스트

이 커밋에는 테스트가 없다. "렌더 원본이 모두 Git에 추적되는지" 또는 "깨끗한 clone의 managed 파일 수"를 고정하는 테스트도 현재 `tests/`에서 찾지 못했다.

## 6. 검증 결과

커밋 본문과 트레일러 외에 이 커밋의 검증 기록은 찾지 못했다. 1절 표는 이 문서를 쓰면서 확인한 결과다.

## 7. 이후 변경

- 파일은 지금도 `adapters/codex/files/.codex/harness/state/README.md`에 있다. 이 커밋 뒤로 바뀐 적이 없다(`git log -- <path>`에 `07ae20e`만 있음).
- `.gitignore`는 지금도 `/build/`, `/state/`로 루트 고정 상태다. 같은 원인은 다시 생기지 않는다. 단, 다른 무시 규칙에 걸린 렌더 원본을 잡는 장치는 없다(5절).
- 이 파일이 지금의 inject 번들에 실제로 들어가는지는 이 문서에서 확인하지 않았다(8절).

## 8. 확인하지 못한 것

- 이 커밋은 Claude Code 원격 세션에서 만들어졌다. 트레일러에 `Claude-Session: https://claude.ai/code/session_01P6ZVbjmwetq4C71jAXhVH2`가 있다. 같은 세션의 커밋은 `b7b4082`, `6c9ed1e`, `07ae20e`, `86e5c4e`다. 이 세션의 대화 기록은 로컬 `~/.claude/projects/`에 없다. 그래서 사용자 지시, 발견 경위, 실행한 검증을 확인하지 못했다.
- `~/.codex/history.jsonl`(사용자 프롬프트 기록)도 확인했다. 2026-09-03T07:03:43Z에 사용자가 다른 에이전트의 V3 검토 결과를 Codex 세션(`01a05c08…`)에 붙여 넣은 기록이 있다. 이 검토는 hook 경로, `git -C`, `.agent-policy/` ignore를 다룬다. `state/` 원본 누락은 언급하지 않는다. 이 검토가 위 Claude 원격 세션에서 나온 것인지는 확인하지 못했다.
- 원본 파일이 언제, 어느 세션에서 중앙 `adapters/` 아래에 만들어졌는지 확인하지 못했다.
- 2026-09-03 당시 실제로 새 clone을 받아 182개 상태로 운영한 곳이 있었는지 확인하지 못했다.
- `80b8000`(inject 전용 전환) 이후의 렌더 경로에서 이 파일이 소비자 번들에 그대로 들어가는지는 다시 확인하지 않았다.
