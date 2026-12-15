---
name: component-table
description: {{PROJECT_NAME}}의 공용 Table(src/shared/ui/table) 사용 및 수정 가이드. 컬럼 정의, 행 선택, 순번 열, 열 정렬 class, 값 없음 셀과 일시 셀 표시, sticky 열과 내장 페이지네이션(끄기 포함)을 다룰 때 사용.
---

# Table

"열 정렬 class"·"값 없음 셀"·"일시 셀"·"내장 페이지네이션" 절과 `emptyContent` `colSpan`은 2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다.

## 대상

- `{{PATH:common:shared.ui.table.table}}`
- `{{PATH:common:shared.ui.table.table-css}}`
- `{{PATH:common:shared.ui.table.index}}`
- `{{PATH:common:shared.ui.table.interface.columnDef}}`
<!-- 비활성 참조: src/shared/ui/table/hooks/useFetchAdapter.ts (사용처 없는 훅으로 제거됨) -->
- `{{PATH:common:shared.ui.table.utils.commonCell}}`
- `{{PATH:common:shared.ui.table.utils.resolveRowNumber}}`
- `{{PATH:admin-ui:shared.ui.table.utils.toTableSelection}}` (id 기준 선택 → `selection` 어댑터)
- `{{PATH:admin-ui:shared.ui.table.utils.isEmptyTableCell}}` (값 없음 셀 판정. `index.ts`로 공개하지 않는다)
- 일시 셀 helper: `{{PATH:admin-ui:shared.ui.date-time-text.render-whole-date-time-text}}`의 `renderWholeDateTimeText`(`date-time-text` 문서)

## 계약

제네릭 `TRow`를 받는 목록 표다.

| prop | 기본값 | 설명 |
| --- | --- | --- |
| `columns` | 필수 | `TableColumnDef<TRow>[]` |
| `rows` | 필수 | 표시할 행 |
| `isLoading` | 없음 | 로딩 중에는 빈 상태를 표시하지 않는다 |
| `emptyContent` | 없음 | 행이 없을 때 표 본문에 넣을 내용 |
| `showRowNumber` | `true` | 좌측 순번 열 표시 여부. false면 번호를 계산하지 않는다(`getRowNumber`도 부르지 않는다) |
| `getRowClassName` | 없음 | `(row, rowIndex) => string \| undefined` |
| `isRowSelected` | 없음 | 선택 행 표시. `aria-selected`로 반영된다 |
| `onRowClick` | 없음 | 전달하면 행이 클릭·키보드 조작 가능해진다 |
| `selection` | 없음 | `TableSelection<TRow>`. 전달하면 좌측에 다중 선택 체크박스 열을 표시한다 |
| `getRowNumber` | 없음 | `(row, rowIndex) => number \| null`. 행별 순번. 주면 `resolveRowNumber` 대신 이 값을 쓰고 `rowNumberOrder`보다 우선한다. null이면 그 행의 순번 칸을 비운다 |
| `rowNumberOrder` | 없음(= `"desc"`) | `"asc" \| "desc"`. 순번 방향. 지금 조회에 적용된 정렬 방향(`ListSortControl.direction`)을 넘긴다. `getRowNumber`를 주면 쓰지 않는다 |
| `page`, `itemCount`, `pageSize`, `pageCount`, `handler` | 없음 | 페이지네이션과 순번 계산에 쓰인다. 순번은 `itemCount`(전체 개수)·`page`·`pageSize`만 쓴다 |
| `showPagination` | `true` | 표 아래 내장 `Pagination` 표시 여부. 아래 "내장 페이지네이션" |

컬럼은 `kind`로 분기한다.

- `accessor`: `accessor({ row, rowIndex })` 값을 `commonCell`이 `type`에 맞게 렌더링한다.
- `action`: `commonCell`이 `type`과 `onOpenDetail`로 액션을 렌더링한다.
- `custom`: `cell(context)`를 직접 호출한다. `context`에 `row`, `rowIndex`, `column`, `itemCount`, `page`, `pageSize`, `rowsLength`가 담긴다.

동작에서 반드시 알아야 할 점은 다음과 같다.

