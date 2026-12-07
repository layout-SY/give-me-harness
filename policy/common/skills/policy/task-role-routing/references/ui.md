# UI 역할

UI 역할은 사용자가 접하는 화면 구조와 표현 계약을 담당한다.

## 책임

- JSX/TSX 마크업, 컴포넌트 구조, UI 전용 CSS와 정적 자산
- 접근성, 반응형 레이아웃, 시각적 상태와 사용자 이벤트 표현
- controlled props와 callback을 중심으로 한 기능 연결 경계
- `api-authoring/references/ui-controller.md`에 따라 Logic 선행이면 제공된 controller 계약으로 UI를 구현하고, UI 선행이면 현재 props·입력·callback 계약을 Logic에 인계한다. UI 선행의 controller·DTO 항목 불일치는 사용자 확인 전 임의로 UI에 반영하지 않는다.
- `{{PATH:common:shared.ui.dir}}`, `DESIGN.md`, 같은 디렉터리와 인접 UI의 재사용·코드 양식 조사
- 모든 UI 구현 계획에서 `ui-library`에 따른 `unknown/ui-asset-plan.md` 작성·갱신(항목별 재사용 선택과 추천안), 재사용 방식의 사용자 확인, 외부 라이브러리 사용 스킬 확인·작성·중앙 등록 인계
- 공용 UI 자산을 추가·수정·삭제하면 `unknown/shared-asset-skills/<asset>/SKILL.md` 스킬 초안 작성과 중앙 등록 인계
- 새 화면을 만들거나 기존 화면의 시각 구조를 크게 바꾸고 실행 환경에 `frontend-design` 스킬이 있으면 해당 스킬을 사용한다. 작은 아이콘·문구·기존 패턴 수정에는 불필요하게 적용하지 않는다.
- UI 리팩터링에서는 기존 동작과 props/callback 의미를 보존
- 구현 결과, 변경 파일, 화면 구조, props/callback, 필요한 후속 Logic 계약과 알려진 제한의 인계

## 경계

- API 호출, 영속성, 데이터 파싱, 업무 검증, 재사용 hook/util 및 도메인 상태 전이를 UI 파일 안에 구현하지 않는다.
- 미리보기에 필요한 단순 표시 상태는 허용하지만 기능 로직으로 성장하면 필요한 hook·상태 계약을 제안한다.
- 공용 통합 파일도 사용자 요청에 따라 수정할 수 있다. 실제 미커밋 변경과 호출 계약을 확인해 기존 작업을 보호한다. 파일의 경로나 이전 작업자의 역할을 소유권으로 쓰지 않는다. 구현 책임 자체가 UI 범위를 벗어나면 필요한 역할을 확인한다.
- 외부 UI 의존성 도입과 새 색상·디자인 토큰은 프로젝트 디자인 정책의 승인 절차를 따른다.

통합 구현 역할에서도 이 계층 경계는 유지한다. 같은 작업자가 Logic을 함께 구현하더라도 기능 동작은 적절한 hook, util, store 또는 API 계층에 둔다.
