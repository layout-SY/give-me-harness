---
name: component-event-detail-tab
description: {{PROJECT_NAME}}의 출석·룰렛 이벤트 상세 탭(widgets/event-admin의 EventDetailTabKey·EVENT_DETAIL_TAB_LABELS·isEventDetailTabKey·useEventDetailState·EventDetailLayout)과 "수령 로그" 탭 공용 표 EventClaimLogTab·controller 계약 EventClaimLogTabController 사용 및 수정 가이드. 이벤트 상세에 탭을 더하거나 연결할 때, 탭에 들어갈 때만 조회하는 목록 탭을 붙일 때 사용.
---

# 이벤트 상세 탭과 수령 로그 탭

2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 대상

| 경로 | 내용 |
| --- | --- |
| `{{PATH:admin-ui:widgets.event-admin.model.event-detail-tab}}` | `EventDetailTabKey`, `EVENT_DETAIL_TAB_LABELS`, `isEventDetailTabKey`, `EventDetailTabController` |
| `{{PATH:admin-ui:widgets.event-admin.hook.use-event-detail-state}}` | `useEventDetailState(eventId, query)`: 상세 조회 상태·요약·탭(URL `?tab=`)·실패 묶음 |
| `{{PATH:admin-ui:widgets.event-admin.ui.event-detail-layout}}` | `EventDetailLayout`: 헤더 → 요약 → 탭 골격 |
| `{{PATH:admin-ui:widgets.event-admin.model.event-claim-log-types}}` | `EventClaimLogTabController<TRow>` |
| `{{PATH:admin-ui:widgets.event-admin.ui.event-claim-log-tab}}` | `EventClaimLogTab<TRow>`: 수령 로그 공용 표 |
| `{{PATH:admin-ui:widgets.event-admin.index}}` | 공개 export |

- 사용처: 출석 `{{PATH:admin-ui:pages.event-attendance.ui.event-attendance-detail-view}}`·`{{PATH:admin-ui:pages.event-attendance.ui.attendance-claim-log-panel}}`·`{{PATH:admin-ui:pages.event-attendance.hook.use-attendance-claim-log-controller}}`, 룰렛 `{{PATH:admin-ui:pages.event-roulette.ui.event-roulette-detail-view}}`·`{{PATH:admin-ui:pages.event-roulette.ui.roulette-claim-log-panel}}`·`{{PATH:admin-ui:pages.event-roulette.hook.use-roulette-claim-log-controller}}`. 상세 controller(`{{PATH:admin-ui:pages.event-attendance.hook.use-event-attendance-detail-controller}}`, `{{PATH:admin-ui:pages.event-roulette.hook.use-event-roulette-detail-controller}}`)가 `useEventDetailState`를 부른다.
- 다시 셀 때: `git grep -n -e EventClaimLogTab -e useEventDetailState -e EventDetailLayout -- src`.
- 바탕 자산(이 문서가 정하지 않음): 공용 `Tabs`(`~/shared/ui/tabs/tabs`, HeroUI Tabs 어댑터), 공용 `Table`(`getRowNumber`·내장 Pagination·`NoResults`, `component-table`), `TableCard`, `~/widgets/admin-page-layout`의 `ListToolbar`·`PageHeader`·`ActionBar`, `~/shared/lib/list-query`의 `ListPageSize`·`ListToolbarControl`·`LIST_PAGE_SIZES`(`util-list-query`).

## 공개 import

```ts
import { EventClaimLogTab, EventDetailLayout, EVENT_DETAIL_TAB_LABELS } from "~/widgets/event-admin";
import type { EventClaimLogTabController, EventDetailTabController, EventDetailTabKey } from "~/widgets/event-admin";
// 공개 index에 없는 widget 내부 hook은 기존 관례대로 내부 경로로 가져온다.
import { useEventDetailState } from "~/widgets/event-admin/hook/use-event-detail-state";
```

- `isEventDetailTabKey`는 index에 공개하지 않는다. 사용처가 widget 안의 `useEventDetailState`뿐이다.
- `EventClaimLogTab`의 props 타입은 공개하지 않는다.

## 탭 key·라벨·guard

```ts
type EventDetailTabKey = "info" | "configs" | "rewards" | "claimLogs";
const EVENT_DETAIL_TAB_LABELS: Record<EventDetailTabKey, string> = { info: "상세", configs: "환경 설정", rewards: "보상", claimLogs: "수령 로그" };
const isEventDetailTabKey: (value: string | null) => value is EventDetailTabKey; // Object.hasOwn 기반
```

- 탭 표시 순서는 `EVENT_DETAIL_TAB_LABELS`의 key 순서다(`EventDetailLayout`이 `Object.keys`로 읽는다).
- URL `?tab=` 값은 key 그대로다(`?tab=claimLogs`).
- `isEventDetailTabKey`는 `null`·빈 문자열·대소문자가 다른 값·`"claim-logs"`·객체 기본 속성 이름(`toString`·`__proto__`·`constructor`)을 key로 보지 않는다.

