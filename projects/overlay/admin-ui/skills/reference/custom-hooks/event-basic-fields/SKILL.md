---
name: hook-event-basic-fields
description: {{PROJECT_NAME}}의 출석·룰렛 이벤트 기본 정보(ID·코드·진행 기간·활성) 공용 hook과 검증(widgets/event-admin의 useEventBasicFields·useEventInfo·basicEventErrors·eventPeriodDayCount·eventPeriodLimitState·EventBasicFieldsController·EventBasicFields) 사용 및 수정 가이드. 이벤트 등록·상세 기본 정보를 고치거나 도메인별 진행 기간 상한(periodLimit)과 기간 안내(periodHint)를 걸 때 사용.
---

# 이벤트 기본 정보와 진행 기간 상한

2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 대상

| 경로 | 내용 |
| --- | --- |
| `{{PATH:admin-ui:widgets.event-admin.lib.event-form}}` | 기본 정보의 순수 함수(서버값 변환·검증·기간 상한·payload) |
| `{{PATH:admin-ui:widgets.event-admin.hook.use-event-basic-fields}}` | `useEventBasicFields`: 입력 draft·검증·`EventBasicFieldsController` 조립 |
| `{{PATH:admin-ui:widgets.event-admin.hook.use-event-info}}` | `useEventInfo`: 상세 기본 정보 저장(PATCH) |
| `{{PATH:admin-ui:widgets.event-admin.model.event-admin-types}}` | `EventBasicFieldsController`, `EventDateRange` |
| `{{PATH:admin-ui:widgets.event-admin.ui.event-basic-fields}}` | `EventBasicFields`: 기본 정보 View |

## 사용처

| 사용처 | 부르는 것 | 상한 |
| --- | --- | --- |
| `{{PATH:admin-ui:pages.event-attendance.hook.use-event-attendance-form-controller}}` | `useEventBasicFields("attendance", undefined, true, request.isPending, ATTENDANCE_PERIOD_LIMIT)` | 28일 |
| `{{PATH:admin-ui:pages.event-attendance.hook.use-event-attendance-detail-controller}}` | `useEventInfo("attendance", query.data, state.ready, update, ATTENDANCE_PERIOD_LIMIT)` | 28일 |
| `{{PATH:admin-ui:pages.event-roulette.hook.use-event-roulette-form-controller}}` | `useEventBasicFields("roulette", undefined, true, request.isPending)` | 없음 |
| `{{PATH:admin-ui:pages.event-roulette.hook.use-event-roulette-detail-controller}}` | `useEventInfo("roulette", query.data, state.ready, update)` | 없음 |

- `update`는 `(payload, signal) => update.mutateAsync({ eventId, payload, signal })`를 줄여 쓴 것이다.
- View `EventBasicFields`는 출석·룰렛의 등록·상세 View 4곳(`*-form-view.tsx`, `*-detail-view.tsx`)이 쓴다. idPrefix는 `attendance-form`·`attendance-info`·`roulette-form`·`roulette-info`다.
- 출석 보상의 `periodDayCount`(`{{PATH:admin-ui:pages.event-attendance.lib.attendance-rewards}}`)는 `eventPeriodDayCount`를 다시 export한 같은 함수다.
- 다시 셀 때: `git grep -n -e "useEventBasicFields(" -e "useEventInfo(" -e "<EventBasicFields" -- src`.

## 공개 import

```ts
// 공개 index
import { EventBasicFields } from "~/widgets/event-admin";
import type { EventBasicFieldsController, EventDateRange } from "~/widgets/event-admin";
// hook·순수 함수·EventPeriodLimit은 공개 index에 없다. 기존 관례대로 내부 경로로 가져온다.
import { useEventBasicFields } from "~/widgets/event-admin/hook/use-event-basic-fields";
import { useEventInfo } from "~/widgets/event-admin/hook/use-event-info";
import { eventPeriodDayCount, validEventPeriod, type EventPeriodLimit } from "~/widgets/event-admin/lib/event-form";
```

## 순수 함수 계약(`event-form`)