- **페이지네이션이 내장이다.** `showPagination`이 `true`(기본)면 표 아래에 `Pagination`이 렌더링되며 값이 없으면 `page=1`, `pageCount=1`, 빈 핸들러로 동작한다. 별도로 페이지네이션을 붙이지 않는다.
- **빈 상태도 내장이다.** `isLoading`이 아니고 행이 없으면 `NoResults`가 렌더링된다(`showPagination`과 무관). `emptyContent`는 그와 별개로 표 본문 행에 들어간다. 둘을 같이 쓰면 두 개가 함께 보인다. `emptyContent` 행의 `colSpan`은 데이터 열 수에 선택 열(`selection`)과 순번 열(`showRowNumber`)을 각각 1씩 더한 값이다.
- 순번 열 값은 아래 "순번" 절의 규칙으로 계산한다. 번호 칸은 `#n`으로 표시하고(`title="#n"`, '#'은 `aria-hidden`), 번호가 null이면 칸만 남기고 비운다. 머리글은 `index`다.
- `onRowClick`이 있을 때만 `tabIndex=0`, `aria-selected`, Enter·Space 키 처리가 활성화된다.
- `sticky: "right"` 컬럼이 둘 이상이면 마지막에서 두 번째에 `is-sticky-right-secondary`가 붙는다.
- `column.dimAsId`는 `is-id-column` 클래스를 붙인다.
- `action` + `type === "open_detail"` 컬럼은 `is-open-detail-action-column`을 받는다.
- 데이터 td class 순서는 `table__td`, 열 `className`, `is-empty-value`, `is-id-column`, sticky class, `is-open-detail-action-column`이다. 열 `className`은 머리 th에도 붙는다.
- 표 머리는 모든 열이 가운데다(`.table__th`). 셀 기본 정렬은 카드 밖 표가 가운데, 표 카드(`TableCard`) 안 표가 왼쪽이다.

## 순번

확인 범위: 2026-12-14 admin-ui `sy-main` `30bb23a`(목록 index 방향 `list-index-desc` `a34e4c7`, 목록 API 응답 정리 `list-api-count-audit` 병합 뒤)의 `resolveRowNumber.ts`, `table.tsx`와 사용처를 읽어 확인했다.

```ts
resolveRowNumber(ctx: { rowIndex, itemCount?, page?, pageSize?, rowsLength?, order?: "asc" | "desc" }): number | null
```

| 단계 | 규칙 |
| --- | --- |
| 쪽 시작 위치 | `page`·`pageSize`가 있고 `pageSize > 0`이면 `(max(page, 1) - 1) * pageSize`. 그 밖은 0 |
| 내림차순(`order` 생략·`"desc"`) + 개수 있음 | `itemCount`가 0 이상 정수이면 `itemCount − 쪽 시작 위치 − rowIndex`. 1보다 작으면 `null`(서버 `total`이 실제 행보다 작게 온 비정상 응답) |
| 오름차순(`"asc"`) 또는 개수 없음 | `쪽 시작 위치 + rowIndex + 1`. `itemCount`가 없거나 0 이상 정수가 아니면 방향과 무관하게 이 식이다 |
| `rowsLength` | 받기만 하고 계산에 쓰지 않는다 |

- 기본 방향은 `"desc"`다. 페이지 목록 대부분이 서버 최신순이기 때문이다.
- 예(23건, 쪽 크기 10): 기본은 1쪽 23…14, 3쪽 3·2·1이다. `"asc"`나 `itemCount` 없음은 1쪽 1…10, 3쪽 21·22·23이다. 같은 정렬 기준에서 방향만 바꾸면 같은 항목은 같은 번호다.
- 쪽 정보 없이 `itemCount`만 있으면 `itemCount − rowIndex`다(`{ itemCount: 3 }` → 3, 2, 1).
- custom 셀 context는 `itemCount`·`page`·`pageSize`·`rowsLength`를 담지만 방향은 담지 않는다.

