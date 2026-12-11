# 오케스트레이션 세션에서 반복된 개선 제안 반영 (B1~B15, 2026-12-04)

## 0. 요약

- 출처: [미반영 항목 조사](shared-asset-registration-2026-11-19.md) 3절의 B 목록. 2026-11-20에 항목별 원래 설계·세션에서 생긴 문제·수정안·부작용 위험을 설명했고, 사용자가 항목별로 결정했다.
- 커밋
  - 중앙: `6631e53 feat: 오케스트레이션 세션의 반복 차단과 토큰 낭비를 줄이는 guard·문서 개선` (29개 파일, +1136/-130)
  - admin-ui: `00844d1 chore(test): Node 테스트를 직렬로 실행하는 test 스크립트 추가`, `sy-main` 병합 `9ae243c`
- 근거: 코드, 커밋, 세션 기록, 각 세션 토큰 보고서. 토큰 수치는 보고서의 추정값이며 M은 백만 토큰이다.
- 표시 규칙: 효과를 실제 세션에서 확인하지 않은 항목은 그렇게 적는다.

| 항목 | 사용자 결정 | 결과 |
|---|---|---|
| B1 세션 전환 | 자동 `/clear`·`/compact` 제외 | 구현하지 않음 |
| B2·B5·B6·B8+B9·B10·B11·B12·B13·B14·B15 | "원하는대로 수정" (위임) | 권장안으로 구현 |
| B3 Figma | 사용자 제안: 처음엔 떼어 두고, 세션에서 요청하면 그 세션 동안 사용 → "그렇게 작업 진행" | `publisher-figma` 분리 |
| B4 Edit | 사용자 제안: 계획 문서와 진행 문서 분리 → 4단 구성 "그렇게 하면 돼" | 계획 잠금 + `progress.md` + Edit + 역할별 문서 제한 |
| B7 테스트 명령 | ① 소비자 `package.json` 수정, 별도 branch에서 병합 | admin-ui 병합 |

## 1. 지시 문구 중심 항목

### B1. 작업 경계에서 새 세션이나 압축으로 넘어가기 (25회) — 구현하지 않음

- 원래 설계: `orchestration.md`는 "사용 한도가 가까우면 하위 호출을 보류하고 부모 컨텍스트를 작게 유지한다"만 정했다. 세션을 넘기는 시점은 정하지 않았다.
- 문제: 한 세션에서 작업 여러 개를 이어서 병합하면 앞 작업의 컨텍스트가 계속 남는다. swagger-미구현-API-UI는 넘어온 컨텍스트 12.5M, 한도 해제 뒤 재기록 2.8M이었고 약 20M(13%)을 줄일 수 있었다고 추정됐다.
- 사용자 질문: 병합·정리 뒤 `/clear`나 `/compact`를 자동으로 실행하면 되지 않나, 그러면 세션 기록이 사라지나.
- 확인한 사실

| 정보 | `/compact` | `/clear` |
|---|---|---|
| 모델이 보는 대화 | 요약으로 압축 | 비워짐 |
| 토큰·작업 순서 원본 기록 | 남음(이 세션에서 확인) | 이전 세션은 `/resume`으로 열 수 있음 |
| 작업 승인·준비 근거·토큰 분석 요청 | 세션 ID가 같아 유지 | 세션 ID에 묶여 있어 ID가 바뀌면 이어지지 않음. ID가 바뀌는지는 문서에 없음 |

- 모델이나 hook이 두 명령을 실행하는 방법은 공식 문서에 없다.
- 결정: 사용자가 "자동으로 하는 기능은 제외해야겠네"로 정했다. 문구도 바꾸지 않았다.

### B2. 하위 에이전트가 세션 문서를 필요한 절만 읽기 (23회)

