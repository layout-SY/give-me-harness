---
name: component-table-card
description: {{PROJECT_NAME}}의 공용 표 카드 TableCard(src/shared/ui/table-card) 사용 및 수정 가이드. 목록 표를 카드로 감쌀 때, 상태 탭·요약(총 N건)·툴바를 붙일 때, 카드 안 표의 머리·셀 정렬과 카드 밖 제목 배치를 정할 때 사용.
---

# TableCard

2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 대상

- `{{PATH:admin-ui:shared.ui.table-card.table-card}}` (기본 export `TableCard`, type export `TableCardTabs`)
- `{{PATH:admin-ui:shared.ui.table-card.table-card-css}}`
- 함께 쓰는 자산: 공용 `Table`(`table` 문서), 열 정렬 class(`{{PATH:common:shared.ui.table.table-css}}`, `table` 문서 "열 정렬 class"), 상태 탭 `FilterTabs`(`~/shared/ui/filter-tabs/filter-tabs`)

```ts
import TableCard, { type TableCardTabs } from "~/shared/ui/table-card/table-card";
```

index 파일은 없다.

## 계약

```ts
export interface TableCardTabs<TKey extends string = string> {
  items: ReadonlyArray<FilterTabItem<TKey>>; // ~/shared/ui/filter-tabs/filter-tabs
  selectedKey: TKey;
  onChange: (key: TKey) => void;
}
```

| prop | 기본값 | 설명 |
| --- | --- | --- |
| `tabs` | 없음 | `TableCardTabs<TKey>`. 주면 카드 맨 위에 `FilterTabs`(underline)를 그린다. **주지 않으면 탭을 그리지 않는다** |
| `tabsAriaLabel` | `"상태별 보기"` | 탭 목록(`role="tablist"`)의 `aria-label` |
| `summary` | 없음 | 툴바 왼쪽. 예: `총 <strong>N</strong>건`. `strong`은 굵은 gray-900 |
| `toolbarActions` | 없음 | 툴바 오른쪽 보조 동작(정렬·페이지 크기·일괄 동작). 항목은 각자 내용 폭이다 |
| `ariaLabel` | 없음 | `section[aria-label]`. 보이는 제목이 없는 목록의 영역 이름 |
| `children` | 필수 | 공용 `Table`. 카드 안 래퍼(`aria-busy` div 등)로 감싸도 된다 |

- `TKey` 제네릭이다. `RouletteCouponTab`·`UnusedFileFolderFilter` 같은 좁은 키 union은 `items`·`selectedKey`·`onChange`에서 `TKey`로 추론된다. 키 타입을 `string`으로 고정하면 좁은 union 키 화면의 `onChange`가 대입되지 않는다.
- 탭 선택 값·페이지·행 선택은 모두 호출부가 소유한다. 카드는 상태를 갖지 않는다.
- `className` prop은 없다. 화면별 덮어쓰기가 필요하면 카드를 감싸는 요소나 화면 루트 class 범위에서 `.table-card__table …`로 덮는다.

### 마크업

```
section.table-card[aria-label?]
├─ FilterTabs (tabs가 있을 때)          role="tablist", 방향키·Home·End roving tabindex
├─ div.table-card__toolbar (summary 또는 toolbarActions가 있을 때)
│  ├─ div.table-card__summary           summary가 없어도 빈 칸으로 남아 actions를 오른쪽에 둔다
│  └─ div.table-card__actions           toolbarActions가 있을 때
└─ div.table-card__table                children
   └─ p.cp-caption.table-card__message  (표 대신 넣는 안내 문단, 선택)
```

### 시각 규칙 (`table-card.css`)