| 표의 종류 | 넘길 값 | 결과 | 예(확인 기준) |
| --- | --- | --- | --- |
| 정렬 선택이 있는 페이지 목록 | `page`·`pageSize`·`itemCount={응답 total}` + `rowNumberOrder={toolbar.sort?.direction}`(판매자 EC는 `sort.direction`) | 정렬 방향을 따른다 | 시민참여·이용 내역·우편·영상·VO·해커톤 목록 |
| 정렬 선택이 없는 페이지 목록(서버 최신순) | `page`·`pageSize`·`itemCount` | 기본 내림차순 | 회원 조회, 1:1 문의, EC 아이템·문의·입점 신청 |
| 순서가 오름차순으로 고정된 목록 | 위 값 + `rowNumberOrder="asc"`(근거 주석) | 1부터 | EC 카테고리(노출 순서), 아이템 카테고리, VO 현재 이용 현황 |
| 쪽 정보 없이 응답 개수만 있는 표 | `itemCount={응답 개수}`만 | 개수부터 내림차순 | 관리자 권한, NPC, 튜토리얼, 미사용 파일, EC 관리자 대시보드 최근 아이템, 판매자 대시보드 최근 주문 |
| 개수를 주지 않는 표·정적 표 | 아무것도 넘기지 않음 | 1부터 | 빌보드, 상세 하위 배열 |
| 행마다 규칙이 다른 표 | `getRowNumber` | 돌려준 값 | 소식(고정 공지 null), 이벤트 수령 로그(서버 번호) |

- `rowNumberOrder` 값은 controller가 `getListSortDirection`으로 만든 `ListSortControl.direction`이다(공통 utils의 `list-query` 문서). View는 정렬 문자열을 해석하거나 방향을 계산하지 않는다. 고정 순서 목록의 `"asc"`만 예외다.
- `itemCount`에는 응답의 전체 개수만 넘긴다. `rows.length`를 대신 넘기지 않는다. 개수를 주지 않는 표가 행 수 기준 역순이 되어 뜻이 바뀐다.
- 화면이 번호를 따로 그려야 하면(접근 이름 등) 공용 `resolveRowNumber`를 cell context로 부른다. 화면별 번호 식을 만들지 않는다. 예: 우편 발송의 받는 회원 선택 칸(`{{PATH:admin-ui:pages.parcel.ui.parcel-send-view}}`)은 null이면 번호 없이 "{닉네임} 회원 선택"이다.
- `getRowNumber`로 쪽을 넘겨도 이어지는 번호가 필요하면 호출부가 자기 기준의 순서를 `resolveRowNumber`에 넣는다. 예: 소식 `buildNewsRowNumbers`(`{{PATH:admin-ui:pages.cp-news.lib.cp-news-list-model}}`)는 고정 공지를 null로, 일반 공지를 일반 공지 안의 순서와 (총 건수 − 고정 건수)로 계산한다.
- 다시 셀 때: `git grep -l -E "rowNumberOrder=|rowNumberOrder:" -- src`. 확인 기준은 27개 파일(모두 page)이다.

## 다중 선택 (`selection`)

확인 범위: 2026-11-19 admin-ui `sy-main` `4ee1c23`의 `table.tsx`, `toTableSelection.ts`, `{{PATH:admin-ui:tests.table-selection-adapter-test}}`를 읽어 확인했다. 테스트는 실행하지 않았다.

`TableSelection<TRow>`는 `~/shared/ui/table`에서 type export된다. 선택 상태는 호출부가 소유한다.

| 필드 | 설명 |
| --- | --- |
| `isSelected(row, rowIndex)` | 행 체크 여부 |
| `onToggle(row, rowIndex)` | 행 체크박스 변경 |
| `isAllSelected` | 헤더 체크 상태. 호출부가 계산해 넘긴다 |
| `onToggleAll()` | 헤더 체크박스 변경 |
| `getRowLabel(row, rowIndex)` | 행 체크박스 `aria-label`은 `{label} 선택`이다 |
| `disabled` | 헤더·행 체크박스를 모두 비활성 |
| `isSelectable(row, rowIndex)` | false인 행 체크박스 비활성. 생략하면 모든 행이 선택 가능 |

- 헤더 체크박스 `aria-label`은 "현재 페이지 전체 선택"이다. 선택 가능한 행이 없으면 비활성이고 체크되지 않는다.
- Table은 `isAllSelected`를 다시 계산하지 않는다. `isSelectable`을 주면 호출부가 선택 가능한 행만 기준으로 계산해야 한다.
- 체크박스 셀은 클릭·키 이벤트 전파를 막는다. `onRowClick`과 함께 써도 행 열기가 일어나지 않는다.
- `selection`이 있으면 `emptyContent` 행의 `colSpan`이 1 늘어난다.
- 행 선택 표시용 `isRowSelected`(`aria-selected`)와는 별개다.