- 원래 설계: `8342675`가 부모 쪽 규칙만 만들었다("지시에서 문서를 경로와 절 번호로 가리킨다").
- 문제: 부모가 절을 지정해도 하위 에이전트가 문서를 통째로 읽었다. 전체-URL-메뉴-사이드바는 세션 문서 Read가 768K, ec-관리자-UI는 13.7M이었다.
- 수정: `CHILD_AGENT_CORE`에 "Grep으로 `^#` 제목을 찾고 지정된 절만 offset·limit로 읽는다. 확정 결정과 미확정 질문 절은 항상 읽는다. 100줄 이하 문서는 전체를 읽어도 된다"를 넣었다. `plan.template.md`에 절 색인 자리를 승인 영역 밖에 두었다.
- 위험과 대응: 색인이 승인 영역 안에 있으면 색인 수정이 `plan_fingerprint`를 바꿔 승인이 무효가 된다. 승인 영역 밖에 두고 테스트로 고정했다.

### B5. 역할 정의 첫 줄 "먼저 AGENT_POLICY.md를 읽고" (14회)

- 원래 설계: `f2541b3`이 역할 본문을 하나로 모으면서 "우선한다"가 "먼저 읽고"로 바뀌었다. `CHILD_AGENT_CORE`의 "필요한 문서만 읽는다"와 충돌했다.
- 문제: 하위 에이전트마다 약 17K자를 읽고 끝까지 컨텍스트에 남았다. ec-관리자-UI 에이전트 38개에서 3.5M.
- 수정: `policy/common/agents/*.md`에서 그 문구를 지우고, 하위 에이전트에 필요한 추측 금지(미확정 계약을 mock으로 채우지 않기, 공통 DTO 재사용)와 최소 변경·같은 차단 반복 금지를 `CHILD_AGENT_CORE`에 요약했다.
- 위험: 요약 없이 지우면 추측 구현이 늘 수 있다. 세 host가 같은 본문을 쓰므로 세 host 모두에 들어가는지 테스트로 고정했다.

### B10. 서로 독립인 읽기를 한 응답에 묶기 (8회)

- 문제: 같은 조건에서 응답당 도구 호출 수가 3.4(Read 병렬)와 1.1(셸 cat·grep을 하나씩)로 갈렸다. 호출이 하나씩이면 응답 수가 늘고 응답마다 전체 컨텍스트를 다시 읽는다.
- 수정: "독립 Read·Grep·Glob은 한 응답에 5~8개씩 묶는다. Bash는 묶지 않는다"를 하위 공통 계약에 넣었다.
- 위험: hook이 저장소 단위 lock으로 직렬 실행되고 pre-tool 제한이 8초라 큰 묶음은 시간 초과될 수 있다. Bash를 묶으면 하나가 막힐 때 나머지가 취소돼 고아 쓰기 예약이 남을 수 있어 전용 읽기 도구로 한정했다.

### B11. 검색은 파일 목록부터 좁히기 (7회)

- 문제: swagger-명세 조사 에이전트 6개가 검색 60회에서 243K자를 받았고 `-l`은 10회였다. vo-예약은 지시로 `-l`을 요구했지만 147회 중 16회만 지켜졌다.
- 수정: 하위 공통 계약에 검색 규칙을 넣었다. Claude orchest 세션의 PostToolUse에서 검색 명령이나 Grep 출력이 8,000자를 넘으면 다음 검색을 좁히라는 안내를 붙인다(`pipeline.py`의 `SEARCH_OUTPUT_LIMIT`).
- 위험: 안내는 출력이 이미 들어간 뒤라 다음 호출부터 효과가 있다. pre-tool 차단은 읽기 오차단 전례(한 세션 8.6M) 때문에 쓰지 않았다. 전수 조사 누락을 막으려고 `| head`는 권하지 않는다. codex·opencode는 hook 출력 형식이 달라 Claude 전용이다.

### B13. 큰 구현을 묶음으로 나누고 묶음마다 새 Generator (6회)

- 문제: Generator 하나를 계속 이어 쓰며 컨텍스트가 커졌다. swagger-명세는 응답 128개, 평균 컨텍스트 271K, 캐시 읽기 33.9M이었다.
- 수정: Planner가 화면·도메인별 구현 묶음(약 60응답 이내)을 정하고, 공용 타입은 선행 묶음에 두고, 묶음마다 새 구현 에이전트를 부르도록 지침에 넣었다.
- 위험: 작은 작업에서는 에이전트 시작 비용(12~31K)이 오히려 손해다. 같은 worktree는 순차로 진행한다. `implementation-log.md`는 Write로 통째 쓰지 않고 덧붙인다.

