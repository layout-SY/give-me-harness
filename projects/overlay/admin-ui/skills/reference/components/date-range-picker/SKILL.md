---
name: component-date-range-picker
description: {{PROJECT_NAME}}의 공용 기간 입력 DateRangePicker(src/shared/ui/date-range-picker) 사용 및 수정 가이드. 기간 검색·기간 설정 입력, DateRange 문자열 계약, 미완성 기간 되돌림과 HeroUI·react-aria 격리 경계를 다룰 때 사용.
---

# DateRangePicker

## 확인 범위

2026-11-19 관리자 프로젝트 `sy-main` `4ee1c23`의 `{{PATH:common:shared.ui.date-range-picker.dir}}`와 `{{PATH:admin-ui:tests.date-picker-value-test}}`를 읽어 확인했다. 이 폴더는 2026-11-12 `5ce540d` 이후 바뀌지 않았다. 같은 기간에 기간 일시 컴포넌트 `DateTimeRangePicker`가 `{{PATH:common:shared.ui.date-picker.dir}}`에 따로 생겼다.

## 대상

- `{{PATH:common:shared.ui.date-range-picker.date-range-picker}}`: 공개 컴포넌트와 `DateRange` 타입
- `{{PATH:admin-ui:shared.ui.date-range-picker.date-range-picker-value}}`: 미완성 기간 판정 순수 함수
- `{{PATH:admin-ui:shared.ui.date-range-picker.date-range-picker-css}}`
- 단일 날짜 어댑터와 함께 쓰는 내부 부품은 `{{PATH:common:shared.ui.date-picker.dir}}`에 있다. 그 폴더는 `component-date-picker` 스킬이 다룬다.

기간 입력을 감싸는 feature 슬라이스는 없다. 화면은 이 컴포넌트를 직접 import한다.

```ts
import DateRangePicker, { type DateRange } from "~/shared/ui/date-range-picker/date-range-picker";
```

기본 내보내기는 `DateRangePicker`, 타입 내보내기는 `DateRange`, `DateRangeValue`, `DateRangePickerProps`다.

## 계약

```ts
interface DateRange { startDate: string; endDate: string } // 두 날짜 모두 "YYYY-MM-DD"
type DateRangeValue = Partial<DateRange>;
```

| prop | 설명 |
| --- | --- |
| `value` | `Partial<DateRange>`. 한쪽만 정해진 중간 상태를 허용한다 |
| `onChange` | `(range: DateRange) => void`. **두 날짜가 모두 정해졌을 때만** 올라온다 |
| `minDate`, `maxDate` | `"YYYY-MM-DD"`. 형식이 맞지 않으면 제한하지 않는다 |
| `isDateDisabled` | `(date: string) => boolean` |
| `label` | 접근 이름(`aria-label`). 없으면 `"날짜 범위 선택"` |
| `disabled` | 상자를 비활성화한다 |

`error`, `readOnly`, `clearable`은 없다. 단일 날짜 어댑터와 다른 점이다. 오류 문구는 화면이 상자 밖에 그린다.

동작:

- 한쪽 날짜만 고르고 달력을 닫거나, 한쪽 또는 일부 칸만 입력하고 벗어나면 **마지막 확정 기간으로 되돌린다.** 그리고 상자 아래에 `"시작일과 종료일을 모두 선택해야 합니다. 이전 기간으로 되돌렸습니다."`를 안내한다.
- 확정 기간이 있는 상태에서 두 칸을 모두 지워도 되돌린다. 기간을 비우는 일은 화면의 [초기화]가 `value`를 바꿔서 한다.
- 안내 문구는 확정값이 바뀌면 사라진다.
- 로케일은 ko-KR로 고정한다. 날짜 칸 순서, 접근 이름, 달력 제목이 브라우저 언어와 관계없이 같다. 월·일은 `2026. 11. 01.`처럼 앞에 0을 붙인다.
- 공용 Popup(`showModal()` dialog) 안에서는 달력을 그 dialog에 portal한다. 달력을 Esc로 닫을 때 Popup까지 닫히지 않게 keyup 한 번을 막는다.