### `toTableSelection` 어댑터

```ts
toTableSelection({ selection, rows, getRowId, getRowLabel, isRowSelectable, disabled }): TableSelection<TRow>
```

- `selection`은 `{ isSelected(id), onToggle(id), onToggleAll() }`(`TableSelectionSource`)다. `useListSelection` 결과나 화면 controller의 선택 계약을 그대로 넘긴다.
- `getRowId`가 null을 돌려주는 행은 체크되지 않고 토글을 넘기지 않으며 전체 선택 계산에서 빠진다. 체크박스 활성 여부는 `isRowSelectable`이 정한다.
- `isAllSelected`는 지금 `rows` 중 id가 있고 `isRowSelectable`이 false가 아닌 행이 모두 체크인지로 계산한다. 그런 행이 없으면 false다.
- `isRowSelectable`은 Table `isSelectable`로, `onToggleAll`·`getRowLabel`·`disabled`는 그대로 넘긴다.
- `isRowSelectable`을 주면 `selection`의 전체 토글도 같은 행을 대상에서 빼야 한다. `useListSelection`에서는 그 행을 `items`에서 빼거나 `canSelect`로 막는다.

사용처는 EC 상품·주문·관리자 문의 목록 View, 아이템 목록 일괄 상태 변경(`{{PATH:admin-ui:pages.item.hook.use-item-list-batch-status}}`), 이벤트 아이템 검색 팝업(`{{PATH:admin-ui:widgets.event-admin.ui.item-search-popup}}`)이다. 이전 `{{PATH:admin-ui:widgets.ec.dir}}`의 EC 전용 `toTableSelection`은 삭제됐다.

## 열 정렬 class

열 정의 `className`에 붙인다. 정의는 `table.css` "열 정렬 class" 절이고 표 카드 안팎에서 뜻이 같다. Table이 같은 class를 머리와 셀에 함께 붙이지만 **셀 정렬만 정한다.** 머리는 모든 열이 공용 `.table__th`(가운데)다.

| class | 셀(td) |
| --- | --- |
| `col-center` | 가운데 |
| `col-right` | 오른쪽 |
| `col-amount` | 오른쪽, 굵게(700), `tabular-nums`, 줄바꿈 없음 |
| `col-muted` | `--clr-gray-500` |

- 선택자는 `.table .table__td.col-*`(0,3,0)라 표 카드 셀 기본(`.table-card__table .table__td`, 0,2,0)보다 우선하고 CSS import 순서와 관계없다.
- 카드 밖 표는 셀 기본이 가운데라 `col-center`는 효과가 없다.
- 사용 기준: 상태 배지·분류 배지·버튼·여부·상태 글자·"열기" 같은 링크형 동작 열 `col-center`, 수량·숫자·기간·시간의 양·포인트 `col-right`, 금액 `col-amount`. 일시·텍스트 열은 지정하지 않는다. 텍스트 열에 정렬 class를 더하는 것은 사용자 요구가 있을 때다(예: 아이템 카테고리 "상위 카테고리" 열 `col-center`).
- 일시 열에는 `col-muted`를 쓰지 않는다. 글자 전체가 gray-500이 되어 아래 "일시 셀"의 시간 흐림이 보이지 않는다.
- 머리 왼쪽 정렬 예외는 시민참여 댓글 목록·활동 로그 두 화면 CSS뿐이다(`table-card` 문서 "시각 규칙").
- 사용처를 다시 셀 때: `git grep -l -w "col-amount" -- src`처럼 class별로 센다. 확인 기준 `col-center` 52·`col-right` 26·`col-amount` 15·`col-muted` 12개 파일이고, 각각 공용 정의·주석 파일 3개(`table.css`, `table-card.css`, `table-card.tsx`)를 포함한다.

## 값 없음 셀

셀 전체가 값 없음 표시이면 Table이 데이터 td에 `is-empty-value`를 붙이고, `table.css`의 `.table .table__row .table__td.is-empty-value`(0,4,0)가 열 정렬 class와 카드 셀 왼쪽보다 우선해 가운데로 둔다. 정렬만 바뀌며 `col-amount`의 굵기·`tabular-nums`·줄바꿈 없음과 `col-muted` 색은 그대로다. props·보이는 글자는 바뀌지 않는다.