## `useEventDetailState(eventId, query)`

- `tab.selectedKey`: `params.get("tab")`이 `isEventDetailTabKey`를 통과하면 그 값, 아니면 `"info"`(없는 값·알 수 없는 값 모두 상세 탭).
- `tab.onChange(key)`: 현재 search params를 복사해 `tab`만 바꿔 `setParams`한다.
- 그 밖의 반환: `ready`, `isPending`, `summary`(`eventSummary`), `load`(`isFailed`·`message`·`isFetching`·`onRetry`). ID 형식 오류·응답 ID 불일치·조회 실패·`null` 응답을 `load.isFailed`로 묶는다.

## `EventDetailLayout`

| prop | 설명 |
| --- | --- |
| `title`·`summary`·`isPending`·`load`·`tab`·`onBack` | 제목, 요약 노드, 첫 조회 중, 실패 묶음(`EventLoadFailure`), 탭 controller, 목록으로 |
| `panels: Record<EventDetailTabKey, ReactNode>` | **모든 key가 필수**다. key를 더하면 이 레이아웃을 쓰는 상세 View(출석·룰렛) 모두가 같은 변경에서 panel을 넣어야 컴파일된다 |

- `isPending`이면 `Loading`만, `load.isFailed`면 `PageHeader`(설명 = `load.message`) + "목록으로"·"다시 조회" 버튼만 그린다.
- 공용 `Tabs`는 선택된 탭의 panel만 마운트한다. panel 안에서 hook을 부르는 container는 그 탭이 선택될 때만 실행되고, 다른 탭으로 가면 unmount되어 그 state(쪽 번호·크기)가 초기화된다.
- 상세·환경 설정·보상 탭은 상세 조회 결과 하나를 쓴다. 수령 로그 탭만 panel container가 따로 조회한다.

## `EventClaimLogTabController<TRow>`

| 필드 | 의미 |
| --- | --- |
| `rows: readonly TRow[]` | page mapper가 만든 행. 서버 정렬(createdAt desc) 그대로. 응답 전·실패면 `[]` |
| `isEmpty: boolean` | 조회 성공 + items 0건 |
| `page: number` | 응답 page, 응답 전이면 요청 page |
| `pageSize: ListPageSize` | 요청 크기 |
| `pageCount: number` | `ceil(total / size)`, 응답 전·실패면 0 |
| `total: number \| null` | 응답 total, 응답 전·실패면 `null` |
| `onPageChange(page)` | 1 ≤ page ≤ pageCount인 안전한 정수이고 조회 중·실패가 아닐 때만 반영 |
| `getRowNumber(row, rowIndex)` | 응답 id(DB id가 아닌 역순 번호)를 그대로 돌려준다. `null`이면 칸을 비운다 |
| `toolbar: ListToolbarControl` | `LIST_PAGE_SIZES` 쪽 크기만(정렬 없음). 크기 변경·초기화 시 1쪽 |
| `load` | `isPending`(첫 응답 전)·`isFetching`·`isFailed`·`errorMessage`(실패면 `eventErrorMessage`, 아니면 `null`)·`onRetry`(조회 중이 아니면 refetch) |

- 서버 데이터·loading·error는 query가 가진다. controller는 쪽 번호·크기만 `useState`로 둔다(URL에 두지 않는다). 실패하면 이전 응답이 남아 있어도 행·총 건수에 쓰지 않는다.
- 기본 쪽 크기는 10이고 초기화도 `{ page: 1, size: 10 }`이다(`ATTENDANCE_CLAIM_LOG_PAGE_SIZE`·`ROULETTE_CLAIM_LOG_PAGE_SIZE`, 각 page slice의 claim-log config). 요청은 `{ eventId, page, size }`다.

## `EventClaimLogTab<TRow>`

| prop | 필수 | 설명 |
| --- | --- | --- |
| `controller` | 예 | `EventClaimLogTabController<TRow>` |
| `columns` | 예 | `readonly TableColumnDef<TRow>[]`. page slice의 열 상수를 그대로 넘긴다(Table에는 복사본을 넘긴다) |
| `ariaLabel` | 예 | `TableCard` 영역 이름, 실패 시 `SectionCard` 제목 |
| `idPrefix` | 예 | `ListToolbar` select id 접두사(`<idPrefix>-page-size`). 한 화면 안에서 유일해야 한다(출석 `attendance-claim-log`, 룰렛 `roulette-claim-log`) |

렌더 분기(순서대로):

