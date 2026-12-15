---
name: util-list-query
description: admin-ui의 공용 목록 조회 계약(src/shared/lib/list-query)과 표 카드 툴바 widget ListToolbar. 목록 controller의 정렬 선택지·정렬 방향·페이지 크기·툴바 초기화 계약과 표 index 방향 전달을 다룰 때 사용. user-ui에는 없다.
---

# 목록 조회 계약 `list-query`(admin-ui)

2026-12-14 admin-ui `sy-main` `30bb23a`(목록 index 방향 `list-index-desc` `a34e4c7`, 목록 API 응답 정리 `list-api-count-audit` 병합 뒤)에서 확인했다. **admin-ui 전용**이다. user-ui에는 이 폴더와 widget이 없으므로 같은 자산이 있다고 가정하지 않는다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

정렬 선택지·페이지 크기·툴바 widget 규칙은 2026-11 admin-ui 목록 필터 작업(`list-filter-swagger`)의 사용자 결정이고, 정렬 방향(`direction`)은 2026-12 `list-index-desc`의 결정(D11·D13·D14)이다.

## 경로와 공개 import

- 정렬·툴바 계약: `{{PATH:admin-ui:shared.lib.list-query.sort}}`
- 페이지 크기: `{{PATH:admin-ui:shared.lib.list-query.page-size}}`
- 공개 export: `{{PATH:admin-ui:shared.lib.list-query.index}}`
- 툴바 widget: `{{PATH:admin-ui:widgets.admin-page-layout.ui.list-toolbar}}`(기본 export `ListToolbar`), `{{PATH:admin-ui:widgets.admin-page-layout.ui.list-toolbar-css}}`

```ts
import {
  LIST_PAGE_SIZES,
  findListSortOption,
  getListSortDirection,
  isListPageSize,
  toListPageSize,
  type ListPageSize,
  type ListPageSizeControl,
  type ListSortControl,
  type ListSortDirection,
  type ListSortOption,
  type ListToolbarControl,
} from "~/shared/lib/list-query";
import { ListToolbar } from "~/widgets/admin-page-layout";
```

## 계약

```ts
type ListSortOption<TSort extends string = string> = {
  readonly key: string; // 첫 sort 값(주 기준). 목록 안에서 유일. URL에도 이 값
  readonly label: string;
  readonly value: readonly TSort[]; // 반복 sort query 순서(주 기준 → 보조 기준)
};
const findListSortOption: <TOption extends ListSortOption>(options: readonly TOption[], key: unknown) => TOption | undefined;

type ListSortDirection = "asc" | "desc";
const getListSortDirection: (primarySort: string | null | undefined) => ListSortDirection;

type ListSortControl = {
  readonly options: readonly ListSortOption[];
  readonly selectedKey: string; // 지금 조회에 적용된 정렬 key
  readonly direction: ListSortDirection; // selectedKey의 방향(필수)
  readonly onChange: (key: string) => void;
};
type ListPageSizeControl = { readonly options: readonly ListPageSize[]; readonly selected: ListPageSize; readonly onChange: (size: ListPageSize) => void };
type ListToolbarControl = { readonly pageSize: ListPageSizeControl; readonly sort?: ListSortControl; readonly onResetToolbar: () => void };

const LIST_PAGE_SIZES = [10, 20, 50] as const;
type ListPageSize = 10 | 20 | 50;
const isListPageSize: (value: unknown) => value is ListPageSize;
const toListPageSize: (value: unknown, fallback: ListPageSize) => ListPageSize;
```

- `findListSortOption`: `key`가 문자열이 아니거나 허용 밖이면 `undefined`다.
- `ListSortOption`의 `TSort`는 entity의 허용 정렬 타입으로 좁힌다. 좁힌 배열은 View 계약 `readonly ListSortOption[]`에 그대로 넘길 수 있다.
- `isListPageSize`: 숫자 10·20·50만 `true`다. 문자열 `"20"`은 `false`다.
- `toListPageSize`: 10진 숫자 문자열(`/^\d+$/`)은 숫자로 바꾸고, 숫자는 그대로 본 뒤 허용 값이면 그 값, 아니면 `fallback`이다. `"1e1"`·`"0x14"`·`" 20"`·빈 값·`null`은 `fallback`이다.