- 카드: `--cp-card-bg`·`--cp-card-border`·`--cp-card-radius`, `overflow: hidden`.
- 툴바: 최소 높이 3.25rem, 안쪽 여백 `0.625rem 1.25rem`, 아래 구분선 `--clr-cool-gray-200`, 767px 이하에서 줄바꿈.
- 툴바 동작(`__actions`): flex 가로 나열, 간격 0.5rem. **항목 폭을 고정하지 않는다.** 버튼은 글자 폭이고 select는 `fitContent`로 가장 긴 문구 폭에 고정한다.
- 카드 안 표: `.table__wrapper` 테두리 없음, 머리 배경 `#f8f9fb`·높이 2.75rem, 머리 글자 0.75rem/600/gray-500, 셀 높이 4.5rem·여백 `0.75rem 1rem`·`--cp-body`·gray-900, 행 구분선 `--clr-cool-gray-100`, 마지막 행 구분선 없음.
- **머리 가운데, 셀 왼쪽 기본**이다. 머리 정렬은 카드가 덮지 않아 공용 `.table__th`(가운데)를 따른다. 셀 기본만 카드가 왼쪽으로 덮는다(카드 밖 공용 Table 셀 기본은 가운데).
  - 셀 정렬은 열 정의 `className`의 `col-center`·`col-right`·`col-amount`·`col-muted`로 바꾼다(`table` 문서 "열 정렬 class"). 그 선택자(0,3,0)가 카드 셀 규칙(0,2,0)보다 우선한다.
  - 값 없음 셀(`is-empty-value`)은 카드 안에서도 가운데다(`table` 문서 "값 없음 셀").
  - 예외: 시민참여 댓글 목록·활동 로그 화면은 사용자 결정으로 화면 CSS가 머리를 왼쪽으로 둔다(`{{PATH:admin-ui:pages.cp-comment.ui.cp-comment-list-page-css}}`, `{{PATH:admin-ui:pages.cp-activity-log.ui.cp-activity-log-list-page-css}}`, 선택자 `.{화면 루트} .table-card__table .table__th:not(.col-number)`, 0,4,0, index 열 제외). 새 예외는 사용자 결정 없이 더하지 않는다.
- 선택 열(`col-select`): 폭·최대 폭 3rem. 머리 체크박스는 열 가운데(여백만 0), 셀 체크박스는 왼쪽 들여쓰기 1.25rem(`padding: 0 0 0 1.25rem`, `text-align: left`). 그래서 머리 체크박스가 셀 체크박스보다 약 0.25rem 왼쪽에 놓인다(사용자 감수).
- index 열(`col-number`): 머리·셀 가운데, 여백 `5px 6px`. 폭 50px·흐림 0.3은 공용 규칙 그대로다.
- 상세 열기 동작 열(`is-open-detail-action-column`): 가운데.
- 페이지네이션: 표와의 간격은 공용 `.table > .pagination`(margin-top 1rem)이고 카드는 구분선 없이 `padding: 0 1rem 1rem`만 준다.
- 빈 결과(`NoResults`): `padding: 3rem 1rem`.
- 안내 문단(`.table-card__message`): `margin: 0; padding: 1rem 1.25rem`(툴바와 같은 좌우 여백). **여백만 정의한다.** 글자 크기·색은 `cp-caption`을 함께 붙여 쓴다.

## 사용 기준

- 목록 표는 이 카드로 감싼다. 표 카드 마크업(`section` + 툴바)을 화면에서 다시 만들지 않는다.
- 카드 안에는 제목·설명 자리가 없다. 보이는 제목은 아래 "카드 밖 제목"을 쓴다.
- 상태 탭이 없는 목록은 `tabs`를 넘기지 않는다. 탭마다 목록 이름이 바뀌면 `ariaLabel`도 탭에 따라 바꾼다.
- 툴바
  - 비 EC 목록의 정렬·페이지 크기는 `toolbarActions`에 `ListToolbar`를 넣는다(공통 utils의 `list-query` 문서).
  - EC 목록 툴바의 `EcSelect`에는 `fitContent`와 `placeholder`를 함께 준다(`dropdown` 문서 "내용 폭 고정"). 화면 CSS로 툴바 항목 폭을 다시 고정하지 않는다.
  - 일괄 동작 묶음은 감싼 요소째 `toolbarActions`에 넣는다(아이템 목록 `item-list-view.tsx`의 `div.item-batch-status`).