## 2. 실행기·guard 코드 항목

### B8 + B9. 스킬 근거 판정 위치와 셸 명령 형태 (9회 + 8회)

- 원래 설계: `aa7a2e4`가 근거를 worktree·HEAD 단위로 나눴다. 스킬 근거는 실행 위치(cwd·workdir)가 그 worktree일 때만 기록됐다. 우회로 "단독 `cd`로 이동한 뒤 읽기"를 안내했다.
- 문제: Claude 하위 에이전트는 Bash 호출마다 cwd가 기본 checkout으로 돌아간다. 정책이 안내한 우회가 원리상 동작하지 않았다. ec-스타일-수정의 Publisher는 source를 하나도 바꾸지 못하고 376K를 썼고, 회원가입-페이지에서는 에이전트 33개 모두에서 "실행 위치 미확인"이 68건 났다.
- 수정
  - `approval_policy.py`의 `chained_reads`가 `branch_guard.shell_command_contexts`로 명령 구간마다 위치를 계산한다. `cd <worktree> && cat <SKILL.md>`처럼 `&&`로만 이은 읽기를 그 worktree의 근거로 인정한다. `;`, `|`, `||`가 섞이면 인정하지 않는다.
  - 근거 부족 차단 문구가 바로 쓸 명령 형태(`cd <tree> && cat <SKILL.md 경로> && sed -n 1,80p <대상 코드>`)를 안내한다.
  - `CHILD_AGENT_CORE`에 허용·차단 셸 형태 블록을 하나로 두고, 테스트가 그 예시를 guard에 그대로 넣어 판정이 문서와 같은지 확인한다.
- 위험: 기존 테스트의 "이어 쓴 읽기는 불인정"을 의도적으로 뒤집었다. 세션 단위 근거 기록은 HEAD 무효화 설계를 깨서 쓰지 않았다.

### B12. Git 변경은 처음부터 보호 실행기로 (7회)

- 원래 설계: 정상 흐름이 "raw Git 실행 → 차단 → 보호 실행 명령 안내"였다. 처음부터 쓸 수 있는 명령 형태가 system prompt에 없었다.
- 문제: 시민참여-피그마의 부모가 commit할 때마다 raw Git을 먼저 실행해 40번 막혔다. npc-dto는 worktree를 raw로 만들어 관계 등록을 따로 해야 했다(약 350K).
- 수정: system prompt에 생성(`relation --action create`), 커밋(`prepare` → `execute`), 완료(`review` → `complete` → `execute`) 형태를 넣었다. raw Git 차단 문구에 `prepare --host` 안내를, worktree add에는 관계 생성 안내를 붙였다.
- 위험과 대응: 에이전트와 테스트가 `"보호 실행: "` 뒤를 끝까지 명령으로 복사하므로 안내는 그 줄 앞에 둔다. raw worktree add는 막지 않고 안내만 한다.

### B14. `board`·`board-set` 출력 줄이기 (5회)

- 문제: 시민참여-피그마에서 `board-set` 79회가 577K자로 실행기 결과 문자의 59%였다. `e58e05d`의 요약 대상에서 빠져 있었다.
- 수정: `board`는 기본으로 열린 작업만 보여 주고 닫힌 작업은 `closed_tasks`로 센다. `board --task <ID>`는 그 작업만 자세히, `board --all`은 닫힌 작업까지 보여 준다. 병합 순서는 항상 전체를 보여 준다. `board-set`은 history 없이 바뀐 항목 중심의 작업 요약을 돌려준다.
- 위험: 테스트가 고정하는 키(`merge_order`, `actual.uncommitted`, `approval.status`, `resumable`)는 유지했다.

### B6. guard가 막는데 대체 경로가 없는 작업 (10회)

