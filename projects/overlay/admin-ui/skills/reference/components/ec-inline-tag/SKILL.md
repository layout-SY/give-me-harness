---
name: component-ec-inline-tag
description: {{PROJECT_NAME}}의 EC 판매자·관리자 화면에서 짧은 라벨(긴급·택배사·배송 상태·공지 분류 등)을 작은 인라인 태그로 보여 주는 공용 CSS class `.ec-inline-tag`의 모양·배치 계약 재사용 및 수정 가이드. 태그가 flex 행에서 줄거나 줄바꿈되는 문제, modifier(`is-warning`·`is-danger`), 사용처 확인을 다룰 때 사용.
---

# EC 인라인 태그(`.ec-inline-tag`)

2026-12-14 `sy-main` `a6a8359`(판매자 문의 긴급 태그 `ec-inquiry-urgent-badge` 병합 `60ef6e0` 포함)에서 확인했다. 사용 전 현재 worktree의 정의와 사용처를 다시 확인한다.

## 경로와 사용 방법

- 정의: `{{PATH:admin-ui:widgets.ec.ui.ec-css}}`의 `.ec-inline-tag`(기본 규칙)와 modifier `.ec-inline-tag.is-warning`·`.ec-inline-tag.is-danger`. 확인 기준에서 주석 225-226행, 기본 규칙 227-243행, `.is-warning` 245-248행, `.is-danger` 250-253행이다.
- React 컴포넌트가 아니라 CSS class다. 공개 import는 `~/widgets/ec` barrel이다. `{{PATH:admin-ui:widgets.ec.index}}` 2행이 `./ui/ec.css`를 불러오므로, `~/widgets/ec`에서 무엇이든 import한 화면에서 class를 쓴다.
- `~/widgets/ec` slice(`{{PATH:admin-ui:widgets.ec.dir}}`)는 판매자·관리자 어느 영역에도 속하지 않는 공용 위치다(`{{PATH:admin-ui:tests.ec-boundary-test}}` 85-86행).

```tsx
import { formatText } from "~/widgets/ec";

<span className="ec-inline-tag">필수</span>
<span className="ec-inline-tag is-warning">{shipment.courierLabel}</span>
<span className="ec-inline-tag is-danger">긴급</span>
```

## 계약

| 항목 | 값 | 비고 |
| --- | --- | --- |
| 높이 | `height: 1.375rem` | 고정. 글자는 한 줄만 들어간다 |
| 여백 | `padding: 0 0.5rem` | |
| 내부 배치 | `display: inline-flex; align-items: center` | |
| 글자 | `font-size: 0.75rem; font-weight: 600; color: var(--clr-gray-600)` | |
| 배경·모서리 | `background-color: var(--clr-cool-gray-100); border-radius: 0.375rem` | |
| `.is-warning` | `color: #a17a00; background-color: var(--clr-warn-100)` | |
| `.is-danger` | `color: var(--clr-error-500); background-color: var(--clr-red-50)` | |
| flex 행 안 축소 | `flex-shrink: 0` | 기본 규칙 첫 묶음(228행). 부모가 flex 행이면 태그는 기준 크기(글자 전체 폭) 아래로 줄지 않는다 |
| 줄바꿈 | `white-space: nowrap` | 기본 규칙 글자 묶음 끝(239행). 최소 폭이 글자 전체 폭이 되어 표 열·세로 flex 등에서도 줄바꿈되지 않는다 |

- 두 선언을 두는 이유(규칙 위 주석 226행): flex 행에서 줄거나 음절 사이에서 줄바꿈되면 고정 높이 밖으로 글자가 넘쳐 세로 글씨처럼 보이므로, 줄지 않는 한 줄로 둔다(판매자 문의 목록 "긴급" 태그에서 보고됨).
- 두 선언이 들어가기 전에는 flex 행 안 태그가 한 음절 폭까지 줄 수 있었다(CSS 근거 판단, 브라우저 실측 없음).
- props·이벤트·접근성 계약은 없다. 태그 글자가 그대로 읽힌다. 아이콘이나 상태 점은 그리지 않는다.

```css
/* 작은 인라인 태그(안심번호·택배사 등)
   flex 행에서 줄거나 음절 사이에서 줄바꿈되면 고정 높이 밖으로 글자가 넘쳐 세로 글씨처럼 보이므로, 줄지 않는 한 줄로 둔다. */
.ec-inline-tag {
  flex-shrink: 0;

  height: 1.375rem;
  padding: 0 0.5rem;

  display: inline-flex;
  align-items: center;

  font-size: 0.75rem;
  font-weight: 600;
  color: var(--clr-gray-600);
  white-space: nowrap;

  background-color: var(--clr-cool-gray-100);
  border-radius: 0.375rem;
}
```

- 선언 위치는 같은 파일 관례를 따른다. 부모 flex 안 자기 배치 속성은 첫 묶음, `white-space`는 글자 묶음 끝에 둔다. 두 줄 주석은 이어지는 줄을 3칸 들여 쓴다.

## 사용 기준