| 열 | 판정 |
| --- | --- |
| `accessor` `text` | `null`·`undefined`·`""` 또는 앞뒤 공백을 뺀 값이 `"-"`·`"—"` |
| `accessor` `date` | 값이 falsy이거나 `formatKstDate`가 `"-"` |
| `accessor` `status` | `value.status`가 비어 `StatusBadge`가 `"-"`를 그림 |
| `accessor` `category`·`author`·`numbering_text` | 판정하지 않음 |
| `custom` | `cell()` 반환값이 문자열이고 앞뒤 공백을 뺀 값이 `"-"`·`"—"`. ReactNode는 판정하지 않음 |
| `action`, 선택 열, 순번 열, `emptyContent` 행 | 붙지 않음 |

- 판정 util은 `isEmptyTableCell.ts`의 `TABLE_EMPTY_CELL_TEXTS`(`["-", "—"]`), `isEmptyTableCellText`, `isEmptyAccessorCellValue`다. `table.tsx`와 테스트만 import한다.
- `accessor`는 값을 한 번 구해 `commonCell`과 판정에 함께 쓰고, `custom`은 반환값을 한 번 구해 판정한 뒤 "일시 셀" 처리로 그린다.
- 호출부 규칙
  - **`custom` 셀이 JSX를 반환하면 판정하지 않는다.** 값이 없을 때 가운데로 두려면 감싸는 마크업 없이 `"-"` 문자열을 반환한다. 예: 관리자 주문 목록 상품 명 열(`ec-admin-order-list-columns.tsx`)
    ```tsx
    cell: ({ row }) =>
      row.productName ? (
        <span className="ec-cell-lines__primary ellipsis" title={row.productName}>
          {formatText(row.productName)}
        </span>
      ) : (
        formatText(row.productName)
      ),
    ```
  - 두 줄 칸 안의 한 줄 `"-"`처럼 셀 일부만 값 없음인 경우는 대상이 아니다.
  - 편집 표에서 `[data-empty]` 표식을 단 JSX 셀은 화면 CSS로 가운데를 둔다(우편 발송 품목 이름 `parcel.css`, 룰렛 보상 이름 `event-roulette.css`).
  - 값 없음 표시 글자를 새로 만들지 않는다. `"-"`·`"—"` 밖의 글자("없음" 등)는 판정되지 않는다. 글자를 늘리려면 `TABLE_EMPTY_CELL_TEXTS`와 테스트를 함께 고친다.

## 일시 셀

- `accessor` `text` 셀과 `custom` 셀이 반환한 값은 `renderWholeDateTimeText`로 그린다. 값 전체가 일시·기간 표시 문자열(`YYYY-MM-DD, HH:mm[:ss]` 또는 양쪽 모두 그 형식인 `A ~ B`)이면 `DateTimeText`로 그려 시간 조각만 `--clr-gray-500`이 된다. 그 밖의 값(날짜만, `"-"`, 일부만 일시인 문장, 숫자, ReactNode)은 그대로다. `date`·`numbering_text`·`status` 등 다른 `type`은 대상이 아니다.
- 마크업: `text` 셀은 `span.ellipsis[title=원문]` 안에, `custom` 셀은 td 바로 아래에 `span.date-time-text`가 들어간다. 보이는 글자와 읽기 순서는 원문과 같다.
- 일시 열은 `formatKstDateTime`·`formatDateTime` 같은 포맷 결과 문자열을 그대로 반환하고 `DateTimeText`로 다시 감싸지 않는다. 두 줄 셀처럼 조합 마크업을 반환하는 `custom` 셀은 감지되지 않으므로 호출부가 `DateTimeText`를 직접 쓴다.

## 내장 페이지네이션