- 원래 설계: 셸로 파일을 바꾸는 명령(mkdir·cp·리다이렉트)은 막고, Write라도 worktree 밖이면 거부했다. `98f60f4` 설계 문서의 "scratchpad 스크립트로 하면 된다"는 scratchpad 쓰기 자체가 막혀 성립하지 않았다.
- 문제: 맵-인원수는 이미지 반입이 막혀 사용자가 직접 실행할 때까지 build가 멈췄다. scratchpad에 쓰지 못해 검증용 설정이나 실험을 못 한 세션이 여럿이었다.
- 수정
  - 이 세션의 host scratchpad 아래 Write/Edit를 허용한다(`shared_git.py`의 `session_scratchpad`).
  - 바이너리 반입은 사용자 승인이 필요한 보호 실행기 동작 `asset-import --from <절대 경로> --to <src/ 또는 public/ 아래 새 파일>`로 한다. 새 파일만, 허용 확장자와 파일 머리 바이트를 확인한 뒤 쓰고, 실패하면 쓰던 파일을 지운다. 오케스트레이션 세션 전용이다.
  - mkdir·cp 차단은 유지한다.
- 남은 위험: scratchpad에 쓴 스크립트를 실행해 source를 바꾸는 우회는 원래 가능했고 지금도 막지 못한다.

### B15. 같은 worktree에 열린 작업이 둘 이상일 때 (5회)

- 원래 설계: 열린 작업이 정확히 하나일 때만 그 작업 계획으로 판정하고, 둘 이상이면 세션 루트 계획으로 판정했다(`7408f15`). `board-set`은 branch가 checkout된 첫 worktree를 작업 위치로 자동 기록했다.
- 문제: 해커톤-내-참가는 같은 worktree의 작업 2개 때문에 세션 루트 판정으로 막혀 0.75M을 썼다. news-공지는 기본 checkout이 다른 세션 작업에 묶여 Edit 4건이 막혔다.
- 수정: 후보가 둘 이상이면 이 세션이 승인한 작업이 하나일 때 그 작업으로 판정한다. 그래도 모호하면 세션 루트로 넘기지 않고 후보 작업과 해소 방법을 알리며 막는다. 기본 checkout은 작업 위치로 자동 기록하지 않는다(`work_board.py`의 `tasks_for`, `default_checkout`).
- 위험과 대응: 다른 세션 작업을 판정에서 빼면 세션 계획 승인만으로 다른 세션 작업 공간을 고칠 수 있게 되므로 빼지 않았다(기존 테스트 유지). 이미 기본 checkout이 작업 위치로 기록된 작업은 닫힐 때까지 종전처럼 판정한다.

## 3. 설계 결정이 필요했던 항목

### B3. Publisher의 Figma MCP 상시 연결 (18회)

- 원래 설계: `586496c`가 개인 MCP가 빠지는 문제를 막으려고 ui 역할에 TalkToFigma를 기본 주입했고, 이후 orchest의 Publisher 도구로 옮겨졌다.
- 문제: Figma 도구 정의 40개가 Publisher마다 약 17~19K를 붙였다. ec-관리자-UI는 Publisher 23개 중 4개만 Figma를 썼고 나머지 몫이 약 1.5M이었다.
- 사용자 제안: 처음 만들 때는 떼어 두고, 사용자가 세션에서 연결을 요청한 뒤에는 그 세션에서 계속 쓴다.
- 확인한 제약: plugin 하위 에이전트는 `mcpServers`를 무시한다. 세션 중간에 MCP를 연결했을 때 하위 에이전트가 그 도구를 받는지는 문서에 없다.
- 수정
  - 기본 `publisher`에서 Figma 도구를 뺐다. 같은 본문에 Figma 도구만 더한 `publisher-figma`를 Claude Code orchest 세션에만 설치한다.
  - 사용자가 `피그마 연결`을 입력하기 전에는 hook이 `publisher-figma` 호출을 막는다. 입력한 뒤에는 그 세션이 끝나거나 `피그마 연결 해제`를 입력할 때까지 유지되고, 다른 세션으로 이어지지 않는다.
  - Planner는 Figma 대조가 필요한 UI 항목을 계획에 표시한다. `publisher-figma`는 구현자 목록(`implementers`)에 넣었다.