| 이름 | 시그니처 | 반환 |
| --- | --- | --- |
| `validEventPeriod` | `(period: EventDateRange) => boolean` | 두 날짜가 달력에 있는 `YYYY-MM-DD`이고 시작 ≤ 종료. 상한은 보지 않는다 |
| `eventPeriodDayCount` | `(period: EventDateRange) => number \| null` | 시작일·종료일을 포함한 일수. `validEventPeriod`가 false면 `null` |
| `EventPeriodLimit` | `{ readonly maxPeriodDays: number; readonly errorMessage: string; readonly hint: string }` | 타입. 세 필드 모두 필수 |
| `eventPeriodLimitState` | `(period, savedPeriod: EventDateRange \| null, limit: EventPeriodLimit \| undefined)` | `{ error: string \| null; hint: string \| null }`. 둘이 동시에 값을 갖지 않는다 |
| `basicEventErrors` | `(fields: EventBasicDraft, isCreate: boolean, periodLimitError: string \| null = null)` | `{ id, code, period }`, 각각 `string \| null`. `period`는 기간이 무효면 "시작일과 종료일을 확인해 주세요.", 유효하면 `periodLimitError` |

## hook 계약

### `useEventBasicFields(kind, server, isCreate, isReadOnly, periodLimit?)`

- 인자: `kind: "attendance" | "roulette"`, `server: EventListItemResponseDto | null | undefined`, `isCreate: boolean`, `isReadOnly: boolean`, `periodLimit?: EventPeriodLimit`(생략하면 상한 없음).
- 반환: `{ fields: EventBasicFieldsController, value: EventBasicDraft, isValid, isDirty, reset }`.
- `value`는 `draft ?? saved`다. `saved`는 렌더마다 `server`에서 파생하고(`eventBasicFromServer`, KST 날짜), `server`가 없으면 빈 값이다.
- 등록 화면(`isCreate`)은 시작일로 ID·코드를 자동 입력하고 사용자가 직접 고친 필드는 이후 자동 변경에서 뺀다. `fields.activation`은 상세에만 있다.
- `isReadOnly`면 입력을 무시한다. 오류·안내 판정은 그대로 한다.
- `isValid`는 `id`·`code`·`period` 오류가 모두 `null`일 때 true다. 안내(`periodHint`)는 `isValid`에 영향을 주지 않는다.
- `isDirty`는 상세에서 서버 `isActive`가 `null`이거나, draft가 있고 값이 `saved`와 다를 때 true다. `reset`은 draft를 버린다.
- `fields.periodHint`는 안내가 있을 때만 key가 있다(없으면 key를 생략한다).
- 상한 판정에 넘기는 저장 기간은 등록이면 `null`, 상세면 지금 렌더의 `saved.period`다. 별도 state·effect·memo가 없다.

### `useEventInfo(kind, server, ready, update, periodLimit?)`

- `update: (payload: PatchEventRequestDto, signal: AbortSignal) => Promise<unknown>`. 나머지 인자는 위와 같다.
- 반환: `{ fields, save }`. 안에서 `useEventBasicFields(kind, server, false, !ready || request.isPending, periodLimit)`를 부른다.
- `save.canSave`는 `ready && isValid && isDirty && !request.isPending`이다. `onSave`는 같은 조건에 맞지 않거나 요청이 잠겨 있으면 요청하지 않는다. 기간 오류가 있으면 코드·활성만 바꿔도 저장할 수 없다.
- payload는 `{ ...basicEventPayload(value), isActive }`로 상한과 무관하다. 성공하면 draft를 비우고 결과 팝업을 띄운다.

## 상한 동작

| 조건 | `periodError` | `periodHint` | 기간 때문에 저장이 막히는가 |
| --- | --- | --- | --- |
| `periodLimit` 없음(룰렛) | 무효일 때만 기존 문구 | 없음 | 무효일 때만 |
| 기간 무효(빈 값·잘못된 날짜·역순) | "시작일과 종료일을 확인해 주세요." | 없음 | 막힘 |
| 일수 ≤ `maxPeriodDays` | `null` | 없음 | 아니오 |
| 초과, 상세이고 시작·종료가 모두 저장값과 같음 | `null` | `hint` | 아니오 |
| 초과, 등록 화면 | `errorMessage` | 없음 | 막힘 |
| 초과, 상세이고 시작·종료 중 하나라도 저장값과 다름 | `errorMessage` | 없음 | 막힘 |

- 상세에서 다른 초과 기간으로 바꿨다가 원래 기간을 다시 입력하거나 되돌리면 다시 안내가 된다.
- 코드만 고친 draft가 있는 동안 다시 조회되어 저장 기간이 바뀌면, draft에 담긴 옛 기간이 상한을 넘을 때 오류다(저장하면 서버 기간을 되돌리는 값이기 때문이다). 되돌리면 최신 저장값으로 다시 판정한다.

## View 계약

