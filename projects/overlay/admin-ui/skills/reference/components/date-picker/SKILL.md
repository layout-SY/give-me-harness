---
name: component-date-picker
description: {{PROJECT_NAME}}의 공용 단일 날짜 DatePicker, 날짜+시각 DateTimePicker, 기간 일시 DateTimeRangePicker(src/shared/ui/date-picker) 사용 및 수정 가이드. 날짜·일시 문자열 계약, 달력 안 시각 선택(calendarTime), 기간 일시 역순·미완성 되돌림, Popup 안 달력과 날짜 어댑터 공용 부품을 다룰 때 사용.
---

# DatePicker · DateTimePicker · DateTimeRangePicker

## 확인 범위

2026-11-19 관리자 프로젝트 `sy-main` `4ee1c23`의 `{{PATH:common:shared.ui.date-picker.dir}}`, `{{PATH:common:shared.ui.date-range-picker.dir}}`, `{{PATH:admin-ui:tests.date-picker-value-test}}`를 읽어 확인했다. 설치본은 `@heroui/react`·`@heroui/styles` 3.2.4, `react-aria-components` 1.21.0이다. 팝오버를 연 뒤의 동작(시각 칸 반영, 바깥 클릭·Esc 뒤 값, Tab 순서, 포커스 링)은 브라우저에서 확인하지 않았다.

## 대상

- `{{PATH:common:shared.ui.date-picker.date-picker}}`: 단일 날짜 공개 컴포넌트
- `{{PATH:admin-ui:shared.ui.date-picker.date-time-picker}}`: 단일 일시 공개 컴포넌트
- `{{PATH:admin-ui:shared.ui.date-picker.date-time-range-picker}}`: 기간 일시 공개 컴포넌트와 `DateTimeRangeValue` 타입
- `{{PATH:admin-ui:shared.ui.date-picker.date-picker-field}}`: `DatePicker`·`DateTimePicker`의 내부 공통 구현
- `{{PATH:admin-ui:shared.ui.date-picker.date-time-range-field}}`: `DateTimeRangePicker`의 내부 구현
- `{{PATH:admin-ui:shared.ui.date-picker.date-picker-value}}`: 값 판정·정규화 순수 함수와 기본 시각 상수
- `{{PATH:admin-ui:shared.ui.date-picker.date-time-range-value}}`: 기간 일시 판정 순수 함수
- `{{PATH:admin-ui:shared.ui.date-picker.date-field-parts}}`: 로케일, 날짜 칸, 안내, 지우기 버튼, 기간 달력 첫 날짜 감지
- `{{PATH:admin-ui:shared.ui.date-picker.date-field-time}}`: 팝오버 달력 아래 시각 칸
- `{{PATH:admin-ui:shared.ui.date-picker.date-field-portal}}`: dialog 안 달력 portal 대상
- `{{PATH:admin-ui:shared.ui.date-picker.date-field-escape-guard}}`: dialog 안 달력의 Esc keyup 차단
- `{{PATH:common:shared.ui.date-picker.date-picker-css}}`, `date-field-box.css`, `date-field-time.css`, `date-time-range-field.css`

`date-field-*`와 `date-picker.value.ts`는 `DateRangePicker`(`component-date-range-picker`)도 함께 쓰는 어댑터 내부 부품이다. 화면은 공개 컴포넌트 세 개만 import한다.

```ts
import DatePicker from "~/shared/ui/date-picker/date-picker";
import DateTimePicker from "~/shared/ui/date-picker/date-time-picker";
import DateTimeRangePicker, { type DateTimeRangeValue } from "~/shared/ui/date-picker/date-time-range-picker";
```

## 계약

| 컴포넌트 | `value`·`onChange` 값 |
| --- | --- |
| `DatePicker` | `"YYYY-MM-DD"` 또는 `""` |
| `DateTimePicker` | `"YYYY-MM-DDTHH:mm"`(24시간, 분 단위) 또는 `""` |
| `DateTimeRangePicker` | `{ startsAt, endsAt }`. 각각 `"YYYY-MM-DDTHH:mm"` 또는 `""` |

