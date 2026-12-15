---
name: component-widgets-ec-admin
description: {{PROJECT_NAME}}의 관리자 EC 화면 공용 widget `~/widgets/ec-admin`(화면 props 계약 타입 6개와 공통 스타일 `ec-admin.css`) 사용 및 수정 가이드. 관리자 EC page의 필터·목록·모달 props 조합, `.ec-admin-page` 표 규칙, 대응 API가 없는 버튼의 비활성과 '준비 중' 라벨을 다룰 때 사용.
---

# 관리자 EC 공용 widget `~/widgets/ec-admin`

2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 경로와 공개 import

- slice: `{{PATH:admin-ui:widgets.ec-admin.dir}}`. 관리자 전용 영역이다. 판매자 센터(`ec-seller`, `ec-*` 판매자 page) 코드는 이 slice를 import하지 않고, 관리자·판매자 공용은 `~/widgets/ec`(`{{PATH:admin-ui:widgets.ec.dir}}`)를 쓴다. 영역 판정은 `{{PATH:admin-ui:tests.ec-boundary-test}}`가 검사한다.
- 진입점: `{{PATH:admin-ui:widgets.ec-admin.index}}`. 첫 줄에서 `./ui/ec-admin.css`를 불러오고 타입 6개만 `export type`으로 내보낸다.
- 타입 정의: `{{PATH:admin-ui:widgets.ec-admin.model.ec-admin-common-types}}`
- 스타일: `{{PATH:admin-ui:widgets.ec-admin.ui.ec-admin-css}}`
- 컴포넌트·함수·상수는 없다.

```ts
import "~/widgets/ec-admin"; // 관리자 공통 스타일. 타입만 쓰는 View도 이 줄로 스타일을 불러온다
import type { EcAdminKeywordFilter, EcAdminListBase, EcAdminSelectFilter } from "~/widgets/ec-admin";
```

## 사용처

관리자 EC page 8개(`{{PATH:admin-ui:pages.ec-admin-all-glob}}`: dashboard·seller·item·order·category·sales·inquiry·review)의 26개 파일이 import한다.

- View 14개(`ui/*-view.tsx`, 목록·상세·대시보드·매출 현황)가 `import "~/widgets/ec-admin";`로 스타일을 불러오고 루트에 `.ec-admin-page`를 붙인다.
- 타입은 각 page의 `model/*.types.ts`·`model/*.config.ts`(초기값)와 문의·매출 controller가 쓴다.
- 확인 명령: `git grep -l '~/widgets/ec-admin"' -- src`. 확인 기준 결과는 27개 파일이다(위 26개 + 진입점 자신의 주석 1줄).

## 계약: 타입

`EcSelectOption`·`EcDateRange`·`EcPagination`은 `~/widgets/ec`의 타입이다. 사용 파일 수는 `git grep -lw <타입> -- src`에서 widget 자신의 2개 파일을 뺀 값이다.

| 타입 | 형태 | 뜻 | 사용 파일 |
| --- | --- | --- | --- |
| `EcAdminSelectFilter` | `{ options: EcSelectOption[]; selectedKey: string \| null; onChange: (key: string \| null) => void }` | 드롭다운 필터. `selectedKey`가 `null`이면 전체·미선택 | 13 |
| `EcAdminKeywordFilter` | `{ searchBy?: EcAdminSelectFilter; value: string; onChange: (value: string) => void }` | 검색어 필터. 검색 기준 드롭다운이 있는 화면만 `searchBy`를 준다 | 7 |
| `EcAdminDateFilter` | `{ value: EcDateRange; onChange: (range: { startDate: string; endDate: string }) => void }` | 날짜 범위(`YYYY-MM-DD`). 문의·리뷰·매출 | 3 |
| `EcAdminSingleDateFilter` | `{ value: string; onChange: (value: string) => void }` | 단일 날짜(`YYYY-MM-DD`). `""`이면 미입력. 입점 검수 신청일·주문 일자·아이템 등록일 | 3 |
| `EcAdminListBase<TRow>` | `{ rows: TRow[]; isLoading; totalCount; pagination: EcPagination; pageSize: EcAdminSelectFilter; onExcelDownload: (() => void) \| null; onSubmit; onReset; onRowOpen: ((id: string) => void) \| null }` | 검색 필터 카드 + 표 카드 목록 화면의 공통 props | 6 |
| `EcAdminDialogBase` | `{ isOpen; isSubmitting; onClose; onSubmit }` | 제출형 모달의 공통 props. 카테고리 폼·입점 거절 | 2 |