- 남은 비용: 연결한 뒤에도 `publisher-figma`를 부를 때마다 17~19K가 든다. Figma 대조가 필요한 항목에만 배정한다.

### B4. Planner·Watcher의 Edit와 계획 승인 (15회)

- 원래 설계: `84405d9`가 읽기 전용 두 역할에 Write만 주었다. guard는 Edit와 Write를 같은 쓰기 도구로 판정하므로 Edit만 빼서 얻는 안전 이득은 없었다.
- 문제: 일부만 고치려 해도 통째로 다시 썼다. vo-예약 Planner는 11회 재작성(184K자), 회의실-시간슬롯은 897K자였다.
- 사용자 질문과 확인
  - Edit로 코드를 고칠 수 있나: Claude Code에서는 hook이 이미 막는다. Codex·OpenCode는 하위 에이전트를 구분하지 못해 막지 못한다.
  - Write와 Edit는 같은 기반인가: 맞다. 승인은 도구가 아니라 내용에 묶인다. 표식이 있으면 승인 영역만, 없으면 파일 전체를 비교한다.
  - 다시 센 기록: Planner의 `plan.md` 쓰기 269회 중 승인 영역 표식이 있는 것은 70회(26%)였다. 같은 에이전트가 다시 쓴 46회 중 31회는 표식이 없었고 14회는 승인 영역이 바뀌었다. 즉 Edit는 재작성 비용만 줄이고 승인 무효 문제는 풀지 못한다.
- 사용자 제안: 계획 문서와 진행 현황 문서를 나누고, 계획을 상위 권한 문서로 둔다.
- 수정(4단 구성)
  1. 표식 필수: 작업 계획에 승인 영역 표식이 없으면 현황판에 등록하지 않는다. 이미 등록된 계획은 그대로 둔다.
  2. 승인 영역 잠금: 이 세션이 승인한 계획의 승인 영역을 바꾸는 쓰기는 부모든 하위 에이전트든 막는다. 사용자가 `<작업 ID> 계획 수정`(세션 계획은 `계획 수정`)을 입력하면 풀리고, 다시 승인하면 다시 잠긴다. 같은 내용을 다시 쓰거나 영역 밖을 고치는 것은 허용한다.
  3. 진행 문서: 단계·완료 항목·막힌 점은 새 `progress.md`에 덧붙인다. 승인에 영향이 없다. 템플릿 `progress.md`·`progress.template.md`를 추가했다.
  4. Edit와 역할별 문서: Planner·Watcher에 Edit를 주고, 하위 에이전트가 쓸 세션 문서를 역할별로 제한했다(`orchestration-policy.json`의 `artifact_writers`). `plan.md`·`exploration.md`는 Planner, `implementation-log.md`는 구현 에이전트, `review-log.md`는 Watcher, `evaluation-log.md`는 Evaluator가 쓰고 `progress.md`와 `unknown/`은 모두 쓴다.
- 막지 못하는 경우: 표식 없는 이전 계획은 잠그지 않는다. Codex·OpenCode의 patch 수정은 결과를 계산할 수 없어 막지 못하고, 역할별 문서 제한도 적용되지 않는다.

### B7. 실제로 실행 가능한 테스트 명령 (9회)

- 원래 설계: 최초 구축 때 admin-ui도 `npm run test`로 등록했지만 admin-ui `package.json`에 test script가 없었다. 병합 검증 실행에 시간 제한도 없었다.
- 문제: npc-dto는 `Missing script: "test"`로 검증이 거부됐다. 빌보드-관리는 테스트를 7회 돌렸고 병렬 실행 실패(SIGBUS)가 3회였다. 시민참여-필터바는 끝나지 않은 테스트가 하루 넘게 남았다.
- 결정: ① 소비자 `package.json` 수정. 진행 중이던 admin-ui 세션 2개의 병합을 막지 않도록 별도 branch·worktree에서 수정하고 `sy-main`에 병합했다.
- 수정
  - admin-ui: `"test": "node --test --test-concurrency=1 tests/*.test.mjs"` (`00844d1`, 병합 `9ae243c`). 작업 worktree와 branch는 지웠다.
  - 중앙: 병합 검증 명령에 30분 제한(`VERIFICATION_LIMIT=1800`)을 두고, 넘으면 하위 프로세스 그룹까지 종료하며 종료 코드 124로 기록한다.