일시는 시간대를 해석하지 않는다. 벽시계 값 그대로이고, KST·브라우저 시간대 변환은 controller가 한다. KST 일시를 서버 UTC ISO로 바꾸는 예는 `{{PATH:admin-ui:pages.hackathon-event.lib.hackathon-event-form-model}}`의 `toUtcIsoFromKstDateTime` 호출이다. 서버 값을 화면에 표시하는 형식은 `util-date-format` 스킬을 따른다.

| prop | 기본값 | 설명 |
| --- | --- | --- |
| `value` | 필수 | 확정값. 빈 값은 `""` |
| `onChange` | 필수 | 확정 변경만 올라온다. 모든 칸을 지우거나 지우기 버튼을 누르면 `""`. 미완성 입력은 올라오지 않는다 |
| `label` | 필수 | 접근 이름(`aria-label`). 보이는 라벨은 화면이 `span.cp-field-label`로 따로 둔다 |
| `minDate`, `maxDate` | 없음 | 세 컴포넌트 모두 날짜 `"YYYY-MM-DD"`로 받는 일 단위 제한이며 그날을 포함한다. `DateTimePicker`·`DateTimeRangePicker`는 최소가 그날 00:00, 최대가 그날 23:59다. 형식이 맞지 않으면 제한하지 않는다 |
| `disabled` | `false` | 비활성 |
| `readOnly` | `false` | 값은 보이지만 고칠 수 없다. 달력·지우기 버튼이 막히고 배경이 읽기 전용 회색이 된다 |
| `error` | `false` | 상자 invalid 테두리. 오류 문구는 화면이 그리고 `aria-describedby`로 연결한다 |
| `aria-describedby` | 없음 | 오류·도움 문구 연결 |
| `aria-required` | `false` | 날짜 칸에 `aria-required`를 단다. 브라우저 기본 검증은 쓰지 않는다 |
| `clearable` | `false` | 값이 있고 비활성·읽기 전용이 아닐 때 상자 안 지우기 버튼을 보인다. `DateTimeRangePicker`는 두 값이 모두 완성일 때만 보인다 |
| `calendarTime` | `false` | `DateTimePicker`만. 달력 팝오버 아래에 시각 칸을 두고, 날짜를 눌러도 팝오버를 닫지 않는다 |

`DatePicker`·`DateTimePicker` 동작:

- 달력에서 날짜를 클릭하면 달력이 닫히고 값이 들어간다(`calendarTime`을 켜지 않은 경우).
  - `DateTimePicker`는 시각이 이미 있으면 유지하고, 없으면 00:00으로 넣는다. 시·분은 입력 칸에서 고친다.
- 일부 칸만 채운 채 벗어나면 **마지막 확정값으로 되돌리고** 상자 아래에 다음 문구를 안내한다.
  - 날짜: `"날짜를 끝까지 입력하지 않아 이전 값으로 되돌렸습니다."`
  - 일시: `"날짜와 시각을 끝까지 입력하지 않아 이전 값으로 되돌렸습니다."`
- 로케일은 ko-KR로 고정한다. 날짜와 시각은 `2026. 11. 01.`, `09:05`처럼 앞에 0을 붙인다.
- 공용 Popup(`showModal()` dialog) 안에서는 달력을 그 dialog에 portal한다. 달력을 Esc로 닫을 때 Popup까지 닫히지 않게 keyup 한 번을 막는다. 공용 Popup은 바꾸지 않는다.

`DateTimePicker calendarTime` 동작:

- 팝오버의 달력 아래에 시각 칸 하나를 둔다. 접근 이름은 `"{label} 시각"`이고 칸 위 글자 `시각`은 `aria-hidden`이다.
- 날짜를 눌러도 닫히지 않는다. 바깥 클릭·Esc·달력 버튼으로 닫는다.
- 값이 있으면 시각을 바꾸는 즉시 확정된다. 값이 비어 있을 때 날짜를 누르면 00:00(또는 먼저 넣은 시각)으로 바로 확정된다.
- 시각 칸의 모든 칸을 지우면 확정값은 그대로다. 시각 칸에 일부만 입력하고 닫으면 안내 없이 버린다.
- 4ee1c23 기준 `calendarTime`을 켠 소비처는 없다.

