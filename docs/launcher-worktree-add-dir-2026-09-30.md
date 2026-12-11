# 런처와 세션 재개의 linked worktree 쓰기 경로 전달 (2026-09-30)

## 0. 요약

- 커밋: `7e92686 fix: 런처와 세션 재개에 프로젝트 워크트리 접근 경로 반영` (3개 파일, +55/-2)
- 계기: 중앙 정책 V4는 같은 프로젝트의 모든 linked worktree 접근을 허용한다. 하지만 기본 checkout에서 띄운 host 세션은 다른 worktree에 쓰지 못하는 일이 있었다.
  - 사용자 설명: "최초 sy-main 브랜치에서 세션을 실행했다면 다른 브랜치나 워크트리에서의 작업을 확인/수정/git 동작 하려고 할 때 무조건 해당 브랜치/워크트리에서 세션을 실행하는 방식으로 작업해야 했어. … 내가 생각하는 구조는 만약 sy-main 브랜치인 기본 워크트리에서 세션을 기본 명령어로 실행했을 경우에도 특정 브랜치/워크트리에 대한 작업(git 포함)시키면 동작시킬 수 있게끔 하는 걸 목표했다는 거지." (T 2026-09-29T07:37:37Z)
- 사용자 결정: 구현 방식을 고른 기록은 없다. 착수 지시는 "일단 필요한 작업 진행하고, orchestration의 에이전트는 나중으로 미루자." (T 2026-09-30T05:27:09Z)
- 커밋 요청: "작업 단위 커밋" (T 2026-09-30T06:01:40Z). 같은 요청의 6개 커밋 중 다섯 번째다.
- 기록 위치
  - T = `~/.codex/sessions/2026/09/28/rollout-2026-09-28T15-43-02-01a0e6c0-acbf-7793-9df5-586673fdf3b3.jsonl` (시각은 UTC)
  - R = `docs/policy-execution-review-2026-09-29.md` "4·6. 공유 접근과 실제 쓰기 권한, 구조화된 도구" 절
- 표시 규칙: 기록에서 근거를 찾은 내용은 출처를 적는다. 근거 없이 추측한 내용은 **[추측]** 으로 표시한다.
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성

## 1. 발생한 문제

- admin-ui `inquiry-controllers` 세션의 사례
  - "연결 worktree의 새 디렉터리 생성이 sandbox에서 실패했다."
  - "현재 세션의 기본 cwd와 writable root는 기본 checkout이다. … 그렇지 않으면 이 worktree를 쓰기 허용 workspace로 지정한 `--role logic` 세션에서 이어간다."
  - 출처: `logs/projects/admin-ui/codex/sessions/inquiry-controllers/handoff.md` 5·60행
- 사용자는 원인을 물었다: "혹시 이 이유가 HEAD가 바뀌어서 그런거야? 아니면 애초에 디렉토리가 다르기 때문에 권한이 달라져서 그런 거야?" (T 2026-09-29T07:37:37Z)

## 2. 원인

에이전트 답변 (T 2026-09-29T08:17:02Z)은 과거 차단 원인을 셋으로 나눴다.

- 구형 V3: assignment별 Git 소유권 제한.
- 호스트 sandbox: 중앙 정책은 허용해도 다른 디렉터리에 쓰기 권한이 없을 수 있다.
- 실행 위치 전달 오류: 실제 workdir가 hook에 누락되거나 잘못 전달된 사례.

"HEAD 변경 때문이라고 일괄 설명할 수 없습니다"라고 덧붙였다. 이 커밋은 두 번째 원인을 다룬다.

- 수정 전 `_host_command`는 Codex·Claude 실행 인자에 추가 작업 디렉터리를 넣지 않았다 (diff).
- 그래서 host의 쓰기 범위는 시작 위치(기본 checkout)뿐이었다.
- 에이전트 보고: "현재 launcher에는 이를 자동으로 맞추는 처리가 없습니다." (T 2026-09-30T03:37:37Z)

## 3. 검토한 방안과 선택

- 방안을 비교한 기록은 없다.
- R에 적힌 범위 원칙
  - "모든 디렉터리를 무제한 writable로 만드는 것이 아니다."
  - 전체 사용자 홈·중앙 state·다른 프로젝트의 상위 폴더는 추가하지 않는다.
  - 존재하지 않는 생성 루트를 임의로 만들지 않는다.
  - 관리자 sandbox·명시적 deny를 풀지 않는다.
