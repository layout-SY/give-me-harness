---
name: component-date-picker
description: {{PROJECT_NAME}}의 공용 단일 날짜 DatePicker와 날짜+시각 DateTimePicker(src/shared/ui/date-picker) 사용 및 수정 가이드. 날짜·일시 문자열 계약, 미완성 입력 되돌림, Popup 안 달력과 날짜 어댑터 공용 부품을 다룰 때 사용.
---

# DatePicker · DateTimePicker

## 대상

- `src/shared/ui/date-picker/date-picker.tsx`: 단일 날짜 공개 컴포넌트
- `src/shared/ui/date-picker/date-time-picker.tsx`: 날짜+시각 공개 컴포넌트
- `src/shared/ui/date-picker/date-picker-field.tsx`: 두 컴포넌트의 내부 공통 구현
- `src/shared/ui/date-picker/date-picker.value.ts`: 값 판정·정규화 순수 함수
- `src/shared/ui/date-picker/date-field-parts.tsx`: 로케일, 날짜 칸, 안내, 지우기 버튼
- `src/shared/ui/date-picker/date-field-portal.ts`: dialog 안 달력 portal 대상
- `src/shared/ui/date-picker/date-field-escape-guard.ts`: dialog 안 달력의 Esc keyup 차단
- `src/shared/ui/date-picker/date-picker.css`, `date-field-box.css`

`date-field-*`와 `date-picker.value.ts`는 `DateRangePicker`(`component-date-range-picker`)도 함께 쓰는 어댑터 내부 부품이다. 화면은 공개 컴포넌트 두 개만 import한다.

```ts
import DatePicker from "~/shared/ui/date-picker/date-picker";
import DateTimePicker from "~/shared/ui/date-picker/date-time-picker";
```

## 계약

| 컴포넌트 | `value`·`onChange` 값 |
| --- | --- |
| `DatePicker` | `"YYYY-MM-DD"` 또는 `""` |
| `DateTimePicker` | `"YYYY-MM-DDTHH:mm"`(24시간, 분 단위) 또는 `""` |

일시는 시간대를 해석하지 않는다. 벽시계 값 그대로이고, KST·브라우저 시간대 변환은 controller가 한다.

| prop | 기본값 | 설명 |
| --- | --- | --- |
| `value` | 필수 | 확정값. 빈 값은 `""` |
| `onChange` | 필수 | 확정 변경만 올라온다. 모든 칸을 지우거나 지우기 버튼을 누르면 `""`. 미완성 입력은 올라오지 않는다 |
| `label` | 필수 | 접근 이름(`aria-label`). 보이는 라벨은 화면이 `span.cp-field-label`로 따로 둔다 |
| `minDate`, `maxDate` | 없음 | 두 컴포넌트 모두 날짜 `"YYYY-MM-DD"`로 받는 일 단위 제한이며 그날을 포함한다. `DateTimePicker`는 최소가 그날 00:00, 최대가 그날 23:59다. 형식이 맞지 않으면 제한하지 않는다 |
| `disabled` | `false` | 비활성 |
| `readOnly` | `false` | 값은 보이지만 고칠 수 없다. 달력·지우기 버튼이 막히고 배경이 읽기 전용 회색이 된다 |
| `error` | `false` | 상자 invalid 테두리. 오류 문구는 화면이 그리고 `aria-describedby`로 연결한다 |
| `aria-describedby` | 없음 | 오류·도움 문구 연결 |
| `aria-required` | `false` | 날짜 칸에 `aria-required`를 단다. 브라우저 기본 검증은 쓰지 않는다 |
| `clearable` | `false` | 값이 있고 비활성·읽기 전용이 아닐 때 상자 안 지우기 버튼을 보인다 |

동작:

- 달력에서 날짜를 클릭하면 달력이 닫히고 값이 들어간다.
  - `DateTimePicker`는 시각이 이미 있으면 유지하고, 없으면 00:00으로 넣는다. 시·분은 입력 칸에서 고친다.
- 일부 칸만 채운 채 벗어나면 **마지막 확정값으로 되돌리고** 상자 아래에 다음 문구를 안내한다.
  - 날짜: `"날짜를 끝까지 입력하지 않아 이전 값으로 되돌렸습니다."`
  - 일시: `"날짜와 시각을 끝까지 입력하지 않아 이전 값으로 되돌렸습니다."`
- 로케일은 ko-KR로 고정한다. 날짜와 시각은 `2026. 11. 01.`, `09:05`처럼 앞에 0을 붙인다.
- 공용 Popup(`showModal()` dialog) 안에서는 달력을 그 dialog에 portal한다. 달력을 Esc로 닫을 때 Popup까지 닫히지 않게 keyup 한 번을 막는다. 공용 Popup은 바꾸지 않는다.

## 사용 기준

- 단일 날짜는 `DatePicker`, 날짜와 시각은 `DateTimePicker`, 기간은 `DateRangePicker`를 쓴다. `<input type="date">`나 달력 UI를 직접 만들지 않는다.
- 값은 화면·controller가 소유하는 문자열이다. 소비처는 라이브러리 날짜 타입을 알지 않는다.
- 오류는 `error`와 화면 문구로 표시한다.

```tsx
<span className="cp-field-label">종료일</span>
<DatePicker label="종료일" value={endsOn} onChange={onEndsOnChange} minDate={today} error={Boolean(endsOnError)} aria-describedby="ends-on-error" />
```

## 수정 규칙

- **`@heroui/react`, `react-aria-components`, `@internationalized/date` import는 날짜 어댑터 폴더(`date-picker`, `date-range-picker`) 안에만 둔다.**
- `date-picker.value.ts`, `date-field-portal.ts`, `date-field-escape-guard.ts`의 판정 함수는 공급자 import가 없는 순수 함수로 유지한다. 바꾸면 `tests/date-picker-value.test.mjs`를 함께 고친다.
- 라이브러리 값은 `isDatePickerValue`가 참일 때만 만든다(`parseDate`, `parseDateTime`은 잘못된 값에서 예외를 던진다). 그 밖에는 빈 표시(`null`)로 둔다.
- `toDatePickerValue`는 라이브러리가 만들지 않는 형식을 어댑터 구성 오류로 보고 예외를 던진다. 시간대가 포함되거나 granularity가 다른 경우다. 이 예외를 삼키지 않는다.
- 같은 문자열이면 같은 라이브러리 값 객체를 넘긴다(`useMemo`). 매 렌더 새 객체를 넘기면 입력 중 표시가 초기화된다.
- HeroUI 3.2.4는 패키지 루트에서 `DateInputGroup`을 내보내지 않는다. 그래서 입력 상자는 `DateField` compound(`DateField.Group` 등)로 쓴다. **`DateField.Group`을 일반 `div`로 바꾸지 않는다.** 바꾸면 팝오버 앵커가 사라진다.
- **`Calendar.Cell`에 children을 주지 않는다.** 날짜 숫자가 사라진다.
- portal prop 이름(`UNSTABLE_portalContainer`)은 `date-field-portal.ts`에만 둔다. HeroUI·react-aria를 갱신할 때 이 이름을 다시 확인한다.
- native 검증은 쓰지 않는다(`validationBehavior="aria"`). 숨은 input이 폼 제출을 말없이 막을 수 있기 때문이다.
- 상자 테두리는 `date-field-box` 한 겹만 그린다. 기준은 공용 TextInput의 field 토큰이다.