- 정적 표(페이지 이동 없음)의 페이지네이션 숨김은 카드가 하지 않는다. `table` 문서 "내장 페이지네이션"을 따른다.
- 표가 아닌 내용(오류 caption, 재시도 `ActionBar`, `DefinitionList`)은 카드 밖 바로 아래에 둔다. 표 자리를 대신하는 안내 문단(예: 회의 미선택)만 카드 안 `<p className="cp-caption table-card__message">`로 `children`에 넣는다.

```tsx
const totalSummary =
  activeLoad.isFailed || activeTotal === undefined ? undefined : (
    <>
      총 <strong>{activeTotal.toLocaleString("ko-KR")}</strong>건
    </>
  );

<TableCard
  ariaLabel={COUPON_TAB_TEXT[activeTab].title}
  tabs={{ items: COUPON_TAB_ITEMS, selectedKey: activeTab, onChange: tab.onChange }}
  tabsAriaLabel="쿠폰 목록 구분"
  summary={totalSummary}
  toolbarActions={<ListToolbar control={toolbar} idPrefix="roulette-coupon-list" />}
>
  <Table … />
</TableCard>;
```

- 위는 룰렛 쿠폰 화면(`{{PATH:admin-ui:pages.event-roulette-coupon.ui.roulette-coupon-view}}`)을 줄인 예다. 탭 키는 `RouletteCouponTab` union이고, 탭마다 목록 이름이 바뀌어 `ariaLabel`도 탭에 따라 바꾼다.
- 탭이 있는 카드는 확인 기준 4곳이다(`git grep -n -E "^ +tabs=" -- src`: 판매자 상품·문의, 룰렛 쿠폰, 미사용 파일).
- 사용처를 다시 셀 때: `git grep -l "ui/table-card/table-card" -- src`(확인 기준 63개 파일), `git grep -c "<TableCard" -- src`(합 64개 카드).

## 요약(`summary`)의 개수

- 개수를 아는 표는 `총 <strong>N</strong>건`을 둔다. 페이지 이동 표(응답 `total`)뿐 아니라 행 배열·요약 값으로 개수를 아는 정적 표에도 둔다. 개수는 controller가 이미 주는 값(`rows.length`·`items.length`·`totalCount` 등)을 View가 읽고, controller에 개수 필드를 더하지 않는다.
- 첫 조회 중이거나 조회에 실패해 개수를 모르면 숫자를 숨긴다. 정보성 문구가 있으면 문구만 남기고, 없으면 `summary`를 넘기지 않는다. 숨김 조건은 같은 화면 KPI의 `-` 조건과 맞춘다. 재조회 중에는 지금 행 수를 그대로 보인다.
- 탭 카드는 선택 탭의 행 수다. KPI 단위가 "개"여도 summary는 "건"이다.
- 정보성 문구(정의·경고·집계·정렬 기준)는 `summary`로 옮긴다. 개수와 함께면 `총 <strong>N</strong>건 · 설명`(예: 우편 발송 내역 `parcel-list-view.tsx`, No-show 내역 `vo-penalty-view.tsx`). 행 클릭·선택 안내 문구는 두지 않는다.
- 화면 동작 버튼에 딸린 경고·안내는 카드가 아니라 `PageHeader actions`에 버튼과 함께 묶는다(미사용 파일 화면 `unused-files-view.tsx`).

## 카드 밖 제목

- **화면 주 목록**: 보이는 제목을 두지 않는다. 영역 이름은 `ariaLabel`, 개수는 `summary`.
- **대시보드·통계·상세 구획**: `<section>` > `<h2 className="cp-section-heading">[아이콘] 제목</h2>` > `<TableCard>`(`ariaLabel` 없음). 오른쪽 동작이 있으면 `<div className="cp-section-heading cp-section-heading--split"><h2>제목</h2>{동작}</div>`. 제목 class 규칙은 `cp-section-heading` 문서가 다룬다. 예: `{{PATH:admin-ui:pages.ec-admin-dashboard.ui.ec-admin-dashboard-view}}`.
- 한 화면에 표 카드가 둘 이상 동시에 보이면 모두 구획 제목을 둔다. 예: `{{PATH:admin-ui:pages.vo-live-session.ui.vo-live-session-view}}`("현재 열린 회의"·"참여자 현황", 회의 미선택이면 `table-card__message` 안내).
- 구획 배치에서 오류 caption 등 표가 아닌 내용은 `section` 밖 형제로 두어 부모 flex 간격(`cp-page`·`cp-master-detail__master`의 `--cp-gap`)을 받는다. `MasterDetailLayout`의 `master`에는 fragment로 카드(또는 `section`)와 caption을 함께 넘긴다.