1. `load.isFailed` → `SectionCard title={ariaLabel}` + `errorMessage`가 있으면 `<p className="cp-caption" role="alert">` + "다시 조회" 버튼(`isLoading`·`disabled` = `load.isFetching`, 클릭 = `load.onRetry`). 표는 그리지 않는다.
2. `load.isPending` → `Loading`.
3. 그 밖 → `TableCard`(summary: `total`이 `null`이면 숨김, 아니면 "총 **N**건", `toLocaleString("ko-KR")`) + toolbar `ListToolbar` + `Table`(`isLoading = load.isFetching`, `page`, `pageCount`, `pageSize`, `itemCount = total ?? 0`, `handler = onPageChange`, `getRowNumber`).

- 빈 목록은 Table 기본 `NoResults`가 보여 준다. `isEmpty`는 View가 쓰지 않는다.
- 순번 칸 머리글은 공용 Table 고정값이고 값은 `#N`(N = 응답 id)이다.
- 쪽 이동·크기 변경으로 query key가 바뀌면 `isPending`이 다시 true라 표 대신 `Loading`이 보인다(`placeholderData` 없음, 이벤트 목록과 같은 기존 동작).

## 사용 예시

```tsx
// page slice의 panel container
import { EventClaimLogTab } from "~/widgets/event-admin";

const AttendanceClaimLogPanel = ({ source }: { readonly source: AttendanceClaimLogSource }) => {
  const controller = useAttendanceClaimLogController(source);
  return <EventClaimLogTab controller={controller} columns={ATTENDANCE_CLAIM_LOG_COLUMNS} ariaLabel="출석 이벤트 수령 로그" idPrefix="attendance-claim-log" />;
};

// 상세 View
<EventDetailLayout
  /* title·summary·isPending·load·tab·onBack */
  panels={{
    info: /* … */,
    configs: /* … */,
    rewards: /* … */,
    claimLogs: <AttendanceClaimLogPanel source={controller.claimLogs} />,
  }}
/>
```

- 상세 controller는 조회 없이 입력만 넘긴다. 출석 `claimLogs: { eventId }`, 룰렛 `claimLogs: { eventId, rewardItems: query.data?.items ?? [] }`(저장 보상으로 `itemId`의 이름을 찾는다).
- 로그 controller는 `EventClaimLogTabController<Row>`를 공개 경로 `~/widgets/event-admin`에서 type import한다.

## 사용 기준과 금지 사항

- 탭 key를 더하거나 지우면 `EventDetailTabKey`·`EVENT_DETAIL_TAB_LABELS`를 함께 바꾸고, 같은 변경에서 출석·룰렛 두 상세 View의 `panels`를 모두 맞춘다. 페이지별 탭 정의를 따로 두지 않는다.
- `?tab=` 해석에 key를 하드코딩해 비교하지 않는다. `isEventDetailTabKey`를 쓴다.
- 탭 전용 조회(수령 로그 등)를 **상세 controller에서 부르지 않는다**. 상세 첫 진입 요청이 늘고 "상세 controller의 query cache에는 detail key 하나" 불변식이 깨진다. `enabled: false`로 미리 만드는 것도 cache 항목이 생겨 같은 문제다. panel container 안에서 부른다.
- panel container에서 상세 query를 다시 구독하지 않는다. 필요한 상세 값은 상세 controller가 source로 넘긴다(다시 조회되면 보상 편집 draft에 영향이 갈 수 있다).
- `EventClaimLogTab`은 page slice를 import하지 않는다. 열·행·mapper·controller는 각 page slice에 둔다. 쪽 상태 hook은 공용화하지 않았다.
- `EventClaimLogTab`에 API 호출·파싱·업무 규칙을 넣지 않는다. 오류 문구·행 번호·쪽 범위 검사는 controller가 정한다.
- 로그 `id`를 DB id로 쓰거나 다시 계산하지 않는다(별도 ID 열 없음).

## 함께 확인할 테스트

- `{{PATH:admin-ui:tests.event-claim-log-controller-test}}`: 탭 라벨·guard, `?tab=claimLogs`·알 수 없는 값 → `info`, 수령 로그 탭이 선택될 때만 panel이 로그 query를 만드는지, 로그 controller(기본 size 10·쪽 이동·크기 변경·초기화·빈 응답·실패), panel 렌더("#" 칸 = 응답 id, 총 건수, 열 머리글).
- `{{PATH:admin-ui:tests.event-claim-log-contract-test}}`: 로그 query·응답 DTO·parser·전송·query key.
- `{{PATH:admin-ui:tests.events-controller-test}}`: "상세 controller는 detail query 하나에서 탭을 구성하고 items query를 만들지 않는다"(`?tab=rewards`와 상세 cache 불변식).
- `npm run lint`, `npm run build`(`panels` Record 필수 key 검사는 타입 검사로만 드러난다).