## 사용 기준

- 기간 검색·기간 설정 입력은 이 컴포넌트를 재사용한다. 달력 UI를 직접 만들지 않는다.
- 단일 날짜는 `DatePicker`, 날짜와 시각은 `DateTimePicker`, 기간 일시(시작·종료 시각 포함)는 `DateTimeRangePicker`를 쓴다(`component-date-picker`).
- 이 컴포넌트는 날짜만 받는다. 시각이 필요한 기간에 이 컴포넌트를 고치거나 시각 칸을 붙이지 않는다. `DateTimeRangePicker`는 값 모양(`{ startsAt, endsAt }`), 역순 되돌림, `error`·`readOnly`·`clearable`, 칸 너비 전체 폭이 이 컴포넌트와 다르다.
- 화면 상태는 `Partial<DateRange>`로 보관하고, `onChange`로 확정될 때 질의·폼 상태에 반영한다.
- 날짜는 처음부터 끝까지 `"YYYY-MM-DD"` 문자열로 다룬다. 소비처는 `CalendarDate`, `DateValue` 같은 라이브러리 타입을 알지 않는다.
- `DateRange` 타입이 필요한 model·hook도 이 파일에서 `import type`으로 가져온다.
- 보이는 라벨이 따로 있으면 `label`에 같은 이름을 준다. 예: `cp-notice-form-view`의 `"게시 기간"`.
- 화면이 입력 표시까지 강제로 초기화해야 하면 `key`를 바꿔 다시 만든다. 예: `cp-notice-list-view`의 `key={search.periodInputRevision}`.

## 수정 규칙

- **`@heroui/react`, `react-aria-components`, `@internationalized/date` import는 날짜 어댑터 폴더(`date-range-picker`, `date-picker`) 안에만 둔다.** 문자열과 라이브러리 값 사이의 변환은 어댑터가 모두 흡수한다.
- import 방향은 `date-range-picker → date-picker` 한 방향이다. 이 폴더는 `date-picker`의 내부 부품(`date-field-*`, `date-picker.value.ts`)을 가져다 쓰고, `date-picker` 폴더는 이 폴더를 import하지 않는다. 공용 부품을 고치면 `DatePicker`·`DateTimePicker`·`DateTimeRangePicker`도 함께 바뀐다.
- `date-range-picker.value.ts`에는 공급자 import를 두지 않는다. 판정 규칙을 바꾸면 `{{PATH:admin-ui:tests.date-picker-value-test}}`의 기간 판정 테스트를 함께 고친다.
- 두 날짜가 **모두 달력에 실재할 때만** range 값을 만든다. 부분값과 잘못된 값은 controlled-empty(`null`)로 넘긴다. `parseDate`는 잘못된 값에서 예외를 던진다.
- 같은 문자열이면 같은 range 객체를 넘긴다(`useMemo`). 매 렌더 새 객체를 넘기면 react-aria가 값이 바뀐 것으로 보고 입력 중 표시를 초기화한다.
- 달력 닫힘 경로에서는 다시 마운트하지 않는다. 닫힐 때 HeroUI가 달력 버튼으로 포커스를 돌려주는데, 다시 마운트하면 그 버튼이 사라진다. 되돌림 재마운트는 직접 입력의 포커스 이탈 경로에서만 한다.
- **`DateField.Group`을 일반 `div`로 바꾸지 않는다.** react-aria가 팝오버 앵커를 `GroupContext`로만 연결하므로, 바꾸면 팝오버가 좌상단에 뜬다.
- **`RangeCalendar.Cell`에 children을 주지 않는다.** HeroUI가 `children || formattedDate`로 렌더링하므로 날짜 숫자가 사라진다.
- 상자 테두리는 `date-field-box` 한 겹만 그린다. 기준은 공용 TextInput의 field 토큰이다.