- 확인 결과: 병합 후 `npm run test`는 2,301개 중 2,300개 통과였다. 실패한 `ec-format.test.mjs`는 SIGBUS로 중단됐고 단독으로는 8번 모두 통과했다.
- 남은 위험: 이 중단은 가끔 생긴다. 그때 중앙 병합 검증이 실패로 기록되고 병합은 유지된 채 정리만 미뤄진다. `recover`로 다시 검증한다. 원인은 이 테스트가 Vite 서버를 띄우는 방식으로 보이며 admin-ui 쪽 작업이 필요하다.

## 4. 회귀 테스트

모두 수정 전 실패를 확인했다.

| 테스트 (`tests/test_orchestration.py`) | 항목 |
|---|---|
| `test_children_read_only_what_they_need` | B2·B5·B10·B11 |
| `test_section_index_outside_the_approval_region_keeps_the_approval` | B2 |
| `test_chained_reads_after_cd_are_evidence_for_that_worktree` | B8 |
| `test_documented_shell_forms_match_the_guard` | B9 |
| `test_raw_git_denial_teaches_the_runner_form_before_the_command` | B12 |
| `test_board_output_is_compact_and_keeps_full_merge_order` | B14 |
| `test_large_search_output_suggests_narrowing_the_next_search` | B11 |
| `test_scratchpad_of_this_session_accepts_structured_writes` | B6 |
| `test_asset_import_copies_one_approved_new_file` | B6 |
| `test_shared_worktree_uses_the_task_this_session_approved` | B15 |
| `test_default_checkout_is_not_filled_in_as_another_sessions_workspace` | B15 |
| `test_figma_publisher_needs_the_user_to_connect_it_in_this_session` | B3 |
| `test_children_write_only_the_documents_of_their_role` | B4 |
| `test_approved_plan_region_is_locked_until_the_user_allows_edits` | B4 |
| `test_approved_session_plan_is_locked_too` | B4 |
| `test_task_plan_without_approval_markers_is_not_registered` | B4 |
| `test_relation_operations.py::test_verification_that_does_not_finish_is_stopped_with_its_children` | B7 |

## 5. 검증 과정

1. 위임 항목 구현 후 전체 501개 중 2개 실패. 둘 다 이번 변경 때문이었다.
   - Codex 보호 실행기 허용 목록: `asset-import`를 모든 역할 목록에 넣어 Codex sandbox 예외가 넓어졌다. 오케스트레이션 전용으로 옮겼다.
   - 검증 실패 시 병합 보존: 검증 실행 함수가 바뀌어 테스트의 가짜 실패가 적용되지 않았다. 테스트가 새 함수를 쓰게 고쳤다.
2. B3·B4 구현 후 전체 506개 중 4개 실패와 audit 실패. 새 `progress` 템플릿을 audit의 공통 템플릿 목록(`core.py`의 `EXPECTED_TEMPLATE_ARTIFACTS`)에 넣지 않은 것이 원인이었다.
3. 최종 코드로 전체 506개 통과, audit 세 대상 PASS.

## 6. 확인하지 못한 것

- 테스트는 hook과 실행기에 이벤트를 직접 넣어 확인했다. 실제 Claude 세션에서 scratchpad 쓰기, 검색 안내 표시, 토큰 절감량은 확인하지 않았다.
- B2·B5·B10·B13은 지침 문구, B11은 지침과 안내다. 강제하지 않으므로 효과는 이후 세션의 토큰 보고서로 확인해야 한다.

## 7. 적용

실행 중인 소비자 세션은 시작할 때의 정책 번들을 계속 쓴다. 새 inject 세션부터 적용된다. 사용 명령은 [오케스트레이션과 작업 현황판](orchestration-board-2026-10-09.md)의 보강 절에 모았다.