- OpenCode는 대상에서 뺐다. R: "OpenCode는 `--add-dir`를 가정하지 않고 기존 native 외부 경로 승인 동작을 유지한다. `external_directory`를 allow로 덮어써 개인의 deny 설정을 완화하지 않았다."
- `--add-dir` 인자는 "Codex·Claude의 로컬 CLI help에서 확인"했다 (R).

## 4. 변경 내용 (`lib/agent_policy/injection.py`)

- `_additional_workspaces(project)` 추가
  - 프로젝트 기본 경로에서 `git worktree list --porcelain -z`로 등록된 worktree를 모은다.
  - `projects/*.json`의 `worktree_root`가 실제로 있으면 더한다.
  - 기본 checkout 자신과 그 하위 경로는 뺀다. 존재하지 않는 경로도 뺀다. 결과를 정렬한다.
- `_host_command`: `workspaces` 인자를 받는다. Codex·Claude면 각 경로를 `--add-dir <경로>`로 붙인다.
- `prepare_injection`
  - 공유 Git 접근(`shared`)일 때만 `_additional_workspaces`를 계산한다.
  - assignment 기록에 `additional_workspaces`를 남긴다.
- `resume_injection`
  - `git_access`가 `shared-project`이고 host가 Codex·Claude면 다음 순서로 고친다.
    1. 저장된 명령에서 기존 `--add-dir` 쌍을 모두 뺀다.
    2. 현재 worktree 목록으로 다시 붙인다.
  - 세션 시작 뒤 생긴 worktree가 반영된다. 사라진 경로는 빠진다.
  - assignment·native session·bundle은 그대로다 (R).

## 5. 회귀 테스트

| 테스트 | 고정하는 것 |
| --- | --- |
| `test_injection.py::test_shared_launcher_passes_only_project_worktree_directories_to_native_hosts` | Codex·Claude 명령의 `--add-dir`이 linked worktree와 `worktree_root`뿐. 임시 상위 폴더·중앙 state는 없음. 권한 우회 플래그(`--dangerously-bypass-approvals-and-sandbox`, `--dangerously-skip-permissions`)도 없음 |
| `test_sessions.py::test_resume_refreshes_native_worktree_directories_without_changing_assignment` | 시작 뒤 만든 worktree가 재개 명령에 들어감. assignment ID와 bundle은 같음 |

- R "검증과 적용" 절은 "launcher 추가 경로 누락"을 "실패 재현 후 수정한 회귀 검사"에 넣었다. 테스트별 수정 전 실패 출력은 남아 있지 않다.

## 6. 검증 결과

- 최종 상태(6개 커밋 합계): 381개 테스트, audit, diff 검사 통과 (T 2026-09-30T06:01:16Z, R "검증과 적용").
- R의 범위 한정: "호스트 추가 경로는 설치된 CLI 계약·실제 생성 인자·재개 명령을 검증했다. 실제 사용자 호스트 세션에서 sandbox 쓰기를 실행하거나 native orchestration을 구동한 결과로 확대하지 않는다."

## 7. 이후 변경

- `_additional_workspaces`와 `resume_injection`의 `--add-dir` 갱신 구간은 이 커밋 이후 바뀌지 않았다(`git log -L` 기준, 2026-12-11 `main`).
- `injection.py`의 다른 부분은 여러 번 바뀌었다. 예: `e9f9757`(2026-10-06) "프로젝트별 Codex 내장 세션 재개 복구", `5a35420`(2026-10-09) "Codex 중앙 Git 보호 실행기의 쓰기 권한 복구". 이 경로 전달을 대체했다는 기록은 찾지 못했다.
- 현재 `projects/admin-ui.json`·`projects/user-ui.json`의 `worktree_root`는 `asan-worktrees/…-worktree` 디렉터리다.

## 8. 확인하지 못한 것

- 실제 host 세션에서 `--add-dir`로 linked worktree 쓰기가 풀린 것을 확인한 기록. R은 실제 sandbox 쓰기 실행이 아니었다고 적었다.
- 실행 도중 `worktree_root` 밖에 새 worktree가 생기면 재개 전까지 쓰기 경로에 없다. R은 "호스트의 경로 추가 또는 launcher 재개가 필요할 수 있다"고만 적었다. 이후 처리 기록은 찾지 못했다.
- 이 커밋 단독 상태의 테스트 결과. 검증은 6개 커밋을 합친 최종 상태 기준이다.
- 기본 checkout 하위 경로를 제외한 이유. 기록이 없다. **[추측]** 이미 시작 위치의 쓰기 범위 안이라 중복이기 때문이다.