### `getListSortDirection`과 `direction`

| 입력 | 결과 |
| --- | --- |
| `",asc"`로 끝나는 문자열(`"createdAt,asc"`, `"id,asc"`) | `"asc"` |
| `",desc"`로 끝나는 문자열, `""`, `null`, `undefined`, 그 밖의 문자열 | `"desc"` |

- 구현은 `primarySort?.endsWith(",asc") ? "asc" : "desc"` 한 줄이다. 대소문자를 바꾸거나 공백을 지우지 않는다.
- 정렬 필드와 무관하게 정렬 값의 방향만 본다. 날짜 외 정렬(ID·결제금액)이나 기준 시각이 다른 정렬도 같다(D11).
- `ListSortControl.direction`은 지금 조회에 적용된 주 정렬(`selectedKey`)의 방향이다. controller가 `getListSortDirection(<selectedKey와 같은 값>)`으로만 만든다. 필수 필드라 빠뜨리면 반환 타입 검사에서 tsc가 잡는다.
- View는 이 값을 공용 `Table`의 `rowNumberOrder`로 넘기기만 한다. 순번 규칙은 admin-ui `reference/components`의 table 문서(`component-table`)를 본다.

## 동작 규칙

controller가 지키는 규칙이다. 사용자 결정이므로 결정 없이 바꾸지 않는다.

- 선택지 `key`는 첫 sort 값이다. 보조 `id`는 주 기준과 같은 방향으로 붙인다(`["createdAt,desc", "id,desc"]`). ID 단독 선택지는 두지 않는다.
  - 예외: 이용 내역(포인트·티켓)만 ID 단독 선택지 2개(ID 높은순 `["id,desc"]`, ID 낮은순 `["id,asc"]`)를 더 둔다(`{{PATH:admin-ui:pages.usage.model.point-usage-config}}`, 같은 폴더의 `ticket-usage.config.ts`). 다른 화면에 ID 단독 선택지를 더하려면 사용자 결정을 다시 받는다.
  - 판매자 EC 상품·주문은 보조 id 없이 단일 `sort` 문자열이다.
- 기본 정렬은 선택지 목록의 첫 항목이고 첫 조회부터 명시해 보낸다. sort는 반복 query다.
- 툴바 변경(`sort.onChange`, `pageSize.onChange`, `onResetToolbar`)은 즉시 조회하고 page를 1로 되돌린다. 허용 밖 key·size는 무시한다(`findListSortOption`, `isListPageSize`). 나머지 조건은 마지막으로 적용된 FilterBar 조건이며 미제출 입력은 버린다.
- FilterBar [검색]·[초기화]는 FilterBar 조건만 바꾸고 정렬·크기는 유지한다.
- `onResetToolbar`는 정렬을 화면(탭) 기본값으로, 크기를 화면 기본값으로 되돌린다. 항상 활성이다.
- 탭 전환은 크기를 유지하고 정렬을 그 탭 기본값으로 돌린다.
- 정렬 선택지 상수는 각 page의 `model/*.config.ts`에 `readonly ListSortOption<TSort>[]`로 둔다. page 사이 import 금지 때문에 같은 선택지가 두 config에 따로 있을 수 있다.
- 페이지 크기 기본값은 화면마다 다르다. 공용 상수에 기본값을 두지 않고 화면 config가 `ListPageSize` 타입으로 갖는다. URL query의 크기는 `toListPageSize(search.get("size"), DEFAULT_SIZE)`로 읽는다.
- 정렬이 없는 목록은 `toolbar`에서 `sort`를 생략하고 `pageSize`·`onResetToolbar`만 둔다. 표 번호는 기본 내림차순이다.

## 툴바 widget `ListToolbar`

