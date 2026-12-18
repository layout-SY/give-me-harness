---
name: component-date-picker
description: {{PROJECT_NAME}}의 공용 단일 날짜 DatePicker, 날짜+시각 DateTimePicker, 기간 일시 DateTimeRangePicker, 여러 기간을 표시만 하는 인라인 달력 MultiRangeCalendar(src/shared/ui/date-picker) 사용 및 수정 가이드. 날짜·일시 문자열 계약, 달력 안 시각 선택(calendarTime), 기간 일시 역순·미완성 되돌림, 여러 기간 색칠 표시, Popup 안 달력과 날짜 어댑터 공용 부품을 다룰 때 사용.
---

# DatePicker · DateTimePicker · DateTimeRangePicker · MultiRangeCalendar

## 확인 범위

2026-11-19 관리자 프로젝트 `sy-main` `4ee1c23`의 `{{PATH:common:shared.ui.date-picker.dir}}`, `{{PATH:common:shared.ui.date-range-picker.dir}}`, `{{PATH:admin-ui:tests.date-picker-value-test}}`를 읽어 확인했다. 설치본은 `@heroui/react`·`@heroui/styles` 3.2.4, `react-aria-components` 1.21.0이다. 팝오버를 연 뒤의 동작(시각 칸 반영, 바깥 클릭·Esc 뒤 값, Tab 순서, 포커스 링)은 브라우저에서 확인하지 않았다.

`MultiRangeCalendar`는 2026-12-18 admin-ui `sy-main` `8e53ca6`(해커톤 운영 기간 캘린더 `hackathon-period-calendar` 병합)에서 확인했다. 어댑터 3파일, 소비처, `{{PATH:admin-ui:tests.multi-range-calendar-test}}`와 같은 설치본(`react-stately` 3.50.0 포함)을 읽었다. 칸 누름·드래그·Enter 무반응, hover 없음, 달 이동·방향키, 같은 날 반반 표시, 스크린리더 요약 읽기는 브라우저에서 확인하지 않았다.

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
- `{{PATH:admin-ui:shared.ui.date-picker.multi-range-calendar}}`: 여러 기간을 표시만 하는 인라인 달력 공개 컴포넌트와 `MultiRangeCalendarProps` 타입(`MultiRangeCalendarRange` 타입 재수출)
- `{{PATH:admin-ui:shared.ui.date-picker.multi-range-calendar-value}}`: 표시 기간 정리(`toVisibleMultiRanges`)·칸 표시 조회(`getMultiRangeCellMarks`) 순수 함수. 공급자 import 없음
- `{{PATH:admin-ui:shared.ui.date-picker.multi-range-calendar-css}}`: 달력 폭·칸 높이·기간 띠 색칠(색은 소비처 CSS 변수)

`date-field-*`와 `date-picker.value.ts`는 `DateRangePicker`(`component-date-range-picker`)도 함께 쓰는 어댑터 내부 부품이다. 화면은 공개 컴포넌트 네 개만 import한다.

```ts
import DatePicker from "~/shared/ui/date-picker/date-picker";
import DateTimePicker from "~/shared/ui/date-picker/date-time-picker";
import DateTimeRangePicker, { type DateTimeRangeValue } from "~/shared/ui/date-picker/date-time-range-picker";
import MultiRangeCalendar, { type MultiRangeCalendarRange } from "~/shared/ui/date-picker/multi-range-calendar";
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

사용 예: `{{PATH:admin-ui:pages.hackathon-event.ui.hackathon-event-editor-view}}`("행사 운영 기간 단계별 설정" 카드의 단계 7행. 행 머리는 순번·단계명이고 그 단계명을 `label`로 넘긴다). 이 화면 테스트는 `{{PATH:admin-ui:tests.hackathon-event-editor-view-test}}`다.

## MultiRangeCalendar

여러 기간을 한 달력(1개월, 이전/다음 달 이동)에 색으로 함께 **보이기만 하는** 인라인 달력이다. 날짜를 고를 수 없다. 모양은 `DateTimeRangePicker` 팝오버 달력(HeroUI `RangeCalendar`)과 같다. 도메인 지식이 없다. 라이브러리 연결은 공통 HeroUI 문서 admin-ui `### 날짜·시각 입력`의 인라인 `RangeCalendar` 항목을 함께 본다.

| prop | 기본값 | 설명 |
| --- | --- | --- |
| `label` | 필수 | 달력 접근 이름. react-aria가 뒤에 보이는 달 이름을 붙인다(예: "행사 운영 기간 달력, 2026년 11월") |
| `ranges` | 필수 | `{ start, end, tone, label }[]`. `start`·`end`는 `"YYYY-MM-DD"`(그날 포함). 날짜가 실재하지 않는 기간은 칠하지 않고 요약에도 넣지 않는다. 시작 > 종료면 바꿔 본다. 기간끼리 겹쳐도 그대로 받는다 |
| `focusDate` | 필수 | 보여 줄 달의 기준일 `"YYYY-MM-DD"`(controlled). 실재하지 않는 날짜면 넘기지 않아 라이브러리 기본(오늘)이 된다 |
| `onFocusDateChange` | 필수 | 이전/다음 달·방향키로 초점 날짜가 바뀔 때 `"YYYY-MM-DD"`. 소비처가 `focusDate`에 반영해야 달이 바뀐다 |

