# 중앙 정책 미반영 항목 조사와 미등록 공용 자산 반영 (2026-11-19)

## 0. 요약

- 요청(2026-11-19): "중앙 정책으로 선정되지 않은 항목이 있는 지 진행됐던 세션들 확인해"
- 조사 범위: 중앙 `logs/projects/` 아래 admin-ui 112개, user-ui 116개 세션. host별 사본은 하나로 셌다.
- 결과: 항목을 A(미등록 공용 자산·스킬 6개), B(여러 세션에서 반복된 개선 제안 15개), C(1~3회만 나온 제안 9개)로 나눴다.
- 사용자 결정: "A에 있는 항목들 우선 반영"
- 커밋: `752d20c docs: 미등록 공용 자산 스킬 반영과 user-ui overlay 허용` (19개 파일, +763/-101)
- B는 [오케스트레이션 반복 개선](orchestration-repeated-improvements-2026-12-04.md)에서 처리했다. C는 처리하지 않았다(4절).

## 1. 발견 당시 가장 급한 문제

`start`는 새 세션을 열기 전에 모든 프로젝트를 대상으로 중앙 audit를 실행한다(재개는 제외). 당시 audit가 실패해 두 프로젝트 모두 새 inject 세션을 시작할 수 없었다. 원인은 admin-ui `sy-main`의 이미지 컴포넌트 변경(Thumbnail·ImageFileInput·ImagePreviewModal 신규, image-upload 삭제, image-modal·popup CSS 정리)을 overlay 스킬이 반영하지 않은 것이다. 스킬은 그 전 상태(`5ce540d`)에 머물러 있었다.

## 2. A. 중앙 등록이 안 된 공용 자산·스킬

| # | 항목 | 출처 | 조사 시 상태 | 처리 |
|---|---|---|---|---|
| A1 | admin 이미지 공용 컴포넌트 신규·삭제와 관련 lib·util | 이미지-공용-컴포넌트-통일 `central-handoff.md`(11-19) | 미등록, audit 실패 원인 | `thumbnail`·`image-file-input`·`image-preview` 신규, `image-modal` 교체, `image-upload` 삭제, `popup`·`use-pub-sub`의 없는 파일·이벤트 줄 삭제 |
| A2 | admin DateTimeRangePicker, `calendarTime`, TimeField, HeroUI 날짜 절 | 해커톤-관리자-UI-후속(11-13~16) | 미등록, 이미 `sy-main` | `date-picker`·`date-range-picker` 갱신, HeroUI admin-ui 절에 `### 날짜·시각 입력` |
| A3 | admin 목록 다중 선택 `useListSelection`·`toTableSelection` | swagger-미구현-API-UI(11-10) | 미등록 | `use-list-selection` 신규, `table` 스킬과 custom-hooks 색인 갱신 |
| A4 | user `acpRoutes` 경로 상수 | ACP-스마트폴-이노베이션-웹뷰 | 미등록, user-ui에 overlay 카탈로그 없음 | overlay 구조만 지금 만들고 문서는 병합 뒤 등록(아래) |
| A5 | user lucide 아이콘 13종(정본은 10종) | `464bf3b`·`f5fb627` | 정본 내용이 낡음 | 두 프로젝트 사용 현황을 다시 세어 갱신 |
| A6 | user embla-carousel 스킬 없음, HeroUI EC 어댑터 미기재 | ec-구매자-UI `skill-drafts.md`(09-28) | 부분 등록 | `embla-carousel` 신규, HeroUI user-ui에 Accordion·QuantityStepper·ChipGroup |

### 2.1 A4 결정 (사용자 선택)

- user-ui overlay 신설: 렌더러가 user-ui overlay도 받도록 바꿨다(`lib/agent_policy/core.py`의 `OVERLAY_PROJECTS`).
- 구조만 지금, 문서는 병합 후: `acpRoutes` 문서는 ACP 작업이 `sy-main`에 병합된 뒤 등록하기로 했다. 이후 `aa5a474`에서 등록됐다.
- `ui-library` 스킬에 "두 프로젝트 모두 overlay를 둘 수 있다", "공용 자산 등록은 기준 branch에 병합된 뒤 진행한다"를 적었다. audit가 소비자 경로를 확인하기 때문이다.

### 2.2 세션 초안과 코드가 달랐던 점

초안을 옮기기 전에 props 타입과 export 이름을 실제 코드와 대조했고, 다르면 코드를 따랐다.