## DateTimeRangePicker

시작·종료 일시를 한 상자에서 고른다. 기간 날짜만 받는 `DateRangePicker`와 별개 컴포넌트다. `value`·`onChange` 외 props(`label`, `minDate`·`maxDate`, `disabled`, `readOnly`, `error`, `aria-describedby`, `aria-required`, `clearable`)는 단일 컴포넌트와 같다. `calendarTime` prop은 없고 시각 칸은 항상 있다.

- 팝오버는 날짜를 눌러도 닫히지 않고, 달력 아래 `시작 시각`·`종료 시각` 칸을 항상 보인다. 접근 이름은 `"{label} 시작 시각"`, `"{label} 종료 시각"`이다.
- `onChange`는 두 값이 모두 완성되고 종료 ≥ 시작일 때(같은 시각 허용), 또는 지우기 버튼으로 둘 다 `""`일 때만 올라온다.
- 값이 비어 있을 때 달력에서 두 날짜를 고르면 시작 00:00·종료 23:59로 바로 확정한다. 값이 있으면 시각을 유지하고 날짜만 바꾼다.
- 다음 경우 올리지 않고 마지막 확정 기간으로 되돌리며 상자 아래에 안내한다.
  - 한쪽·일부 칸만 입력, 달력에서 첫 날짜만 고르고 닫음, 확정 기간이 있는데 두 칸을 직접 모두 지움: `"시작 일시와 종료 일시를 모두 입력해야 합니다. 이전 기간으로 되돌렸습니다."`
  - 종료 < 시작: `"종료 일시가 시작 일시보다 빠릅니다. 이전 기간으로 되돌렸습니다."`
- 기간을 비우는 방법은 지우기 버튼(`clearable`)뿐이다. 지우기 결과는 `{ startsAt: "", endsAt: "" }`이다.
- 받은 값이 한쪽만 있거나 형식이 맞지 않으면 빈 표시로 둔다.
- ko-KR 로케일·앞자리 0, 공용 Popup 안 portal과 Esc keyup 차단은 단일 컴포넌트와 같다.
- 칸 너비 전체를 쓴다(`DateRangePicker`는 내용 폭). 시작·종료 일시 내용(약 22rem)보다 좁은 칸에서는 상자 밖으로 넘친다.

```tsx
<DateTimeRangePicker
  label={field.label}
  value={values.schedule[field.key]}
  readOnly={isInputLocked}
  clearable
  error={hasRowError}
  aria-describedby={describedBy}
  onChange={(value) => controller.onPeriodChange(field.key, value)}
/>
```

사용 예: `{{PATH:admin-ui:pages.hackathon-event.ui.hackathon-event-editor-view}}`(행사 운영 7개 기간, 보이는 행 이름을 `label`로 넘긴다). 이 화면 테스트는 `{{PATH:admin-ui:tests.hackathon-event-editor-view-test}}`다.

## 사용 기준

- 단일 날짜는 `DatePicker`, 날짜와 시각은 `DateTimePicker`, 기간 날짜는 `DateRangePicker`, 기간 일시는 `DateTimeRangePicker`를 쓴다. `<input type="date">`나 달력 UI를 직접 만들지 않는다.
- 기간 일시를 단일 `DateTimePicker` 두 개로 나눠 만들지 않는다.
- 값은 화면·controller가 소유하는 문자열이다. 소비처는 라이브러리 날짜 타입을 알지 않는다.
- 오류는 `error`와 화면 문구로 표시한다.

```tsx
<span className="cp-field-label">종료일</span>
<DatePicker label="종료일" value={endsOn} onChange={onEndsOnChange} minDate={today} error={Boolean(endsOnError)} aria-describedby="ends-on-error" />
```

## 수정 규칙