동작:

- 늘 읽기 전용이다. 내부에서 `RangeCalendar`에 `isReadOnly`를 넘기고 `value`·`onChange`를 쓰지 않는다. 칸을 누르거나 끌거나 Enter를 눌러도 아무 일이 없고, grid에 `aria-readonly="true"`가 붙으며, HeroUI가 칸 포인터를 꺼 hover 표시도 없다.
- 이전/다음 달 버튼과 방향키 초점 이동은 된다. 읽기 전용 grid도 초점 날짜 칸 하나가 Tab 정지점이다.
- 잠금(권한 없음·요청 중) prop은 없다. 늘 같은 표시 전용이라 소비처는 입력 칸만 잠근다.
- 칸 data 속성(소비처 CSS용): `data-range-tone`(그 날짜를 포함하는 첫 기간, 시작일 순. 같으면 받은 순서), `data-range-tone-secondary`(같은 날 두 번째 기간. 세 번째부터 표시 안 함), `data-range-start`·`data-range-end`(첫 기간의 양 끝, `"true"`).
- 색은 소비처 CSS가 tone별 변수로 정한다. 정하지 않으면 칠하지 않는다.
  - `--multi-range-fill`: 채움. `[data-range-tone="<tone>"]`에서 정한다.
  - `--multi-range-fill-secondary`: 같은 날 두 번째 기간(오른쪽 절반) 채움. `[data-range-tone-secondary="<tone>"]`에서 정한다.
  - `--multi-range-ink`: 채운 칸 글자색. 기본 HeroUI 글자색.
  - `--multi-range-edge`: 띠 테두리. 기본 없음.
  - 크기 변수 `--multi-range-cell-height`: 칸 높이. 기본 2.75rem.
- 같은 날 두 기간은 왼쪽 절반·오른쪽 절반으로 칠하고 모서리를 둥글리지 않는다. 채운 칸 안의 오늘 표시는 진한 채움 위 대비를 위해 글자색 기준 반투명 원으로 바꾼다. 다른 달 칸은 HeroUI가 흐리게 보인다.
- 접근성: 칸 접근 이름은 라이브러리가 날짜로만 만들고 바꿀 공개 방법이 없다. 그래서 표시할 수 있는 기간의 `label`을 받은 순서대로 이어 화면에 보이지 않는 요약(`p.sr-only`, 달력 루트의 형제)으로 두고 루트 `aria-describedby`로 연결한다. 표시할 기간이 없으면 연결하지 않는다. `label`은 문장 단위로 끝나게 쓴다(예: "IDEA 접수 2026. 12. 11. ~ 2026. 12. 13.").
- `value`를 넘기지 않는다. 라이브러리 선택 표시는 기간 하나만 보일 수 있고 tone을 줄 수 없어 기간 표시는 칸 data 속성이 맡는다. 기간끼리 겹침도 판정하지 않는다(같은 날 셋째 기간부터는 칸에 보이지 않고 요약에만 있다).

사용 예(`{{PATH:admin-ui:pages.hackathon-event.ui.hackathon-event-editor-view}}`, "행사 운영 기간 단계별 설정" 카드):

```tsx
// ranges: controller 구간을 화면 단계 순서로 바꾼다. tone은 "<tone>-<toneStep>", label은 보이지 않는 요약 한 줄이다.
// { start: range.startDate, end: range.endDate, tone: "idea-1", label: "IDEA 접수 2026. 12. 11. ~ 2026. 12. 13." }
// 잠금 여부는 넘기지 않는다(늘 표시 전용). 단계 행 머리는 순번·단계명만 두고 색 칩은 없다.
<div className="hackathon-event-schedule">
  <div className="hackathon-event-schedule__calendar">
    <MultiRangeCalendar
      label={PERIOD_CALENDAR_TEXT.calendarLabel} // "행사 운영 기간 달력"
      ranges={toCalendarRanges(periodFields, periodCalendar.ranges)}
      focusDate={periodCalendar.focusDate}
      onFocusDateChange={periodCalendar.onFocusDateChange}
    />
  </div>
  <ol className="hackathon-event-periods">{/* 단계별 순번·단계명 + DateTimeRangePicker */}</ol>
</div>
```

```css
/* 소비처 CSS(hackathon-event.css): 달력 칸 tone별 색 변수 */
.hackathon-event-schedule [data-range-tone="idea-1"] { --multi-range-fill: var(--clr-success-100); }
.hackathon-event-schedule [data-range-tone-secondary="idea-1"] { --multi-range-fill-secondary: var(--clr-success-100); }
.hackathon-event-schedule__calendar { --multi-range-cell-height: 3rem; }
```