## 수정 규칙

- 머리 정렬은 공용 `.table__th` 한 곳에서 정한다. 카드·화면 CSS에서 머리 `text-align`을 다시 두지 않는다(선택 열 포함). 예외는 위 두 화면 CSS뿐이다. 다시 셀 때: `git grep -n -E "table__th[^,{]*\{" -- "*.css"`. 확인 기준에서 공용 `table.css`·`table-card.css` 밖의 규칙은 위 두 화면 규칙뿐이다.
- 셀 기본 정렬(왼쪽, 0,2,0)과 열 정렬 class(0,3,0)의 우선순위는 짝이다. 카드 셀 선택자를 더 구체적으로 바꾸면 `col-*`가 먹지 않는다.
- 공용 `table.css`의 예외 규칙(`.table__row:last-child`, `.table__th/td.col-number`, `.table__th/td.is-open-detail-action-column`)은 카드 행·셀 규칙과 명시도(0,2,0)가 같아 CSS 순서가 결과를 정한다. 빌드에서 `table-card.css`가 `table.css`보다 뒤에 오므로 카드는 "table.css 예외 유지" 절에서 같은 값을 0,3,0(`.table-card__table …`)으로 다시 둔다.
  - `table.css`의 이 값들을 바꾸면 `table-card.css` "table.css 예외 유지" 절도 같이 고친다.
  - `table.css`에 0,2,0 예외 규칙을 새로 더할 때 카드 행·셀 규칙과 같은 속성(`border-bottom`·`height`·`padding`·`font-size`·`color`·`text-align`)이면 카드 범위 규칙도 함께 더한다.
- 카드 안 페이지네이션에 `border-top`이나 위 padding을 다시 주지 않는다. 간격은 `table.css`가 정한다.
- `tabs` 미전달 시 탭을 그리지 않는 동작, `section[aria-label]` 위치, 툴바 노출 조건(`summary` 또는 `toolbarActions`)을 바꾸면 모든 목록 화면이 함께 바뀐다. 사용처를 전수 확인한다.
- 카드 안에 제목·설명 prop을 추가하지 않는다. 필요하면 사용자 결정을 다시 받는다.
- 화면 CSS로 카드 안 셀 색·정렬을 바꿀 때는 카드 셀 규칙(0,2,0)보다 구체적인 카드 범위 선택자를 쓴다. 예: 회원 통계 집계 전 행 `.table-card__table .user-statistics__row--future > .table__td`(0,3,0, `user.css`). 관리자 EC 범위 규칙(`.ec-admin-page .table-card__table …`)은 `widgets-ec-admin` 문서가 다룬다.
- `.table-card__message`에 글자 규칙을 넣으면 `cp-caption`과 겹친다. 글자를 바꾸려면 `cp-caption` 사용처 전체 영향을 먼저 본다.
- 옛 이름(`EcTableCard`, `~/widgets/admin-page-layout`의 `TableCard`, `.ec-table-card*`·`.cp-table-card*`, `ec-col-*`, `cp-col-title`)은 남아 있지 않고 별칭도 없다. 다른 branch에서 옛 이름을 쓴 코드를 병합하면 `TableCard`(prop 이름 같음)·`.table-card*`·`col-*`로 바꾸고 `cp-col-title`은 지운다(왼쪽이 기본).

## 함께 고칠 테스트

- 카드 자체 render 테스트는 없다(확인 기준 `git grep -l -E "TableCard|table-card" -- tests` 0건). 마크업·노출 조건을 바꾸면 화면에서 탭·툴바·빈 결과를 확인한다.
- 열 `className`을 비교하는 controller 테스트: `cp-survey-controller.test.mjs`, `cp-discussion-controller.test.mjs`, `cp-report-input-boundaries.test.mjs`, `item-form.test.mjs`. 열 정렬 class를 바꾸면 함께 고친다.
