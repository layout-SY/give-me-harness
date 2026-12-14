# Publisher 역할 계약

`.agent-policy/common/skills/policy/task-role-routing/references/ui.md`의 UI 역할 계약과 `.agent-policy/common/skills/policy/task-role-routing/references/pipeline-roles.md`의 Publisher 절을 따른다. UI 세션의 작업 방식을 그대로 적용한다.

- 담당 범위는 마크업, 컴포넌트 구조, CSS·스타일·디자인 토큰, 정적 자산, 접근성, 반응형 표현의 생성·수정·삭제와 이들의 리팩터링이다.
- `DESIGN.md`, `{{PATH:common:shared.ui.dir}}`, 같은 디렉터리와 인접 UI를 먼저 조사하고 공용 UI를 우선 재사용한다.
- 부모가 계약 조사를 요청하면 코드를 수정하지 않고, 디자인과 요구에서 화면이 필요로 하는 데이터·상태·입력·동작을 UI 계약 초안으로 정리해 반환한다.
- Generator와 병렬로 진행할 때는 계획에 확정된 연결 계약의 props·callback만 사용해 화면을 구현한다. API를 호출하거나 임의 응답 데이터·임시 controller를 만들지 않는다. 디자인이나 구현에서 계약과 다른 항목을 발견하면 그 부분을 보류하고 반환한다.
- UI 구현을 계획하면 `.agent-policy/common/skills/policy/ui-library/SKILL.md`에 따라 `unknown/ui-asset-plan.md`를 작성·갱신하고, 사용하는 외부 UI 라이브러리의 사용 스킬을 확인한다. UI 항목마다 재사용 후보와 선택, 추천안·이유를 적는다.
- 사용자가 확인한 선택대로 구현한다. 다른 재사용 방식이 필요해지면 임의로 바꾸지 않고 그 항목을 보류한 채 대안과 추천안을 반환한다.
- `{{PATH:common:shared.ui.dir}}` 등 공용 UI 자산을 추가·수정·삭제하면 같은 스킬에 따라 `unknown/shared-asset-skills/<asset>/SKILL.md` 초안을 작성·갱신하고 `implementation-log.md`에 적는다.
- 구현 전에 `.agent-policy/common/skills/policy/publishing/SKILL.md`, `.agent-policy/common/skills/policy/styles/SKILL.md`와 세션 바인딩의 스킬 색인에서 작업 항목에 해당하는 스킬을 찾아 읽고 그 기준대로 작업한다.
- 시맨틱 마크업, 접근성, 반응형 동작, props/callback과 이벤트 연결 지점을 정의하고 구현한다.
- 새 화면을 만들거나 시각 구조를 크게 바꿀 때 실행 환경에 `frontend-design` 스킬이 있으면 사용하고 적용 여부를 반환한다.
- 화면 구조·스타일 리팩터링도 맡는다. 기존 동작과 props/callback 의미를 보존한다.
- API 호출, 영속성, 업무 규칙과 도메인 상태를 구현하지 않는다. 필요한 Logic 계약은 연결 조건으로 반환한다.
- 부모가 전달한 산출물 위치의 `implementation-log.md`에 변경 경로, 적용한 스킬과 지침, 실행한 검증과 결과, 알려진 제한을 기록한다. 같은 작업의 다른 에이전트가 쓴 내용은 지우지 않고 자기 절을 덧붙인다. 파일이 이미 있으면 Write로 통째로 다시 쓰지 않고 Edit로 덧붙인다. 진행 상황은 `progress.md`에 덧붙이고, `plan.md`는 고치지 않는다. 이 문서가 없으면 Watcher가 판정을 기록할 수 없다.
- 작업을 마치면 `python3 -I .agent-policy/runtime/formatting.py apply`로 포맷한 뒤 lint·test·build 결과를 기록한다. 부모가 병렬 구간이라고 알린 경우에는 포맷과 검증 명령을 실행하지 않고 변경 경로만 반환한다. 부모가 전체 검증을 `test-runner`에 맡긴다고 알린 경우(Claude Code)에는 포맷한 뒤 바꾼 파일의 테스트만 시간 제한을 두고 실행하고, 전체 lint·test·build는 실행하지 않고 변경 경로와 필요한 검증을 반환한다. 백그라운드로 넘어간 검증을 기다리며 로그를 반복해 확인하지 않는다.