- 소비처 배치: 어댑터 CSS는 달력을 감싼 칸 폭을 다 쓴다(HeroUI 기본 15.75rem 고정 폭을 풀었다). 최대 폭과 남는 폭의 자리는 소비처 grid가 정한다. 이 화면(`{{PATH:admin-ui:pages.hackathon-event.ui.hackathon-event-css}}`)은 `grid-template-columns: minmax(18rem, 32rem) minmax(22rem, 32rem)`과 `justify-content: start`로 오른쪽을 비운다. 달력 열 최소 18rem은 HeroUI 기본 폭 15.75rem에 표면 좌우 여백 2rem과 테두리를 더한 값이다. 카드 폭이 두 열 최소 폭보다 좁으면 달력과 목록을 감싼 본문만 `overflow-x: auto`로 가로 스크롤하고, 포커스 링이 잘리지 않게 그 영역에 `margin: -0.25rem; padding: 0.25rem`을 둔다. `DateTimeRangePicker` 팝오버는 body로 portal되어 이 스크롤 영역에 잘리지 않는다.
- 사용처: 확인 명령 `git grep -l "date-picker/multi-range-calendar" -- src`. 확인 기준 결과는 `{{PATH:admin-ui:pages.hackathon-event.ui.hackathon-event-editor-view}}` 1개 파일이다. 보이는 달과 구간은 같은 page의 `use-hackathon-event-period-calendar.ts`(hook)와 `hackathon-event-period-calendar.model.ts`(lib)가 만든다.

## 사용 기준

- 단일 날짜는 `DatePicker`, 날짜와 시각은 `DateTimePicker`, 기간 날짜는 `DateRangePicker`, 기간 일시는 `DateTimeRangePicker`를 쓴다. `<input type="date">`나 달력 UI를 직접 만들지 않는다.
- 기간 일시를 단일 `DateTimePicker` 두 개로 나눠 만들지 않는다.
- 값은 화면·controller가 소유하는 문자열이다. 소비처는 라이브러리 날짜 타입을 알지 않는다.
- 오류는 `error`와 화면 문구로 표시한다.
- 여러 기간을 한 달력에 함께 색으로 보여 줘야 하면 `MultiRangeCalendar`를 쓴다. 값 입력은 각 기간의 `DateTimeRangePicker`가 맡고, 이 달력은 그 값을 보여 주기만 한다.
- `MultiRangeCalendar`를 쓰면 색만으로 기간을 구분하지 않도록 보이는 범례(기간 이름·값)를 소비처가 둔다. 해커톤 화면은 단계 행의 순번·단계명과 입력 상자 값이 그 역할을 한다.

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
- `MultiRangeCalendar`는 표시 전용이다. `isReadOnly`를 늘 넘기고 `isDisabled`로 바꾸지 않는다. `isDisabled`는 이전/다음 달 버튼까지 막는다(react-aria `useCalendarBase`).
- 날짜 선택이 필요해지면 `MultiRangeCalendar`에 선택 prop을 더하기 전에 계약을 다시 정한다. 선택 기능은 이 컴포넌트를 만든 작업에서 한 번 만들었다가 사용자 요청으로 지웠다.
- 칸 표시 조회는 `multi-range-calendar.value.ts`에 둔다. `.tsx`에서 소문자 함수를 export하면 `react-refresh/only-export-components` 오류가 난다. 바꾸면 `{{PATH:admin-ui:tests.multi-range-calendar-test}}`를 함께 고친다.
- `multi-range-calendar.css`는 색을 정하지 않는다. tone 이름과 색 매핑은 소비처 CSS에 둔다. 칸 버튼(`.range-calendar__cell-button`)에는 box-shadow를 주지 않는다(HeroUI 포커스 링이 box-shadow다). 띠 테두리는 칸(바깥 요소)의 안쪽 그림자로 그린다.

## 함께 고칠 테스트

- `{{PATH:admin-ui:tests.date-picker-value-test}}`: 값 판정 순수 함수와 `DatePicker`·`DateTimePicker`·`DateTimeRangePicker`의 닫힌 상태 SSR markup.
- `{{PATH:admin-ui:tests.multi-range-calendar-test}}`(10건): `multi-range-calendar.value.ts` 단위(표시 기간 정리, 칸 표시, 반반, 셋째 미표시)와 `MultiRangeCalendar` SSR(루트 class·접근 이름·보이는 달, 칸 data 속성, 늘 `aria-readonly="true"`인 grid, 이전/다음 달 버튼이 막히지 않음, 요약 연결과 기간이 없을 때 미연결). `data-today`는 실행일에 따라 바뀌어 단언하지 않는다.
- `{{PATH:admin-ui:tests.hackathon-event-editor-view-test}}`(소비처): `DateTimeRangePicker` 행(값 있는 행만 지우기 버튼)과 큰 달력 연결(섹션 본문 순서, 접근 이름·칸 data 속성·요약 연결, 잠금과 관계없이 읽기 전용). 어댑터 markup(`data-slot`, 칸 접근 이름 형식)을 바꾸면 이 테스트의 helper도 함께 본다.
- SSR로 확인되지 않는 항목(화면에서 확인): 칸 누름·드래그·Enter 무반응, hover 표시 없음, 이전/다음 달·방향키 이동, 같은 날 반반 표시, 진한 채움 글자 대비, 스크린리더 요약 읽기.