- 표 아래 `Pagination`은 `.table > .pagination`(`margin-top: 1rem`)으로 표(또는 빈 결과)와 1rem 떨어지고 구분선이 없다. 표 카드 안에서는 카드가 `padding: 0 1rem 1rem`만 더한다.
- `showPagination={false}`면 `Pagination` 요소를 렌더하지 않는다. `page`·`pageSize`·`itemCount`는 순번과 custom 셀 context에 계속 쓰이고, `NoResults`도 그대로 보인다.
  - 고정 개수만 보이는 요약 표에만 쓴다. 확인 기준 사용처는 대시보드 "기기 OS 분포"·"아이템 판매 순위"(서버 순서 앞 5개, `{{PATH:admin-ui:pages.dashboard.ui.dashboard-view}}`)다. 행 수 자르기는 Table이 하지 않고 호출부 controller 변환이 맡는다.
  - 서버 페이징 목록은 끄지 않는다. 그 밖의 정적 표는 기본값을 두고 화면 래퍼 CSS의 `.pagination { display: none }`으로 숨긴다(확인 기준 EC `.ec-table-static`, 설문 결과, 룰렛 보상, 해커톤 결과 공개 요약, 메뉴 관리 그룹 표). 다시 셀 때: `git grep -n -A1 "\.pagination {" -- "*.css"`에서 `display: none`인 화면 규칙(확인 기준 5개).
- 스크롤 래퍼 `.table__wrapper`는 `overflow-x: auto`와 함께 `overscroll-behavior-y: auto`를 둔다. 전역 리셋 `_default.css`가 모든 요소에 `overscroll-behavior-y: none`을 주므로 이 값이 없으면 표 위 세로 wheel이 문서 스크롤로 이어지지 않는다. 페이지네이션 쪽 같은 처리는 `pagination` 문서가 다룬다.

## 사용 기준

- 목록 화면은 이 컴포넌트를 재사용한다. 표 마크업을 직접 작성하지 않는다.
- 화면정의서에 순번 열이 없으면 `showRowNumber={false}`를 전달한다. 확인 기준에서 끄는 표는 순위 열이 순번을 대신하는 표(대시보드 아이템 판매 순위, EC 관리자 매출 현황, 판매 요약 상위 상품, 해커톤 결과 공개 순위 요약)와 룰렛 보상 표다(`git grep -n "showRowNumber={false}" -- src`).
- 열 정렬은 열 `className`의 열 정렬 class로만 정한다. 표 마크업이나 화면 CSS로 열 정렬·머리 정렬을 다시 만들지 않는다.
<!-- useFetchAdapter가 실제로 존재하는 브랜치에서만 서버 페이징에 함께 사용한다. -->
- 셀 표현이 `commonCell`의 `type`으로 표현되면 `custom` 대신 `accessor`를 쓴다.
- 목록 다중 선택은 `useListSelection` + `toTableSelection` + `selection` 조합을 쓴다. 체크박스 열을 컬럼으로 직접 만들지 않는다. 쪽 이동으로 선택을 풀지 않고 비우는 시점은 호출부가 정한다(`use-list-selection` 스킬 참고).

## 수정 규칙