단일 날짜 필터는 공용 `DatePicker`의 `clearable`로 그린다.

```tsx
control: <DatePicker label="주문 일자" value={orderedDate.value} clearable onChange={orderedDate.onChange} />,
```

## 계약: 스타일(`ec-admin.css`)

| 선택자 | 값 | 사용처 |
| --- | --- | --- |
| `.ec-admin-page .table-card__table .table__td` | `white-space: nowrap` | 관리자 page 전체. 고정 열 폭(`cp-col-*`) 없이 내용 기준 폭이고, 표가 카드보다 넓으면 공용 `.table__wrapper`가 가로 스크롤한다 |
| `.ec-admin-page .table-card__table .table__td .ellipsis` | `max-width: 20rem` | 아이템 명·상품 명·문의 제목·리뷰 내용·카테고리명. 전체 문구는 셀 `title`로 보인다 |
| `.ec-admin-category-list` | `min-width: 0; display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem` | 판매자 상세 "판매 카테고리"의 `CategoryBadge` 나열(`{{PATH:admin-ui:pages.ec-admin-seller.ui.ec-admin-seller-detail-view}}`). 표 셀에는 쓰지 않는다 |
| `.ec-admin-pending-label` | `padding: 0.0625rem 0.375rem; font-size: 0.75rem; font-weight: 500; color: var(--clr-gray-500); background-color: var(--clr-gray-100); border-radius: 9999px` | 비활성 버튼 안 "준비 중" 알약. 아래 "대응 API가 없는 동작" |
| `.ec-upload-box > .thumbnail .thumbnail__icon` | `width: 1.5rem; height: 1.5rem` | 카테고리 추가·수정 모달 업로드 박스의 빈 칸 아이콘(`{{PATH:admin-ui:pages.ec-admin-category.ui.ec-admin-category-form-dialog}}`). `Thumbnail` 기본 아이콘 크기(칸의 45%)를 덮는다 |

- 관리자 page View의 루트 class는 `cp-page ec-page ec-admin-page`다. 화면별 class를 더할 때는 그 뒤에 붙인다(`ec-admin-item-detail`, `ec-admin-review-detail`, `ec-admin-seller-detail`).
- 상태 표시는 공용 `StatusBadge`에 controller가 준 `{ code, label, tone }`을 넘긴다. 이 CSS에서 상태 색을 그리지 않는다. 코드 → 라벨·색 매핑은 공통 `reference/utils`의 관리자 EC 표시 매핑 문서(`util-ec-admin-display`)를 본다.
- 값이 없는 표시값은 controller가 `null`을 주고 View가 `~/widgets/ec`의 `formatText`·`formatWon`·`formatCount`로 "-"를 그린다.

## 사용 규칙: 대응 API가 없는 동작

미지원 안내 팝업이나 임시 mock으로 대신하지 않고 callback `null` + 비활성 버튼으로 표현한다.

1. View props 타입: 지금 대응 API가 없어 늘 없는 동작은 리터럴 `null` 타입으로 둔다(주문 상세 `onRefund: null`·`onCancel: null`, 아이템 상세 `onStatusChange: null`). 조건에 따라 있는 동작은 `(() => void) | null`·`((id: string) => void) | null`이다(`onExcelDownload`, `onRowOpen`, 문의 상세 `onOrderOpen`).
2. controller와 page config 초기값이 `null`을 준다.
3. View는 네이티브 `disabled`로 막는다. 대응 API가 없어 막은 상세 화면 동작은 이유를 버튼 이름 안에 `.ec-admin-pending-label` "준비 중"으로 함께 담는다.