| prop | 기본값 | 설명 |
| --- | --- | --- |
| `control` | 필수 | controller의 `toolbar`(`ListToolbarControl`)를 그대로 넘긴다 |
| `idPrefix` | 필수 | select id 접두사. 정렬 `<idPrefix>-sort`, 크기 `<idPrefix>-page-size`. 한 화면 안에서 툴바마다 달라야 한다. 관례는 `<화면>-list` |
| `children` | 없음 | 정렬 왼쪽에 두는 화면 전용 동작(예: 아이템 상태 일괄 변경) |
| `onBeforeChange` | 없음 | 정렬·크기·초기화가 controller에 알리기 직전에 한 번 부른다. 재선택(`-1`)이면 부르지 않는다. 미제출 필터 입력(draft)을 마지막 적용 조건으로 되돌릴 때 쓴다 |

- 순서는 [children] [정렬] [크기] [초기화]다. 정렬은 `control.sort`가 있을 때만 그린다.
- 문구와 접근성 이름: 정렬 select "정렬", 크기 select "페이지당 개수"와 항목 "N개씩 보기", 초기화 버튼 "초기화"(`title`은 정렬이 있으면 "정렬·페이지 크기 초기화", 없으면 "페이지 크기 초기화").
- 상태를 갖지 않는다. 선택 값·옵션·기본값은 모두 `control`이 소유한다. 같은 항목을 다시 고르면 `Dropdown`이 `-1`을 넘기고 widget은 callback을 부르지 않는다.
- 비 EC 목록의 `TableCard.toolbarActions`에 넣는다. View에서 `Dropdown`·`Button`으로 다시 조합하지 않고, 정렬 상수(`*_SORT_OPTIONS`)를 import하지 않는다.
- EC 판매자 상품·주문과 입점 신청은 쓰지 않는다. View 계약이 `ListToolbarControl`이 아니고(`EcProductListSort`·`EcOrderListSort`, `EcSelect`), 같은 순서·문구·접근성 이름을 View에서 맞춘다. 두 EC 정렬 타입도 같은 이름의 필수 `direction: ListSortDirection`을 둔다.
- 높이·줄바꿈 규칙은 widget CSS에 둔다(`.list-toolbar > button`은 직접 자식인 초기화 버튼만 select 높이에 맞춘다). 공용 `table-card.css`를 고치면 EC 툴바까지 바뀐다. select 폭은 `Dropdown fitContent`로 고정한다.

```ts
// controller: toolbar 한 필드로 내린다(정렬 있는 목록)
const toolbar: ListToolbarControl = {
  pageSize: {
    options: LIST_PAGE_SIZES,
    selected: view.size,
    onChange: (size) => {
      if (isListPageSize(size)) applyView({ ...view, size });
    },
  },
  sort: {
    options: CP_NOTICE_SORT_OPTIONS,
    selectedKey: view.sortKey,
    direction: getListSortDirection(view.sortKey), // selectedKey와 같은 값
    onChange: (key) => {
      const option = findListSortOption(CP_NOTICE_SORT_OPTIONS, key);
      if (option) applyView({ ...view, sortKey: option.key });
    },
  },
  onResetToolbar: () => applyView(DEFAULT_NOTICE_LIST_VIEW),
};
```

```tsx
// view: widget에 넘기고, 방향은 Table에 넘기기만 한다
<TableCard toolbarActions={<ListToolbar control={toolbar} idPrefix="cp-notice-list" />}>
  <Table rows={table.rows} page={table.page} pageSize={table.pageSize} itemCount={table.itemCount} rowNumberOrder={toolbar.sort?.direction} /* … */ />
</TableCard>
```

## 사용처

확인 기준(`30bb23a`)의 수다. 다시 셀 때는 아래 명령을 쓴다.