- **`@heroui/react`, `react-aria-components`, `@internationalized/date` import는 날짜 어댑터 폴더(`date-picker`, `date-range-picker`) 안에만 둔다.**
- `date-picker.value.ts`, `date-time-range.value.ts`, `date-field-portal.ts`, `date-field-escape-guard.ts`의 판정 함수는 공급자 import가 없는 순수 함수로 유지한다. 바꾸면 `{{PATH:admin-ui:tests.date-picker-value-test}}`를 함께 고친다.
- import 방향은 `date-range-picker → date-picker` 한 방향이다. `date-time-range-*`는 `date-range-picker` 폴더와 그 CSS를 import하지 않는다.
- 기본 시각은 `date-picker.value.ts`의 `DATE_TIME_DEFAULT_TIME`(`"00:00"`)과 `DATE_TIME_RANGE_DEFAULT_TIME`(시작 `"00:00"`·종료 `"23:59"`)에 둔다. `minDate`·`maxDate` 경계의 00:00·23:59는 의미가 달라 이 상수를 쓰지 않는다.
- 라이브러리 값은 `isDatePickerValue`가 참일 때만 만든다(`parseDate`, `parseDateTime`은 잘못된 값에서 예외를 던진다). 그 밖에는 빈 표시(`null`)로 둔다. 기간 일시는 `getCompleteDateTimeRange`가 null이 아닐 때만 만든다.
- `toDatePickerValue`는 라이브러리가 만들지 않는 형식을 어댑터 구성 오류로 보고 예외를 던진다. 시간대가 포함되거나 granularity가 다른 경우다. 이 예외를 삼키지 않는다.
- 같은 문자열이면 같은 라이브러리 값 객체를 넘긴다(`useMemo`). 매 렌더 새 객체를 넘기면 입력 중 표시가 초기화된다.
- HeroUI 3.2.4는 패키지 루트에서 `DateInputGroup`을 내보내지 않는다. 그래서 입력 상자는 `DateField` compound(`DateField.Group` 등)로 쓴다. **`DateField.Group`을 일반 `div`로 바꾸지 않는다.** 바꾸면 팝오버 앵커가 사라진다.
- **`Calendar.Cell`·`RangeCalendar.Cell`에 children을 주지 않는다.** 날짜 숫자가 사라진다.
- 팝오버 시각 칸은 `TimeField.Segment`를 쓴다. `DateFieldSegment`를 쓰면 닫힌 상자의 채움 상태 보고를 덮어쓴다.
- `calendarTime`과 `DateTimeRangePicker`는 바깥 클릭·Esc로 닫힐 때 라이브러리 닫힘 확정을 거치지 않는다. 그래서 `date-field-time.tsx`가 「값 없음 + 임시 날짜 있음」을 감지해 기본 시각으로 바로 확정한다. 이 감지를 지우면 날짜만 고르고 바깥을 누른 값이 사라진다.
- 기간 일시의 직접 입력 되돌림은 재마운트(`key`)로 하고, 역순 되돌림은 재마운트 없이 안내만 한다. 달력 닫힘 경로에서는 재마운트하지 않는다.
- portal prop 이름(`UNSTABLE_portalContainer`)은 `date-field-portal.ts`에만 둔다. HeroUI·react-aria를 갱신할 때 이 이름을 다시 확인한다.
- native 검증은 쓰지 않는다(`validationBehavior="aria"`). 숨은 input이 폼 제출을 말없이 막을 수 있기 때문이다.
- 상자 테두리는 `date-field-box` 한 겹만 그린다. 기준은 공용 TextInput의 field 토큰이다. 시각 칸 상자도 `date-field-box`를 함께 붙인다.
- `DateTimeRangePicker`의 class는 `date-time-range-field*`다. HeroUI 루트 class `date-range-picker`와 같은 이름을 쓰면 상자 안 요소가 세로로 쌓인다.
- 팝오버를 연 뒤의 동작은 SSR 테스트로 확인되지 않는다. 바꾸면 화면에서 날짜 클릭 후 열림 유지, 시각 반영, 바깥 클릭·Esc 뒤 값, Tab 순서를 확인한다.