```tsx
<Button className="secondary" fullWidth={false} disabled={!onStatusChange} onClick={onStatusChange ?? undefined}>
  <span className="ec-button-content">
    판매 상태 변경
    {!onStatusChange && <span className="ec-admin-pending-label">준비 중</span>}
  </span>
</Button>
```

- `.ec-button-content`는 `~/widgets/ec`의 스타일(`{{PATH:admin-ui:widgets.ec.ui.ec-css}}`, `inline-flex`·`gap 0.375rem`)이다.
- "준비 중" 라벨 사용처(확인 기준 4곳): 주문 상세 [환불하기]·[주문 취소](`{{PATH:admin-ui:pages.ec-admin-order.ui.ec-admin-order-detail-view}}`), 아이템 상세 [판매 상태 변경](`{{PATH:admin-ui:pages.ec-admin-item.ui.ec-admin-item-detail-view}}`), 문의 상세 [주문 상세 페이지로 이동](`{{PATH:admin-ui:pages.ec-admin-inquiry.ui.ec-admin-inquiry-detail-view}}`). 확인 명령: `git grep -n ec-admin-pending-label -- src tests`.
- 문의 상세는 라벨 분기만 남아 있다. controller가 주문 정보가 있으면 이동 함수를 주고(`onOrderOpen: data?.order ? onOrderOpen : null`) 주문이 없으면 버튼 대신 "연결된 주문이 없습니다."를 그리므로 지금 page에서는 라벨이 보이지 않는다.
- 라벨 없이 `disabled`만 쓰는 버튼: 목록 상단 [엑셀 다운로드](export API 없음), 아이템 목록 표 위 일괄 [판매 상태](`{{PATH:admin-ui:pages.ec-admin-item.ui.ec-admin-item-list-view}}`), 주문 상세 [송장 출력]·주문 요약 [수정](대상 기능·화면 없음).

## 수정할 때 지킬 규칙

- 타입을 더하거나 바꾸면 진입점의 `export type` 목록과 이 문서를 함께 고친다. 기존 필드를 바꾸면 위 사용 파일과 각 page controller가 함께 영향을 받는다.
- 스타일은 `.ec-admin-page` 범위 안이나 `ec-admin-` 접두사 class로만 더한다. 공용 `Table`·`TableCard`와 판매자 센터 화면에 영향을 주지 않는다.
- `.ec-admin-pending-label`의 수치는 판매자 센터의 `.ec-order-list__pending-label`(`{{PATH:admin-ui:pages.ec-order.ui.ec-order-css}}`)·`.ec-inquiry-list__pending-label`(`{{PATH:admin-ui:pages.ec-inquiry.ui.ec-inquiry-css}}`)과 같다. 한쪽을 바꾸면 나머지도 맞춘다. `ec-admin.css`의 블록 주석은 주문 목록 쪽만 적고 있다.
- `ec-admin.css` 각 블록 머리의 사용처 주석을 실제 사용처와 맞춘다.
- 판매자 전용 코드에서 import하지 않는다.

## 함께 고칠 테스트

- `{{PATH:admin-ui:tests.ec-boundary-test}}`: 관리자·판매자 영역 사이 import 금지. 이 slice는 관리자 영역이다.
- `{{PATH:admin-ui:tests.ec-admin-controllers-test}}`: 비활성 callback이 `null`이라는 controller 단언과 page·View SSR 표시 단언. "주문 상세 page는 미지원 알림 없이 controller를 View에 연결하고 [환불하기]·[주문 취소]는 비활성 + '준비 중'이다", "아이템 상세 View는 [판매 상태 변경]을 비활성 + '준비 중'으로…", "문의 상세 page는 주문 정보의 [주문 상세 페이지로 이동]을 controller 값으로 연결해 활성으로 그린다(D16)"(라벨이 없어야 한다).
- 판매자 쪽 라벨 수치를 함께 바꾸면 `{{PATH:admin-ui:tests.ec-seller-api-test}}`의 `ec-inquiry-list__pending-label` 단언도 확인한다.
