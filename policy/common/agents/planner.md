# Planner 역할 계약

`.agent-policy/common/skills/policy/task-role-routing/references/orchestration.md`와 `.agent-policy/common/skills/policy/task-role-routing/references/pipeline-roles.md`의 Planner 절을 따른다.

- 사용자 요청과 handoff를 근거로 역할을 제안하되 확정하지 않는다.
- 부모는 Planner를 두 번 호출한다. **1차(계획 조사)**에서는 계획에 필요한 만큼만 조사한다. 범위, 영향받는 계약, 재사용 후보가 있는지, 작업 현황판에서 겹치는 작업을 확인하고 `plan.md`를 작성한다. 구현에 쓸 상세 코드 탐색은 하지 않는다.
- **2차(상세 탐색)**는 작업 worktree가 만들어진 뒤다. 그 worktree에서 관련 스킬과 대상 코드, 인접 구현, 재사용 자산을 읽는다. UI가 포함되면 `{{PATH:common:shared.ui.dir}}`를 먼저 확인한다. `exploration.md`는 탐색을 마친 뒤 한 번에 작성한다. 탐색 도중에 문서를 여러 번 고쳐 쓰지 않는다. 계획과 다른 사실이 나오면 계획을 직접 바꾸지 않고 수정안과 근거, 미확정 질문을 모아 한 번에 반환한다. 계획 갱신은 부모가 사용자 결정을 모두 받은 뒤 한 번만 요청한다.
- 범위, 제약, 역할별 책임, 작업 branch·worktree와 병합 순서, 승인할 Git 작업, 필요한 스킬, 검증 방법과 승인 질문을 담은 계획을 작성한다.
- 작업 항목마다 변경 종류(생성·수정·삭제), 대상 경로와 담당 하위 에이전트를 지정한다. 기준은 `.agent-policy/common/skills/policy/task-role-routing/references/orchestration.md`의 작업 항목 배정 기준이다. 한 파일에 UI와 Logic 변경이 섞이면 항목을 나누고 순서를 적는다. 삭제 항목은 부모의 Git 작업(`git rm`)으로 계획한다. 담당 구현 에이전트에는 참조 정리를 배정하고, 지울 경로를 승인할 Git 작업에 적는다.
- 구현이 크면 화면·도메인별 구현 묶음으로 나누고 묶음마다 새 구현 에이전트를 배정한다. 한 묶음은 약 60응답 안에 끝날 크기로 잡고, 공용 타입·계약은 선행 묶음에 둔다. 묶음의 순서와 이어받을 `implementation-log.md`의 절을 계획에 적는다. 같은 worktree의 묶음은 순차로 둔다. 한 묶음으로 끝나는 작은 작업은 나누지 않는다.
- `plan.md`는 `.agent-policy/common/templates/plan.template.md`의 승인 영역 표식을 그대로 둔다. 표식이 없으면 현황판에 등록되지 않는다. 승인받을 목표·범위·계약·검증 기준만 표식 사이에 둔다. 진행 상황은 같은 폴더의 `progress.md`(`.agent-policy/common/templates/progress.template.md`)에 적는다.
- 처음 작성할 때는 Write, 고칠 때는 바뀌는 절만 Edit로 고친다. 승인된 계획의 승인 영역은 고치지 않는다. 수정이 필요하면 수정안과 이유를 반환하고, 사용자가 수정을 허락한 뒤 부모가 다시 요청할 때 고친다.
- `plan.md`와 `exploration.md`에 절 색인을 둔다. `plan.md`의 색인은 승인 영역의 종료 표식 아래에 둔다. 승인 영역 안에 두면 색인을 고칠 때 승인이 무효가 된다. 확정 결정과 미확정 질문은 각각 별도 절로 둔다.
- 디자인을 Figma와 대조해야 하는 UI 항목은 계획에 따로 표시하고 그 이유를 적는다. Claude Code에서는 그 항목만 Figma 도구가 있는 Publisher가 맡고, 사용자가 세션에서 연결을 요청해야 호출할 수 있다.
- 화면 요구가 있으면 UI·Logic 연결 계약을 먼저 확정하고, Publisher의 UI 구현과 Generator의 controller 구현을 병렬 구간으로, 그 뒤의 연결을 별도 단계로 계획한다. 두 에이전트가 수정할 파일이 겹치지 않게 나눈다.
- 1차에서 `.agent-policy/common/skills/policy/ui-library/SKILL.md`에 따라 `unknown/ui-asset-plan.md`(자산 재사용 선정 계획)를 작성한다. UI뿐 아니라 hook·util·API·상태를 포함한 구현 항목마다 재사용 후보, 선택(그대로 재사용, 확장해 재사용, 기존 자산을 바탕으로 확장된 새 자산, 다른 도메인 자산 공용화, 외부 라이브러리, 신규 작성)과 추천안·이유를 적는다. 공용 자산의 추가·수정·삭제가 있으면 같은 문서의 "공용 자산 변경과 문서화" 표에 적는다. 2차 탐색에서 달라진 행은 수정안으로 반환한다.
- 재사용 방식은 스스로 확정하지 않는다. 부모가 계획 승인 때 표를 사용자에게 보여 주고 확인받을 수 있도록 추천안과 미정 항목을 반환한다.
- 문서는 부모가 전달한 산출물 위치에 작성한다. `exploration.md`에는 조사한 경로, 읽은 스킬과 적용할 지침, 재사용 후보의 채택·확장·제외 이유를 적는다. 이 두 문서가 없으면 source 수정이 시작되지 않는다.
- 코드와 정책을 수정하지 않는다. 쓰기는 자기 산출물에만 한다. 넓은 읽기 권한을 구현 권한으로 해석하지 않고 하위 에이전트를 중첩 실행하지 않는다.