- `EventBasicFields`의 props는 `{ controller: EventBasicFieldsController, idPrefix: string }`다.
- 각 필드의 `FieldMessage`는 `error`가 있으면 `role="alert"` 오류만, 없고 `hint`가 있으면 안내 문단, 둘 다 없으면 아무것도 그리지 않는다.
- 기간 문구(id `${idPrefix}-period-message`)는 오류·안내 모두 `DateRangePicker`와 `aria-describedby`로 연결되어 있지 않다.
- 날짜 입력에서 상한을 넘는 날짜를 비활성화하지 않는다. 상한은 검증으로만 건다.

## 사용 예시

상한 값과 문구는 도메인(page slice)에 두고 hook 인자로 넘긴다. 출석은 `{{PATH:admin-ui:pages.event-attendance.model.event-attendance-config}}`의 `ATTENDANCE_PERIOD_LIMIT`이다(`maxPeriodDays`는 `ATTENDANCE_DAILY_RULE_LAST_DAY` = 28).

```ts
// 등록
const basic = useEventBasicFields("attendance", undefined, true, request.isPending, ATTENDANCE_PERIOD_LIMIT);

// 상세
const info = useEventInfo("attendance", query.data, state.ready, (payload, signal) => update.mutateAsync({ eventId, payload, signal }), ATTENDANCE_PERIOD_LIMIT);

// 상한이 없는 도메인은 다섯 번째 인자를 생략한다.
const rouletteBasic = useEventBasicFields("roulette", undefined, true, request.isPending);
```

```tsx
<EventBasicFields controller={info.fields} idPrefix="attendance-info" />
```

## 수정할 때 지킬 규칙

- 상한은 `basicEventErrors`(검증)에만 건다. `validEventPeriod`에 넣으면 이미 상한을 넘는 기존 이벤트의 달력과 일차 계산이 사라진다.
- `kind`로 상한을 분기하지 않는다. 상한이 필요한 도메인이 선택 인자로 넘기고, 넘기지 않으면 판정과 `fields` key 구성이 그대로여야 한다.
- 오류와 안내를 동시에 내지 않는다. 저장할 수 있는 안내를 `periodError`에 넣지 않는다.
- `EventPeriodLimit` 문구에는 도메인 이름이 들어가므로 widget에 기본 문구를 두지 않는다.
- 요청 DTO 매핑(`basicEventPayload`)과 날짜 어댑터(`{{PATH:common:shared.ui.date-range-picker.dir}}`)는 상한 때문에 바꾸지 않는다.
- 일수 식은 `eventPeriodDayCount` 한 곳에만 둔다. 출석 일차 계산도 같은 함수를 쓴다.
- 상세의 비교 기준은 지금 렌더의 서버 저장값이다. 처음 연 값을 state로 복제해 비교하지 않는다.

## 함께 고칠 테스트

`{{PATH:admin-ui:tests.events-controller-test}}`(controller·lib 대상이며 View 렌더는 확인하지 않는다).

| 바꾸는 것 | 테스트 제목 |
| --- | --- |
| 일수·상한 판정, `basicEventErrors` | "진행 기간 상한은 시작일·종료일을 포함해 세고 저장값과 같은 초과 기간만 안내로 바꾼다" |
| 상세의 경우의 수·재조회·되돌리기 | "기존 31일 출석 이벤트는 기간을 바꾸지 않으면 안내만 하고 바꾸면 28일 이하만 저장할 수 있다" |
| 등록 상한, 룰렛 등록 | "출석 등록은 28일까지 저장할 수 있고 29일부터 기간 오류로 막히며 룰렛 등록에는 상한이 없다" |
| 상세 저장 요청, 룰렛 상세 | "상세 저장은 출석만 바꾼 기간을 28일로 제한하고 막힌 저장은 요청하지 않으며 룰렛은 그대로다" |
| 기간 오류와 보상 저장의 독립 | "31일 기존 이벤트의 보상 저장은 29일차 이상이 없으면 가능하고 남아 있으면 모두 지울 때까지 막힌다" |
| 활성 `null`, `periodHint` key 유무 | "출석·룰렛은 null 활성 여부에도 토글을 표시하고 false·true 선택 후 저장할 수 있다" |
| 자동 ID·코드, 재조회와 되돌리기 | "등록 ID·코드는 종류와 시작월로 생성하고 수동 수정한 필드만 이후 자동 변경에서 제외한다", "서버 재조회는 수정 중인 탭을 덮어쓰지 않고 되돌리기는 최신 서버 값을 사용한다" |

실행: `node --test --test-concurrency=1` 뒤에 위 테스트 파일, `npm run lint`, `npm run build`. 테스트는 vite 변환만 거치므로 타입 오류는 build로 확인한다.