- `direction: getListSortDirection(`: `git grep -n "direction: getListSortDirection(" -- src` 22줄(22개 파일, 모두 page controller). 시민참여(투표·설문·제안·토론·댓글·공지), 이용 내역(포인트·티켓), 우편, 룰렛 쿠폰(현재 탭의 정렬), 관리자 감사, 영상·재생목록, VO(예약·제재·회의 이력·운영 로그), 해커톤(행사·신청·제출물·수상), 판매자 EC(상품·주문, `list.query.sort`)다. 해커톤 신청·제출물·수상은 기본 정렬이 오래된순이라 처음 `"asc"`다.
- `<ListToolbar`: `git grep -n "<ListToolbar" -- src` 32곳(31개 파일, 활동 로그 화면이 툴바 2개). `onBeforeChange`는 VO 4화면이 넘긴다.
- `EC_ADMIN_PAGE_SIZES`(`{{PATH:admin-ui:entities.ec-admin.api.ec-admin-common-dto}}`)는 `LIST_PAGE_SIZES`를 그대로 다시 내보낸다. 배열 리터럴로 되돌리지 않는다.

## 수정할 때 지킬 규칙

- `ListSortControl`·`ListToolbarControl`·`ListPageSizeControl`의 필드를 바꾸면 위 controller와 view, `ListToolbar`가 함께 바뀐다. 필드를 더할 때 필수로 둘지는 사용자 확인을 받는다(`direction`은 확인을 받아 필수로 더했다).
- `direction`은 `selectedKey`와 같은 값에서 만든다. 정렬 상태와 따로 저장하거나 view에서 계산하지 않는다. 정렬을 바꾼 직후 이전 응답을 보이는(`placeholderData`) 목록은 새 응답 전까지 이전 행이 새 방향 번호로 잠깐 보인다(받아들인 위험).
- `getListSortDirection`의 판정을 바꾸면 모든 정렬 목록의 index 방향이 바뀐다. 정렬 값 형식(`<필드>,asc|desc`)이 다른 선택지를 더하면 이 판정과 맞는지 먼저 확인한다. 정렬 config(선택지 `key`·`value`)는 방향 때문에 고치지 않는다.
- `ListSortOption.value`는 요청 `sort` 순서 그대로다. 정렬·중복 제거 같은 가공을 공용 함수에 넣지 않는다. View 계약(`ListSortControl.options`)은 `ListSortOption<string>`으로 두고 entity 정렬 타입을 View에 노출하지 않는다.
- `LIST_PAGE_SIZES`를 바꾸면 EC 관리자 화면(`EC_ADMIN_PAGE_SIZES` 경유)과 모든 비 EC 목록 툴바가 함께 바뀐다. 화면 하나만 다른 선택지가 필요하면 공용 상수를 바꾸지 않고 사용자 확인을 받아 그 화면에서 정한다. 화면 기본 크기는 반드시 `LIST_PAGE_SIZES` 안의 값이어야 한다(밖이면 `toListPageSize`가 URL 값을 늘 `fallback`으로 돌린다).
- `ListToolbar`의 순서·문구·접근성 이름·`title`은 사용자 결정이다. 바꾸면 모든 툴바와 EC 문구가 어긋난다. id 규칙을 바꾸면 접두사 중복을 다시 확인한다. 재선택 `-1` 무시를 지우지 않는다. prop은 선택(`?`)으로 더하고 사용처를 전수 확인한다.

## 함께 고칠 테스트

- `{{PATH:admin-ui:tests.list-query-test}}`: `LIST_PAGE_SIZES`·`isListPageSize`·`toListPageSize`, `findListSortOption`, `getListSortDirection`
- 정렬 방향 controller 테스트: `{{PATH:admin-ui:tests.usage-controller-test}}`(포인트·티켓 기본 `"desc"`, `id,asc`·`createdAt,asc` `"asc"`), `{{PATH:admin-ui:tests.hackathon-application-controller-test}}`(기본 오래된순 `"asc"`, 툴바 초기화 `"asc"`), `{{PATH:admin-ui:tests.ec-seller-api-test}}`(판매자 주문·상품 `sort.direction`)
- 그 밖의 정렬 목록 controller 테스트가 `toolbar` 계약을 단언한다. `ListToolbar` 자체의 render 테스트는 없으므로 문구·순서·id를 바꾸면 화면 확인이 필요하다.
- index 번호 결과는 table 문서의 테스트(`table-row-number.test.mjs`, `table-index-cell.test.mjs`)가 본다.