- 짧은 라벨 전용이다(한두 단어). 줄지도 줄바꿈되지도 않으므로 긴 글자는 부모 밖으로 넘친다. 문장·긴 이름은 쓰지 않는다.
- 부모 행이 좁아질 수 있으면 형제 요소가 줄어들거나(`.ellipsis` 말줄임 등) 부모가 줄을 넘기도록(`flex-wrap: wrap`) 배치한다. 태그가 줄지 않으므로 형제와 부모 중 하나는 줄어들 수 있어야 한다.
- 사용처마다 태그 크기·색을 지역 규칙으로 덮지 않는다. 바꿔야 하면 공용 규칙을 고치고 아래 사용처를 모두 확인한다.

## 사용처(확인 기준, 7곳)

| # | 영역 | 위치 | 문구·modifier | 부모 배치 |
| --- | --- | --- | --- | --- |
| 1 | 판매자 | `{{PATH:admin-ui:pages.ec-inquiry.ui.ec-inquiry-list-columns}}` 17행 | "긴급" `is-danger` | 표 셀 `.ec-inquiry-title`(`inline-flex`) + 제목 `.ellipsis` |
| 2 | 판매자 | `{{PATH:admin-ui:pages.ec-inquiry.ui.ec-inquiry-detail-view}}` 99행 | "긴급" `is-danger` | `.ec-inquiry-question__title`(`flex` + `flex-wrap`) |
| 3 | 판매자 | `{{PATH:admin-ui:pages.ec-order.ui.ec-order-detail-view}}` 168행 | 택배사 `is-warning` | `.ec-tracking__number`(`flex`, 줄넘김 없음) → `.ec-tracking`(`space-between`, 줄넘김 없음) |
| 4 | 판매자 | `{{PATH:admin-ui:pages.ec-dashboard.ui.ec-dashboard-view}}` 132행 | 공지 분류("필수"·"업데이트") | `.ec-dashboard-notices__item`(`flex`), 지역 규칙 `flex-shrink: 0`(`{{PATH:admin-ui:pages.ec-dashboard.ui.ec-dashboard-css}}` 25-27행) |
| 5 | 관리자 | `{{PATH:admin-ui:pages.ec-admin-order.ui.ec-admin-order-detail-view}}` 170행 | 배송 상태 `is-warning` | `SectionCard` `actions`(`.section-card__actions`, `flex-shrink: 0`) |
| 6 | 관리자 | `{{PATH:admin-ui:pages.ec-admin-review.ui.ec-admin-review-detail-view}}` 103행 | "인증된 구매자" | `.ec-cell-lines`(세로 `flex`, `align-items: flex-start`) |
| 7 | 관리자 | `{{PATH:admin-ui:pages.ec-admin-review.ui.ec-admin-review-detail-view}}` 131행 | "경고 N회" 기본·`is-warning` | `.ec-admin-review-seller-meta`(`flex` + `flex-wrap`) |

- `.ec-inline-tag`를 덮는 지역 규칙은 4의 대시보드 규칙 하나다. 공용 규칙과 `flex-shrink: 0`이 겹치지만 결과가 같아 남겨 두었다.
- 확인 명령: `git grep -n ec-inline-tag -- src tests docs`. 확인 기준 결과는 11줄이다(위 사용처 7 + 대시보드 지역 규칙 1 + 정의 3: 227·245·250행). `tests`·`docs`에는 없다.

## 수정할 때 지킬 규칙

- 공용 규칙이다. 기본 규칙·modifier를 바꾸면 위 사용처 7곳(판매자 4·관리자 3)의 배치를 함께 확인한다. 특히 3(운송장 행)은 형제(운송장 번호, "배송 조회" 버튼)가 모두 줄지 않아 좁은 폭에서 행이 카드 밖으로 넘칠 수 있다.
- 높이는 고정이므로 글자가 두 줄이 되는 변경(줄바꿈 허용, 축소 허용)을 하지 않는다.
- class 이름·modifier 이름을 바꾸거나 없애면 사용처와 이 문서를 함께 고치고 중앙 문서 갱신을 인계한다.
- 사용처를 더하면 위 사용처 표에 행을 더한다.

## 함께 확인할 테스트

- CSS 값을 단언하는 테스트는 없다. 레이아웃은 테스트 환경이 계산하지 않아 수동 확인(폭 1280 → 1024 → 768 → 375px)으로 본다. 태그 computed width, 문의 목록 제목 열 최소 폭, 운송장 행 넘침 폭은 브라우저에서 실측하지 않았다.
- 마크업 불변 확인: `{{PATH:admin-ui:tests.ec-seller-api-test}}`(판매자 문의 목록·상세, 주문 상세 운송장, 대시보드 공지), `{{PATH:admin-ui:tests.ec-admin-api-test}}`·`{{PATH:admin-ui:tests.ec-admin-controllers-test}}`(관리자 주문 배송 상태, 리뷰 인증 구매자·경고 횟수).
- 영역 판정: `{{PATH:admin-ui:tests.ec-boundary-test}}` 85-86행(`~/widgets/ec`와 그 `ec.css`는 공용 위치).
