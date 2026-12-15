---
name: component-filter-bar
description: {{PROJECT_NAME}}의 목록 검색 조건 막대 FilterBar(src/widgets/admin-page-layout/ui/filter-bar.tsx) 사용 및 수정 가이드. 목록 화면에 검색 조건 필드와 검색·초기화 버튼을 둘 때, 필드 칸 폭(size)을 정할 때 사용.
---

# FilterBar

2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 대상

- `{{PATH:admin-ui:widgets.admin-page-layout.ui.filter-bar}}` (기본 export `FilterBar`, type `FilterField`)
- `{{PATH:admin-ui:widgets.admin-page-layout.ui.admin-page-layout-css}}`의 "filter-bar" 절과 767px 이하 미디어 쿼리

```ts
import { FilterBar, type FilterField } from "~/widgets/admin-page-layout";
```

## 계약

```ts
export interface FilterField {
  id: string; // 라벨 htmlFor. control 안 입력의 id와 같아야 한다
  label: string; // 보이는 라벨(label.cp-field-label)
  control: ReactNode; // 입력 요소. 상태는 소비처가 가진다
  size?: "wide" | "content"; // 칸 폭 규칙. 기본 "wide"
}

interface FilterBarPropTypes {
  fields: FilterField[];
  submitLabel?: string; // 기본 "검색"
  resetLabel?: string; // 있으면 초기화 버튼을 그린다
  onSubmit?: () => void; // form submit(Enter 포함). 기본 동작은 막는다
  onReset?: () => void;
}
```

- 마크업: `form.cp-filter-bar` > `div.cp-filter-bar__fields` > 필드마다 `div.cp-filter-bar__field[data-size]` > `label.cp-field-label[for=id]` + `control`, 그리고 `div.cp-filter-bar__actions`(submit `Button.primary`, 선택 초기화 `Button.secondary`).
- `data-size`는 `field.size ?? "wide"`다.
- 예전 `span?: 1 | 2`와 격자 `data-span` 속성·규칙은 없다. 옛 코드를 병합할 때 `span: 2`는 지우기만 한다(기본 `wide`가 대신한다). 남기면 `FilterField`에 없는 속성이라 build가 실패한다.

## 배치와 폭

- 필드 영역은 격자가 아니라 줄바꿈되는 flex다(`flex-wrap: wrap`, 간격 세로 0.75rem·가로 1rem). 버튼 묶음은 오른쪽에 고정된다(`flex-shrink: 0`).
- `wide`: `flex: 1 1 15rem; min-width: 15rem`. 15rem은 `.cp-filter-bar__fields`의 지역 변수 `--cp-filter-wide-min-w`다. `wide`가 여럿이면 남는 폭을 나눠 가진다.
- `content`: `flex: 0 0 auto`. 칸은 라벨과 control 중 넓은 쪽의 내용 폭이고 늘어나지 않는다.
- 모든 칸은 `max-width: 100%`라 필드 영역보다 넓어지지 않는다.
- 767px 이하: 막대가 세로로 쌓이고 모든 필드(`[data-size]`)가 `flex: 1 1 100%; min-width: 0`으로 한 줄 전체 폭이다. 버튼은 같은 폭으로 나눈다.
- 범위 덮어쓰기는 팝업 안 여백·배경 1곳이다: `{{PATH:admin-ui:widgets.event-admin.ui.event-admin-css}}`의 `.item-search .cp-filter-bar`(이벤트 아이템 검색 팝업).

## 사용 기준

- 목록 화면 상단 검색 조건은 이 막대를 쓴다. 상태 탭은 표 카드(`table-card` 문서의 `tabs`), 정렬·페이지 크기는 표 카드 툴바(공통 utils의 `list-query` 문서 `ListToolbar`)에 둔다.
- control 종류로 폭을 추론하지 않는다. 필드마다 명시한다.
  - 검색어 text, 넓게 쓰는 조합 입력: `size` 생략(`wide`)
  - select(`Dropdown`·`EcSelect`): `size: "content"` + control에 `fitContent`. `fitContent` 없이 `content` 칸에 넣으면 trigger가 선택값 길이를 따라 폭이 흔들린다(`dropdown` 문서 "내용 폭 고정")
  - 날짜(`DateRangePicker`·`DatePicker`), 칩 묶음: `size: "content"`
- 라벨은 `label`로 주고 control 안 입력의 `id`를 `field.id`와 맞춘다. 칩 묶음처럼 단일 입력이 아닌 control은 묶음 쪽에 접근 이름을 따로 준다. `DateRangePicker`에는 `id` prop이 없으므로 `label` prop으로 접근 이름을 준다.
- 검색·초기화는 FilterBar 조건만 바꾸고 툴바의 정렬·페이지 크기는 유지한다(`list-query` 문서 "동작 규칙").

```tsx
const filterFields: FilterField[] = [
  {
    id: "news-status",
    label: "게시 상태",
    size: "content",
    control: (
      <Dropdown id="news-status" ariaLabel="게시 상태" type="news-status" index={statusIndex} items={NEWS_STATUS_FILTER_ITEMS} placeholder="전체" fitContent onSelect={onStatusSelect} />
    ),
  },
  {
    id: "news-keyword",
    label: "검색어",
    control: <TextInput id="news-keyword" value={keyword} placeholder="검색어를 입력하세요" onChange={onKeywordChange} onClear={onKeywordClear} />,
  },
];

<FilterBar fields={filterFields} resetLabel="초기화" onSubmit={search.onSubmit} onReset={search.onReset} />;
```

- 실제 예: 공지사항 목록 `{{PATH:admin-ui:pages.cp-news.ui.cp-news-list-view}}`.
- 사용처를 다시 셀 때: `git grep -l "<FilterBar" -- src`. 확인 기준은 40개 파일(EC 화면 10개)이다.

## 수정 규칙

- `size` 기본값 `wide`를 바꾸지 않는다. 검색어 칸 대부분이 생략에 의존한다.
- 폭 규칙은 `data-size` 선택자로만 둔다. 화면 CSS에서 `.cp-filter-bar__field`의 `flex`·`min-width`를 덮지 않는다. 다른 폭이 필요하면 `size` 값을 추가하는 공용 변경으로 요청한다.
- 767px 이하 한 줄 전체 규칙은 `[data-size]` 선택자로 두 값 모두에 적용한다. 새 `size` 값을 더하면 이 규칙과 함께 확인한다.
- 필드 영역은 `overflow`를 바꾸지 않는다. 입력의 포커스 ring이 잘린다(공통 libraries의 `heroui` 문서 admin-ui "TextInput과 스크롤 영역 잘림").
- 예전 격자 토큰 `--cp-field-min-w`(12.5rem, `{{PATH:admin-ui:shared.assets.css._cp-admin-css}}`)는 FilterBar가 쓰지 않지만 아이템 화면 CSS가 계속 쓴다. 지우기 전에 사용처를 확인한다.

## 함께 고칠 테스트

- FilterBar 마크업을 렌더해 단언하는 테스트는 없다(확인 기준 `git grep -n -E "cp-filter-bar|data-size" -- tests` 0건). 목록 controller 테스트들이 "검색·초기화는 FilterBar 조건만 바꾸고 툴바를 유지한다"는 동작을 단언한다(예: `inquiry-controllers.test.mjs`, `vo-penalty-controller.test.mjs`). 계약을 바꾸면 SSR 마크업 테스트(`data-size`, label `for`) 추가를 검토하고 화면에서 칸 폭·767px 이하 배치·포커스 ring을 확인한다.
