---
name: component-required-mark
description: {{PROJECT_NAME}}의 공용 필수 표시 RequiredMark(빨간 `*`, aria-hidden) 사용 및 수정 가이드. 라벨·섹션 제목·직접 그린 라벨에 필수 `*`를 붙이거나 그 마크업·색을 바꿀 때 사용.
---

# RequiredMark

2026-12-17 user-ui `sy-main` `7c29ee6`(DTO 필수/선택 반영 `dto-required-fields` 병합)에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

결정 근거는 user-ui 작업 `dto-required-fields`의 결정이다. `FieldGroup`이 직접 그리던 `*` span과 `.cp-field__required` 스타일을 이 공용 컴포넌트로 옮겨 FieldGroup·SectionBlock·신고 사유·입장 코드 라벨이 함께 쓴다. 필수 입력에는 `aria-required`를 붙이고 `*`는 `aria-hidden`으로 둔다.

## 대상

- `{{PATH:user-ui:shared.ui.required-mark.required-mark}}`
- `{{PATH:user-ui:shared.ui.required-mark.required-mark-css}}`
- `{{PATH:user-ui:shared.ui.required-mark.required-mark-test}}`
- 의존: 없음(디자인 토큰 `--danger`만 쓴다)

## 공개 import

```tsx
import RequiredMark from "~/shared/ui/required-mark/required-mark";
```

## props와 동작 계약

| prop | 타입·기본값 | 동작 |
| --- | --- | --- |
| 없음 | - | 항상 같은 마크업을 그린다 |

- 출력: `<span class="cp-field__required" aria-hidden="true"> *</span>`(앞 공백 1칸 + `*`). FieldGroup이 직접 그리던 마크업과 글자 단위로 같다.
- 스타일: `required-mark.css`의 `.cp-field__required { color: var(--danger); }`. 글자 크기·굵기는 부모(라벨·제목)를 따른다.
- 화면 읽기: `aria-hidden`이라 낭독하지 않고 접근 가능한 이름에도 들어가지 않는다. 필수 여부는 입력 쪽 `aria-required`가 알린다. RequiredMark는 `aria-required`를 붙이지 않는다.
- 표시 여부는 호출처가 정한다. 컴포넌트에 `required` 같은 boolean prop이 없으므로 `{required && <RequiredMark />}`로 쓴다.

## 사용 기준과 예시

- 입력 라벨: `{{PATH:user-ui:shared.ui.field-group.field-group}}`(`FieldGroup`)의 `required`를 쓴다. 내부에서 RequiredMark를 그리므로 직접 import하지 않는다.
- 섹션 제목이 라벨 역할을 하는 입력(라벨이 없는 칩 묶음 등): `SectionBlock`(같은 카탈로그의 `component-section-block`)의 `required`를 쓴다. 내부에서 RequiredMark를 그린다.
- FieldGroup·SectionBlock을 쓸 수 없는 직접 그린 라벨·제목에만 RequiredMark를 import한다. 라벨 텍스트 바로 뒤, 같은 요소 안에 둔다.
- 필수 값은 JSX 리터럴로 쓰지 않고 schema 모듈의 필수 맵(`*_REQUIRED`, 공통 utils 카탈로그의 `util-required-fields`)에서 가져온다.

```tsx
// 직접 그린 라벨(입장 코드 화면 RoomCodeEntryPage의 형태)
<label className="vo-detail-section__title" htmlFor={inputId}>
  입장 코드
  {isCodeRequired && <RequiredMark />}
</label>
<TextInput id={inputId} {...(isCodeRequired ? { "aria-required": true } : {})} />
```

- 사용처: 확인 명령 `git grep -l "required-mark/required-mark" -- src`. 확인 기준 결과는 4개 파일이다.
  - `{{PATH:user-ui:shared.ui.field-group.field-group}}`(라벨)
  - `{{PATH:user-ui:shared.ui.content.section-block}}`(제목)
  - `{{PATH:user-ui:features.citizen-participation.ui.report.ReportPopup}}`(신고 사유 라벨 `#report-reason-label`, 값 `COMMENT_REPORT_REQUEST_REQUIRED.category`)
  - `{{PATH:user-ui:features.meeting-reservation.ui.dir}}`의 `entry/RoomCodeEntryPage.tsx`(입장 코드 라벨, 값은 View prop `isCodeRequired`. `{{PATH:user-ui:pages.meeting-reservation.ui.MeetingEntryRoute}}`가 `MEETING_CODE_REQUEST_REQUIRED.entryCode`를 넘긴다)
- 사용하지 않는 곳: 회의 예약 `parts/ReservationField.tsx`는 도메인 class `vo-field__required`의 자체 span을 유지한다. 필수 값만 맵으로 바꿨다.

## 수정 규칙

- 마크업(class·`aria-hidden`·앞 공백)을 바꾸면 FieldGroup·SectionBlock 출력이 함께 바뀐다. 아래 테스트의 기대 문자열과 `{{PATH:user-ui:pages.citizen-participation.ui.CitizenCommentRoutes-test}}`의 `.cp-field--report .cp-field__required` 선택자를 함께 고친다.
- `.cp-field__required` 규칙은 이 컴포넌트 CSS에만 둔다. `field-group.css`·`content.css`에 복제하지 않는다. 다른 파일에서 같은 class를 직접 쓰면 이 CSS가 로드된다는 보장이 없으므로 RequiredMark를 import해 쓴다.
- 색은 `--danger` 토큰만 쓴다. 새 색·크기 변형을 더하지 않는다.
- 화면 읽기용 "필수" 텍스트를 이 컴포넌트에 넣지 않는다(입력의 `aria-required`와 중복 낭독).

## 함께 고칠 테스트

- `{{PATH:user-ui:shared.ui.required-mark.required-mark-test}}`(node, `renderToStaticMarkup`): 출력 문자열 1건.
- `{{PATH:user-ui:shared.ui.field-group.field-group-test}}`: `LABEL_MARKUP`이 같은 span을 기대한다. RequiredMark 도입 때 수정 없이 통과했다.
- `{{PATH:user-ui:shared.ui.content.section-block-test}}`: `required` 유무 × `aside` 유무.
- 화면 회귀(`.cp-field__required` 존재·`aria-hidden`): `{{PATH:user-ui:features.ec.ui.EcPages-test}}`, `{{PATH:user-ui:features.ec.ui.checkout.EcCheckoutPage-test}}`.
- 화면 회귀(라벨 텍스트·선택자): `{{PATH:user-ui:pages.citizen-participation.ui.CitizenCommentRoutes-test}}`(`#report-reason-label`과 `.cp-field--report .cp-field__required`), `CitizenProposalWriteRoute.test.tsx`, `{{PATH:user-ui:pages.manage.ui.InquiryRoutes-test}}`, 해커톤 `HackathonApplyPage.test.tsx`·`HackathonSubmitPage.test.tsx`, 회의 예약 `entry/RoomCodeEntryPage.test.tsx`. 마크업을 바꾸면 이 테스트들의 기대도 함께 고친다.
- 빨간색 표시는 jsdom이 계산하지 않으므로 화면에서 확인한다.