- 내장 페이지네이션과 내장 `NoResults`를 제거하면 모든 목록 화면이 함께 깨진다. 변경 전 호출부를 전수 확인한다.
- `showPagination` 기본값 `true`를 바꾸지 않는다. 모든 목록 화면의 페이지네이션이 사라진다. 렌더 조건을 `handler`·`pageCount` 유무 같은 암묵 판정으로 바꾸지 않고, 끄는 것은 호출부가 `showPagination={false}`로 명시한다.
- 화면 CSS에서 `.pagination`에 padding·border를 다시 주지 않는다. 표와의 간격은 `.table > .pagination` 한 곳에서 정한다.
- `.table__wrapper`의 `overscroll-behavior-y: auto`를 지우면 표 위에서 페이지 세로 스크롤이 막힌다. 표를 감싸는 새 `overflow-x` 래퍼를 만들 때도 같은 값을 준다.
- 열 정렬 class 선택자(0,3,0)와 표 카드 셀 기본(0,2,0)의 우선순위는 짝이다. `table.css`의 0,2,0 예외 규칙(`.table__row:last-child`, `col-number`, `is-open-detail-action-column`) 값을 바꾸면 `table-card.css` "table.css 예외 유지" 절도 같이 고친다(`table-card` 문서 "수정 규칙").
- 화면 CSS에서 td `text-align`을 0,4,0 이상으로 두면 값 없음 셀 가운데가 덮인다.
- 값 없음 판정 글자나 `type`별 규칙을 바꾸면 판정 util과 `commonCell`의 placeholder 규칙을 함께 맞추고 아래 테스트를 고친다. 일시 판정은 `renderWholeDateTimeText`에만 맡기고 Table 안에 별도 판정을 두지 않는다.
- 행 `key`가 `rowIndex`다. 정렬·필터로 순서가 바뀌는 화면에서 입력 상태를 셀에 보관하지 않는다.
- `resolveRowNumber`의 식·기본 방향·`null` 조건을 바꾸면 순번 열이 있는 모든 목록의 번호가 함께 바뀐다. 변경 전 사용처를 전수 확인하고 아래 테스트를 함께 고친다.
- 기본 방향 `"desc"`를 바꾸지 않는다. `rowNumberOrder`를 넘기지 않는 정렬 없는 목록(서버 최신순)의 번호가 모두 뒤집힌다.
- `rowsLength`를 번호 계산에 다시 쓰지 않는다. 개수를 주지 않는 표가 행 수 기준 역순이 된다.
- 반환 `null`은 "칸 비움"이다. 0이나 음수를 그리지 않는다. `resolveRowNumber`를 새로 부르는 곳도 `null`을 처리한다. '#'은 반환값에 넣지 않는다(숫자 계약).
- 방향은 view에서 계산하지 않는다. `Table`이 정렬 key 문자열을 받게 바꾸지 않는다. `TableCellContext`에 방향을 더하면 custom 셀 전체의 계약이 바뀌므로 사용자 결정을 먼저 받는다.
- `rowNumberOrder`는 선택 prop이라 정렬 목록 view가 빠뜨려도 타입이 잡지 못한다. 정렬 목록을 더하면 위 `git grep` 확인에 넣는다.
- sticky 보조 클래스 계산 규칙은 CSS와 짝이다. 한쪽만 바꾸지 않는다.
- `TableSelection` 필드나 `toTableSelection`의 전체 선택 계산을 바꾸면 사용처와 `{{PATH:admin-ui:tests.table-selection-adapter-test}}`를 함께 확인한다.

## 함께 고칠 테스트

- `{{PATH:admin-ui:tests.table-row-number-test}}`: `resolveRowNumber` 단위(기본 방향 쪽별, 쪽 크기 변경, `asc`, 방향만 바꿀 때 같은 번호, `itemCount` 없음·비정수, 쪽 정보 없음, 1 미만 null)와 렌더(`rowNumberOrder`, null 행 빈칸·열 수 유지, `getRowNumber` 우선, `showRowNumber=false`)
- `{{PATH:admin-ui:tests.table-index-cell-test}}`: 순번 칸 마크업(`#23`·`title="#23"`, `asc` `#1`, 쪽 정보 없이 `itemCount`만, 머리글 `index`)
- `{{PATH:admin-ui:tests.news-list-controller-test}}`: 소식 `getRowNumber` 경로(고정 공지 null, 일반 공지 이어지는 번호)
- 다중 선택: `{{PATH:admin-ui:tests.table-selection-adapter-test}}`
- `{{PATH:admin-ui:tests.table-pagination-test}}`: `showPagination` 기본·`true`·`false`·`false`+빈 행(`NoResults` 유지). HeroUI 루트 `data-slot="pagination"` 개수로 단언하므로 HeroUI 판올림 때 깨질 수 있다.
- `{{PATH:admin-ui:tests.table-empty-cell-test}}`: `TABLE_EMPTY_CELL_TEXTS`, `text`·`date`·`status` 판정, 판정하지 않는 `type`, custom 반환값.
- `{{PATH:admin-ui:tests.menu-management-view-test}}`: 공용 `Table`을 기본값으로 렌더해 td 마크업(`is-empty-value` 위치 포함)을 정확히 비교한다. td class 순서나 판정 범위를 바꾸면 깨진다.
- 일시 셀 판정: `{{PATH:admin-ui:tests.kst-date-util-test}}`(`splitKstDateTimeDisplay`). 셀 마크업을 단언하는 테스트는 없다.
- 열 정렬 class를 열 `className`으로 비교하는 테스트: `cp-survey-controller.test.mjs`, `cp-discussion-controller.test.mjs`, `cp-report-input-boundaries.test.mjs`, `item-form.test.mjs`.