- A2: 초안의 `DateTimePicker mode="range"`는 `c97db1b`에서 없어졌고 별도 컴포넌트 `DateTimeRangePicker`가 생겼다. `DateTimeRangeValue`의 import 경로, `TimeField.Root` 사용, `calendarTime` 사용처(지금은 없음)도 초안과 달랐다.
- A3: 인계 문서는 EC 4화면이라고 했지만 판매자 화면은 11-15에 일괄 처리가 제거됐다. 실제 사용처 3화면으로 적었다.
- A6: 초안의 "색은 `--accent`만 참조한다"는 틀렸다. `choice-card-group`은 HeroUI가 아니라 react-aria-components를 직접 감싸므로 대상에서 뺐다. 확인하지 않은 "약 7KB gzip"은 넣지 않았다.

### 2.3 함께 바꾼 테스트

- `tests/test_rendering.py::test_user_ui_overlay_renders_only_for_user_ui`(신규): 임시 overlay로 user-ui 렌더 경로를 검증한다. 수정 전 실패, 수정 후 통과.
- 기존 overlay 테스트는 두 프로젝트를 모두 돌게 했다. 자리표시자 검사가 JSX 예시의 `={{ … }}`를 잘못 잡아서 audit와 같은 `{{대문자_이름}}` 패턴으로 바꿨다.

## 3. B. 여러 세션에서 반복된 개선 제안

조사 당시 표(반복 횟수는 두 프로젝트 합산)다. 번호는 이후 상세 설명 때 B1~B15로 다시 붙였다.

| 제안 | 반복 | 당시 판정 |
|---|---|---|
| 병합 뒤나 긴 대기 전에 handoff하고 새 세션으로 전환 | 25 | 부분 반영 |
| 하위 에이전트가 세션 문서를 절 단위로 읽기 | 23 | 부분 반영 |
| Publisher에 Figma MCP를 상시 연결하지 않기 | 18 | 미반영 |
| Planner·Watcher에 Edit 도구 부여 | 15 | 부분 반영 |
| 역할 정의 첫 줄 "AGENT_POLICY.md를 먼저 읽고" 제거 | 14 | 미반영 |
| guard 대체 경로(scratchpad, 바이너리 자산 반입) | 10 | 미반영 |
| 실제로 실행 가능한 테스트 명령 등록 | 9 | 미반영 |
| 스킬 근거를 실행 위치가 아니라 읽은 경로 기준으로 판정 | 9 | 부분 반영 |
| 셸 명령 형태 규칙을 역할 지시문에 넣기 | 8 | 부분 반영 |
| 독립 Read·grep을 한 응답에 묶어 호출 | 8 | 미반영 |
| 검색은 `grep -l`로 파일부터 좁히기 | 7 | 미반영 |
| 보호 실행기 Git 명령 형태 명시 | 7 | 부분 반영 |
| 큰 구현을 묶음별로 나눠 배정 | 6 | 미반영 |
| `board`·`board-set` 출력 축소 | 5 | 미반영 |
| 같은 worktree에 열린 작업이 둘 이상일 때 판정 | 5 | 미반영 |

## 4. C. 1~3회만 나온 제안 (처리하지 않음)

- `tsconfig.tsbuildinfo`를 정리 범위에 추가
- 여러 cleanup·승인을 한 번에 묶기
- Git 차단 메시지에 `write-recovery` 복구 명령 안내
- 계약 변경 점검 체크리스트(DTO·parser·fixture)
- cherry-pick 대체 경로
- 사용자 검토 요청 보고에 worktree·branch·검증 명령 포함
- 실행 중인 Planner에 범위 추가 금지
- 인증 QA 절차
- portfolio 사례 frontmatter

이 밖에 코드로 확인하지 못해 판정하지 못한 항목이 약 10건 있었다. 목록은 남기지 않았다.

## 5. 검증과 한계

- 커밋 직전 전체 테스트 487개 통과, audit 세 대상 PASS. 이 시점부터 새 inject 세션을 다시 시작할 수 있었다.
- 브라우저로 화면을 확인한 항목은 없다. 각 스킬에 코드·설치본 기준으로 확인했다고 적었다.
- 조사 보고에서 `acpRoutes`가 "이미 `sy-main`에 있다"고 한 것은 잘못이었다. `git branch --contains`에 빈 인자가 들어간 결과였고, 실제로는 커밋 전이었다.
