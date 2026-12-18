---
name: reference-ui-library-heroui
description: admin-ui·user-ui의 HeroUI v3 기반 shared/ui 어댑터를 재사용하거나 수정할 때 확인할 프로젝트별 버전·스타일·입출력 계약.
---

# HeroUI

이 문서의 구현 근거는 프로젝트별 절에 한정한다. 한 프로젝트의 어댑터 계약을 다른 프로젝트에 적용하지 않는다.

## admin-ui

### 목적과 확인 범위

버튼·선택·모달 등 기본 UI를 기존 디자인·입출력 계약으로 제공한다. 2026-11-10 관리자 프로젝트 `sy-main` `c30f265`의 선언은 `@heroui/react ^3.2.3`, package-lock.json과 설치본은 `@heroui/react`·`@heroui/styles` 모두 **3.2.4**다. 사용자 프로젝트 또는 다른 major 버전에 그대로 적용하지 않는다.

기존 `{{PATH:common:shared.ui.dir}}` 어댑터를 사용한다. `{{PATH:admin-ui:app.styles.heroui-css}}`에서 `tailwindcss`와 `@heroui/react/styles`를 import한다. 확인한 프로젝트 구성은 HeroUI Provider를 추가하지 않는다. 다른 버전의 초기화 코드를 혼합하지 않는다.

### 어댑터 계약

| 어댑터 | 프로젝트 입력 → 라이브러리 연결 |
| --- | --- |
| `button/button.tsx` | `onClick()` → `onPress`; `disabled` → `isDisabled`; `isLoading` → `isPending` |
| Button의 `className` | 전체 문자열이 `primary/secondary/outline/cancel/ghost/danger` 중 하나일 때 variant 매핑. 여러 클래스를 토큰별로 해석하지 않는다. 미일치 기본은 primary |
| Button의 `fullWidth` | 기본 true. 인라인 버튼에는 false 명시 |
| `dropdown/dropdown.tsx` | `index` → `Select.selectedKey`; `onSelect(type, index)`에 인덱스 전달. null 또는 같은 인덱스 재선택은 -1. 빈 items는 disabled. `fitContent`(기본 false): false면 `fullWidth`, true면 `fullWidth`를 끄고 root class `dropdown--fit` + trigger 안 측정용 grid. 아래 `### Select 내용 폭(fitContent)` 참조 |
| `modal/modal.tsx` | `open` → `Modal.Root.isOpen`; `onOpenChange(false)` → `close()` |
| `category/category-badge.tsx` | `category`(대문자로 정규화해 `title`·`data-category`), `color?`(`purple/gray/green/blue` → Chip `accent/default/success/accent`), `label?`, `imageUrl?`. 빈 `category`는 `null`. 아래 `### Chip` 참조 |
| `status/status-badge.tsx` | `status?`, `label`, `variant?`(`default/compact` → Chip `size` `md/sm`), `color?`. `status`가 없으면 Chip 없이 `-`를 표시. `status-badge.css`가 Chip 배경·여백·모서리를 덮어 점+텍스트로 그리고 점은 `data-color`가 있을 때만 그린다. 그래서 두 variant의 모양은 같다 |
| `text-input/text-input.tsx` | `InputGroup` + `InputGroup.Input`. `disabled` → `isDisabled`; `error` → wrapper `data-invalid`(시각 상태만); `enableClear`(기본 true)·`enableShow`(기본 false)·`unit`·`action`은 Suffix. 아래 `### TextInput과 스크롤 영역 잘림` 참조 |
| `date-picker/date-picker.tsx`·`date-time-picker.tsx` | 문자열 `value` → `DatePicker.Root value`(`parseDate`·`parseDateTime`, `useMemo`); 라이브러리 `onChange` → 문자열; `disabled`·`readOnly`·`error` → `isDisabled`·`isReadOnly`·`isInvalid`; `aria-required` → `isRequired`; `calendarTime` → `shouldCloseOnSelect={false}` + 팝오버 `TimeField`. 아래 `### 날짜·시각 입력` 참조 |
| `date-picker/date-time-range-picker.tsx` | `{ startsAt, endsAt }` → 두 값이 모두 실재할 때만 `DateRangePicker.Root value`(`RangeValue`), 아니면 `null`; `shouldCloseOnSelect={false}` + 시작·종료 `TimeField`. 아래 `### 날짜·시각 입력` 참조 |
| `date-range-picker/date-range-picker.tsx` | `Partial<DateRange>` → 두 날짜가 모두 실재할 때만 `RangeValue`, 아니면 `null`; `onChange`는 두 날짜 확정 때만. 아래 `### 날짜·시각 입력` 참조 |
| `date-picker/multi-range-calendar.tsx` | 인라인 `RangeCalendar`, 표시 전용. `isReadOnly` 고정(`isDisabled`는 쓰지 않음); `value`·`onChange`는 넘기지 않음; `focusDate` → `focusedValue`(`parseDate`, `useMemo`, 실재하는 날짜일 때만), `onFocusChange` → `onFocusDateChange("YYYY-MM-DD")`; `ranges` → `RangeCalendar.Cell`의 `data-range-tone`·`data-range-tone-secondary`·`data-range-start`·`data-range-end`; 기간 요약(`p.sr-only`) → 루트 `aria-describedby`. 아래 `### 날짜·시각 입력` 참조 |

페이지·기능은 라이브러리를 직접 import하지 않고 공용 어댑터를 사용한다. EC의 key 기반 계약은 `{{PATH:admin-ui:widgets.ec.ui.ec-select}}`가 index 기반 Dropdown을 감싼다. API key·DTO를 라이브러리 선택 상태로 직접 노출하지 않는다.

```tsx
import Button from "~/shared/ui/button/button";

<Button className="primary" fullWidth={false} onClick={onSubmit}>저장</Button>
```

모달 내용의 제목·접근성 이름, 선택 입력의 `ariaLabel`·label은 소비처에서 확인한다. 모달 닫힘은 위 callback에 연결되며 버전 변경 시 ESC·백드롭 동작도 검증한다. Pagination 등 표에 없는 어댑터는 실제 파일을 읽고 판단한다. Table·KpiCard·FilterTabs·Dialog(`useDialog`)는 이 문서만으로 HeroUI 컴포넌트라고 판단하지 않는다.

### Select 내용 폭(fitContent)

2026-12-15 admin-ui `sy-main` `30bb23a`의 `{{PATH:common:shared.ui.dropdown.dropdown}}`·`{{PATH:common:shared.ui.dropdown.dropdown-css}}`와 설치본 `@heroui/react`·`@heroui/styles` 3.2.4(`select.js`, `select.styles.js`, `select.css`)를 확인했다. 화면 사용 기준은 컴포넌트 스킬 `component-dropdown`을 따른다. 화면은 `Dropdown`이나 이를 감싼 `EcSelect`(`{{PATH:admin-ui:widgets.ec.ui.ec-select}}`)의 `fitContent`만 쓴다.

- HeroUI 구조: `div.select[data-slot=select]` > `button.select__trigger`(inline-flex, `min-h-9 px-3 py-2`, 인디케이터가 있으면 `pe-7`) > `span.select__value`(`flex-1 text-base sm:text-sm wrap-break-word`) + `svg.select__indicator`(absolute). `.select`는 `flex flex-col`이라 trigger가 root 폭으로 늘어난다.
- `fullWidth`는 `selectVariants`의 `fullWidth: true`가 root에 `select--full-width`, trigger에 `select__trigger--full-width`를 더하고 두 class가 `width: 100%`다. 라이브러리 기본값은 false다.
- `fullWidth`를 꺼도 root는 블록 수준 flex라 일반 블록 안에서는 칸을 채운다. 내용 폭은 바깥 칸이 내용 폭으로 계산될 때만 생기고(FilterBar `size: "content"`, 목록 툴바), 그때 trigger 폭은 `Select.Value` 글자 길이를 따라가 선택값이 바뀌면 흔들린다.
- 그래서 `fitContent`는 `Select.Trigger` 안에 `span.dropdown__fit`(inline-grid)을 두고 `Select.Value`와 측정용 `span.dropdown__measure`(`aria-hidden`, `visibility: hidden`, `height: 0; overflow: hidden`, `pointer-events: none`)를 `grid-area: 1 / 1`로 겹친다. 칸 폭은 가장 긴 문구의 폭이 되고 JS 측정은 없다. 측정 문구는 `label`이 있으면 `label` 하나, 없으면 `placeholder`와 항목 label(중복·빈 문자열 제외)이다. `Select.Value`는 Select context로 동작하므로 trigger의 직계 자식이 아니어도 된다.
- 측정용 글자 크기는 `.select__value`와 같게 1rem, 40rem(640px) 이상에서 0.875rem으로 어댑터 CSS에 적었다. HeroUI가 `.select__value` 글자 크기나 trigger 여백을 바꾸면 폭이 어긋난다.
- `.select__popover`는 `min-w-(--trigger-width)`라 trigger 폭 이상으로 열린다.
- `dropdown.css`는 layer 밖에 있지만 `.dropdown--fit` 아래 새 class만 다루고 HeroUI `.select*` 규칙을 덮지 않는다.
- 접근성: trigger 이름은 react-aria가 value·label로 계산한다. 측정용 요소는 `aria-hidden`과 `visibility: hidden`으로 빠진다. 포커스 ring은 HeroUI 그대로이며 상자 밖에 그려지므로 `### TextInput과 스크롤 영역 잘림`의 주의가 같다.

```tsx
// 어댑터 내부(dropdown.tsx). 화면은 Dropdown/EcSelect의 fitContent만 쓴다.
<Select fullWidth={!fitContent} className={fitContent ? "dropdown--fit" : undefined} /* … */>
  <Select.Trigger>
    {fitContent ? (
      <span className="dropdown__fit">
        {value}
        {measureTexts.map((text) => (
          <span key={text} className="dropdown__measure" aria-hidden="true">
            {text}
          </span>
        ))}
      </span>
    ) : (
      value
    )}
    <Select.Indicator />
  </Select.Trigger>
  {/* Popover·ListBox는 기본 경로와 같다 */}
</Select>
```

- 검증: lint·build 통과만으로 완료 처리하지 않는다. 선택 전후 trigger 폭, 640px 경계 양쪽, 포커스 ring, 팝오버 폭은 화면에서 확인한다.

### Chip

2026-10-27 `feature/ec-admin-ui` `d101e48`의 `CategoryBadge`·`StatusBadge`와 설치본 3.2.4를 확인했다. 이 commit은 2026-10-29 `3b6744b`로 `sy-main`에 병합됐고, 두 어댑터 파일은 2026-11-10 `sy-main` `c30f265`과 같다. 알약 안 왼쪽에 원형 이미지를 넣는 사용법이 이 절의 대상이다.

- HeroUI `Chip`(`dist/components/chip/chip.js`)은 `children`이 문자열·숫자일 때만 `ChipLabel`(`span[data-slot="chip-label"]`, `.chip__label`)로 감싼다. fragment·요소·배열은 그대로 렌더한다. `Chip`은 `Chip.Root`·`Chip.Label`을 가진 compound다.
- 문자열 라벨은 그대로 넘긴다. `Chip.Label`로 다시 감싸면 `.chip__label`이 이중으로 생긴다.
- 이미지와 라벨을 함께 넣을 때는 자동 감싸기가 없다. `<img>`를 Chip의 직계 자식으로 두고 라벨만 `<Chip.Label>`로 감싼다. 이미지는 `.chip`의 flex 정렬과 gap을 그대로 받는다.
- 이미지는 옆 라벨과 같은 정보이므로 장식 이미지(`alt=""`)로 두고 `loading="lazy"`를 준다. 의미는 텍스트 라벨이 전달한다.
- `.chip`·`.chip__label`과 수정자는 `layer(components)` 안에 있다. layer 밖의 어댑터 CSS가 명시도와 관계없이 우선하므로 `.category-badge--with-image .chip__label { padding-left: 0 }`, `.status-badge .chip__label { padding-inline: 0 }`이 HeroUI 기본 여백을 덮는다. 어댑터 CSS를 `@layer` 안으로 옮기거나 HeroUI 스타일 import 방식을 바꾸면 이 우선순위가 바뀌므로 알약 여백과 색을 다시 확인한다.
- `Chip`은 `{{PATH:common:shared.ui.dir}}` 어댑터(`category-badge`, `status-badge`, `author/author-badge`) 안에서만 import한다. 기능·페이지는 어댑터를 쓰고 `Chip`·`.chip*` class를 직접 쓰지 않는다. 색·라벨·이미지 URL은 호출부가 정해 넘기며 어댑터는 API·상태를 모른다.

```tsx
// CategoryBadge 내부: imageUrl이 공백이 아닌 문자열일 때만 이미지를 그린다.
<Chip className={`category-badge category-badge--${color} category-badge--with-image`} color="accent">
  <img className="category-badge__image" src={imageUrl} alt="" loading="lazy" />
  <Chip.Label>{label}</Chip.Label>
</Chip>

// 사용처
<CategoryBadge category="POLICY" color="blue" label="정책" />
<CategoryBadge category={item.label} label={item.label} imageUrl={item.iconUrl} color={item.color} />
```

### TextInput과 스크롤 영역 잘림

2026-11-10 `sy-main` `c30f265`의 `{{PATH:common:shared.ui.text-input.text-input}}`·`text-input.css`, `{{PATH:admin-ui:shared.assets.css._cp-admin-css}}`(`13283d5`)와 `@heroui/styles` 3.2.4 설치본을 확인했다.

- props는 `InputHTMLAttributes<HTMLInputElement>`에서 `size`·`color`를 뺀 것과 `enableClear?`·`enableShow?`·`error?`·`onClear?`·`action?`·`unit?`이다. 나머지 props는 `InputGroup.Input`에 펼친다. `type`은 spread보다 앞에서 정해지므로 호출부가 넘긴 값이 우선한다.
- Suffix 순서는 clear → show → unit → action이고 하나도 없으면 렌더하지 않는다. clear·show 버튼은 `tabIndex={-1}`이며, clear는 `value`가 있고 disabled·readOnly가 아닐 때만 보인다. 값 비우기는 `onClear`에서 호출부가 한다. `unit`을 주면 wrapper에 `data-unit`이 붙는다.
- `error`는 시각 상태만 바꾼다. `aria-invalid`·`aria-describedby`·label 연결은 호출부가 `<input>`에 넘긴다.
- 테두리·radius·hover·focus는 HeroUI `.input-group`이 그린다. 기본 테마는 `--field-border-width: 0px`·`--field-border: transparent`이고 경계는 `--field-shadow`로 표현한다. field 토큰을 바꾸면 TextInput·Select 등 모든 입력이 바뀐다.
- 상자 밖으로 그려지는 표시는 InputGroup 포커스 ring, invalid outline, Select 트리거·Button 키보드 포커스 ring + offset이다(합쳐서 최대 약 4px). ring·outline은 레이아웃 크기에 들어가지 않아 `overflow`가 `visible`이 아닌 조상의 경계에 붙으면 잘린다. `overflow-y: auto`만 줘도 `overflow-x`가 `auto`로 계산된다.
- 보정은 입력 어댑터나 토큰이 아니라 스크롤 영역에서 한다. 공용 팝업 본문은 `.cp-popup__body { margin: -0.25rem; padding: 0.25rem; overflow-y: auto; }`로 4px 안쪽 여백과 같은 크기의 음수 바깥 여백을 준다. 바깥 여백이 없는 스크롤 영역에 같은 방식을 쓰면 늘어난 4px가 부모 밖으로 나간다.
- 링 잘림은 빌드나 정적 검사로 확인되지 않는다. 화면에서 마지막·좌우 끝 입력에 포커스하고 Tab으로 Select·Button 포커스를 확인한다.

### 날짜·시각 입력

2026-11-19 `sy-main` `4ee1c23`의 `{{PATH:common:shared.ui.date-picker.dir}}`·`{{PATH:common:shared.ui.date-range-picker.dir}}`와 설치본 `@heroui/react`·`@heroui/styles` 3.2.4, `react-aria-components` 1.21.0, `react-stately` 3.50.0, `@internationalized/date` 3.12.4를 확인했다. 문자열 값 계약·되돌림 문구·사용 기준은 컴포넌트 스킬 `component-date-picker`(`DatePicker`·`DateTimePicker`·`DateTimeRangePicker`)와 `component-date-range-picker`(`DateRangePicker`)가 정본이다. 서버 값의 표시 형식은 `util-date-format`을 따른다. 팝오버를 연 뒤의 동작은 브라우저에서 확인하지 않았다.

공통 경계:

- `@heroui/react`, `react-aria-components`, `@internationalized/date` import는 날짜 어댑터 폴더(`date-picker`, `date-range-picker`) 안에만 둔다. import 방향은 `date-range-picker → date-picker` 한 방향이다.
- HeroUI 3.2.4는 루트에서 `DateInputGroup`을 내보내지 않는다. 입력 상자는 `DateField` compound(`DateField.Group`·`Input`·`Suffix`)로 쓴다. `DateField.Group`은 react-aria `Group`이라 팝오버 앵커(`GroupContext`)가 된다. 일반 `div`로 바꾸면 팝오버가 좌상단에 뜬다.
- `Calendar.Cell`·`RangeCalendar.Cell`에 children을 주지 않는다. HeroUI가 `children || formattedDate`로 그려 날짜 숫자가 사라진다.
- 로케일은 어댑터 루트를 HeroUI `I18nProvider locale="ko-KR"`(`DateFieldLocale`)로 감싸 고정한다. 앱 전체 Provider는 두지 않는다. `shouldForceLeadingZeros`로 `2026. 11. 01.`·`09:05` 형식을 만든다. 일시는 `granularity="minute"`, `hourCycle={24}`다.
- 일시 어댑터(`DatePicker`·`DateTimePicker`·`DateTimeRangePicker`)는 `validationBehavior="aria"`와 `isInvalid={error}`(늘 boolean)를 넘긴다. react-stately는 `isInvalid`가 `undefined`가 아니면 그 값을 먼저 써서 min·max·역순 기본 invalid 표시가 숨는다. `DateRangePicker`는 두 prop을 넘기지 않는다.
- 같은 문자열이면 같은 라이브러리 값 객체를 넘긴다(`useMemo`). 라이브러리 값은 계약 판정이 참일 때만 만든다. `parseDate`·`parseDateTime`은 잘못된 값에서 예외를 던진다.
- 공용 Popup(dialog) 안에서는 팝오버 portal 대상을 가장 가까운 `dialog`로 준다. prop 이름 `UNSTABLE_portalContainer`는 `date-field-portal.ts`에만 둔다.

picker 루트와 닫힘:

- `DatePicker.Root`·`DateRangePicker.Root`는 열린 동안 수정 키 없는 keydown이 있었으면 닫힐 때 `requestAnimationFrame`으로 달력 버튼에 포커스를 돌린다. 그래서 닫힘 경로에서 어댑터를 재마운트하지 않는다. 되돌림 재마운트(`key`)는 직접 입력의 포커스 이탈(`onBlur`) 경로에서만 한다.
- 루트 class는 `date-picker`·`date-range-picker`(세로 flex)다. 어댑터 class를 같은 이름으로 두면 상자 안 요소가 세로로 쌓인다. 어댑터는 `date-range-picker-field`·`date-time-range-field`처럼 다른 이름을 쓴다.
- `shouldCloseOnSelect` 기본은 `true`(react-stately `props.shouldCloseOnSelect ?? true`)다. `DateTimePicker calendarTime`과 `DateTimeRangePicker`만 `false`를 넘긴다.
- react-stately의 닫힘 확정(값이 비었고 임시 날짜가 있으면 기본 시각으로 확정)은 `state.setOpen(false)`에만 있다. 어댑터 주석 기준으로 바깥 클릭·Esc 닫힘은 이 경로를 거치지 않는다. 그래서 `shouldCloseOnSelect={false}`인 어댑터는 팝오버 안 시각 칸 부품(`date-field-time.tsx`)이 같은 조건을 감지해 `setTimeValue`·`setTimeRange`로 바로 확정한다. 기본 시각은 single 00:00, range 시작 00:00·종료 23:59다.
- 입력 칸 채움 상태는 `DateFieldStateContext`에서 읽는다(`DateFieldSegment`). 기간 달력의 첫 클릭(anchor)은 `RangeCalendarStateContext.anchorDate`로 읽는다(`RangeCalendarAnchorProbe`).

`TimeField`(팝오버 시각 칸):

- `TimeField`는 compound다. `Root`와 `DateField`와 같은 `DateInputGroup` 부품(`Group`·`Input`·`InputContainer`·`Segment`·`Prefix`·`Suffix`)을 가진다. 그래서 상자 class가 닫힌 날짜 상자와 같고 `date-field-box` 규칙을 그대로 받는다.
- 어댑터는 `TimeField.Root`(`hourCycle={24}`, `granularity="minute"`, `shouldForceLeadingZeros`, `validationBehavior="aria"`) > `TimeField.Group` > `TimeField.Input` > `TimeField.Segment`로 쓴다. `TimeField.Group`이 있어야 group 역할과 접근 이름이 붙는다. `minValue`·`maxValue`·`isDisabled`·`isReadOnly`는 넘기지 않는다.
- TimeField 안에서는 `DateFieldSegment`를 쓰지 않는다. 그 부품이 읽는 `DateFieldStateContext`가 TimeField 안에 없어 닫힌 상자의 채움 상태 보고를 덮어쓴다.
- 값은 picker 상태 context에 연결한다. single은 `DatePickerStateContext`의 `timeValue`·`setTimeValue`(null은 어댑터가 거른다), range는 `DateRangePickerStateContext`의 `timeRange`·`setTime("start" | "end", …)`다.

```tsx
// 어댑터 내부(date-field-time.tsx). 화면은 공개 컴포넌트만 import한다.
<TimeField.Root aria-label={`${label} 시각`} value={state.timeValue} onChange={onChange} hourCycle={24} granularity="minute" shouldForceLeadingZeros validationBehavior="aria">
  <TimeField.Group fullWidth className="date-field-box date-field-time__box">
    <TimeField.Input>{(segment) => <TimeField.Segment segment={segment} />}</TimeField.Input>
  </TimeField.Group>
</TimeField.Root>
```

- 닫힌 상태 markup과 props 반영은 `{{PATH:admin-ui:tests.date-picker-value-test}}`의 SSR 렌더로 확인한다. 팝오버는 닫힌 상태에서 렌더되지 않고 `shouldCloseOnSelect`는 DOM 속성이 아니다. 날짜 클릭 후 열림 유지, 시각 반영, 바깥 클릭·Esc 뒤 값, Tab 순서는 화면에서 확인한다.

인라인 `RangeCalendar`, 읽기 전용(`MultiRangeCalendar`):

2026-12-18 admin-ui `sy-main` `8e53ca6`의 `{{PATH:admin-ui:shared.ui.date-picker.multi-range-calendar}}`·`multi-range-calendar.value.ts`·`multi-range-calendar.css`와 같은 설치본의 `range-calendar.js`·`range-calendar.css`(HeroUI), `Calendar.mjs`(react-aria-components), `useCalendarBase`·`useCalendarGrid`·`useCalendarCell`(react-aria), `useRangeCalendarState`(react-stately)를 확인했다. props·색 변수·사용 기준은 컴포넌트 스킬 `component-date-picker`의 `## MultiRangeCalendar`가 정본이다. 칸 누름 무반응, 달 이동·방향키, Tab 정지점은 브라우저에서 확인하지 않았다.

- 팝오버 달력과 같은 구성(`Header`(`NavButton previous`·`Heading`·`NavButton next`) > `Grid` > `GridHeader`(`HeaderCell`) > `GridBody`(`Cell`))을 루트에서 `DateFieldLocale`(ko-KR)로 감싼다. `Cell`에 children을 주지 않는다.
- 표시 전용은 `isReadOnly`로만 만든다. `useRangeCalendarState`의 `selectDate`가 바로 끝나 마우스·드래그·Enter 모두 선택되지 않는다. `useCalendarGrid`가 grid에 `aria-readonly="true"`를 붙이고, `useCalendarCell`이 칸 누름과 범위 안내를 끄며, HeroUI CSS가 `[aria-readonly="true"]` grid의 칸 포인터를 꺼(`pointer-events-none`) hover 표시도 없다. 이전/다음 달 버튼과 방향키 초점 이동은 된다. 읽기 전용 grid도 초점 날짜 칸 하나가 Tab 정지점이다.
- `isDisabled`는 쓰지 않는다. `useCalendarBase`는 `isDisabled`이거나 보이는 범위가 잘못됐을 때 이전/다음 달 버튼을 막는다.
- `value`를 넘기지 않는다. 라이브러리 선택 표시(`data-selected`)는 기간 하나만 보일 수 있고 tone을 줄 수 없다. 여러 기간 표시는 칸 data 속성과 어댑터 CSS 변수가 맡는다. 읽기 전용이라 `data-selected` 칸이 생기지 않으므로 어댑터 CSS에 선택 칸 제외 조건을 두지 않는다.
- `focusedValue`를 controlled로 넘기면 이전/다음 달 버튼·방향키가 `onFocusChange`로 온다. 소비처가 반영하지 않으면 보이는 달이 원래 달로 돌아간다. `focusedValue`는 실재하는 날짜일 때만 `parseDate`로 만든다(아니면 넘기지 않아 라이브러리 기본 오늘).
- 칸(`CalendarCell`)은 `filterDOMProps`로 `data-*`·전역 속성만 DOM에 넘기고 `aria-label`·`aria-describedby`는 버린다. 칸 접근 이름은 `useCalendarCell`이 날짜로 만든다(ko-KR 예: "2026년 11월 3일 화요일"). 기간 이름은 `useCalendarBase`가 받는 루트 `aria-describedby`에 연결한 요약으로 전한다.
- 루트 접근 이름은 `aria-label` 뒤에 react-aria가 보이는 달 이름을 붙인다(예: "행사 운영 기간 달력, 2026년 11월").
- `.range-calendar`는 `w-63 max-w-63`(15.75rem) 고정이다. layer 밖 어댑터 CSS에서 `width: 100%; max-width: none`으로 덮는다(최대 폭은 소비처 배치가 정한다). 칸 버튼은 `aspect-square w-full`이라 넓은 달력에서 칸이 커진다. `aspect-ratio: auto`와 높이(`--multi-range-cell-height`, 기본 2.75rem)로 고정한다.
- 칸 버튼(`.range-calendar__cell-button`)의 포커스 링은 Tailwind ring(box-shadow)이다. 칸 색칠·테두리는 칸(`.range-calendar__cell`)에 두고 칸 버튼에는 box-shadow를 주지 않는다.

```tsx
// 어댑터 내부(multi-range-calendar.tsx). 화면은 공개 컴포넌트만 import한다.
<RangeCalendar className="multi-range-calendar__calendar" aria-label={label} aria-describedby={summary === "" ? undefined : summaryId} focusedValue={focusedValue} onFocusChange={(date) => onFocusDateChange(toDatePickerValue("date", date.toString()))} isReadOnly>
  {/* Header·Grid는 팝오버 달력과 같다 */}
  <RangeCalendar.Cell date={date} className="multi-range-calendar__cell" data-range-tone={marks?.tone} data-range-tone-secondary={marks?.secondaryTone ?? undefined} data-range-start={marks?.isStart || undefined} data-range-end={marks?.isEnd || undefined} />
</RangeCalendar>
```

- SSR(`renderToString`) 확인은 `{{PATH:admin-ui:tests.multi-range-calendar-test}}`다. grid `aria-readonly="true"`, 이전/다음 달 버튼에 `disabled`·`aria-disabled`·`data-disabled`가 없음, 칸 data 속성, 요약 연결을 본다.

### 변경·검증

어댑터에서 의존을 관리하고 기존 호출 계약을 유지한다. 버전 갱신 시 lockfile, export, 스타일 순서, 선택·disabled·pending·모달 닫힘·키보드 접근성을 확인한다. 날짜 어댑터는 `TimeField`·`DatePicker`·`DateRangePicker` export, `UNSTABLE_portalContainer`, `shouldCloseOnSelect`, picker 상태 context 멤버 이름(`timeValue`·`setTimeValue`·`timeRange`·`setTime`·`setTimeRange`)을 다시 확인한다. 인라인 `RangeCalendar`(`MultiRangeCalendar`)는 `isReadOnly` 처리(`selectDate`, grid `aria-readonly`, 칸 `pointer-events-none`), 이전/다음 달 버튼이 막히는 조건, 칸 `filterDOMProps` 범위, `.range-calendar` 고정 폭 class를 다시 확인한다. Select는 `fullWidth` 변형 class, `.select__value` 글자 크기, trigger 여백과 `--trigger-width`를 다시 확인한다(`### Select 내용 폭(fitContent)`). 포맷 후 lint·build를 실행하며 빌드 통과만으로 화면·접근성 검증을 완료 처리하지 않는다.

## user-ui

### 확인 범위

2026-10-23 사용자 프로젝트 `sy-main` `fe49b87`을 확인했다. 선언은 `@heroui/react ^3.2.3`, package-lock.json과 설치본은 `@heroui/react`·`@heroui/styles` 모두 **3.2.3**이다. `{{PATH:user-ui:index-css}}`에서 `@heroui/react/styles`를 import한다. 화면(feature·page·app)은 HeroUI를 직접 import하지 않는다. `{{PATH:common:shared.ui.dir}}`의 어댑터가 HeroUI를 감싼다. 이 문서는 `button`·`icon-button`(`fe49b87`)과 `text-area`(2026-10-27 `5db3f5b`) 어댑터를 확인했다. 2026-11-10 `sy-main` `ce0f151`에서 `drawer`(`1935f32`), `text-input`, `dropdown` 어댑터와 `icon-button`의 입력 매핑을 확인했다(버전 동일). 2026-11-19 `sy-main` `44531e1`에서 EC 어댑터 `accordion`·`quantity-stepper`·`chip-group`(`b52a5bc` 이후 변경 없음)을 확인했다(버전 동일). 2026-11-30 `sy-main` `ab84302`에서 `chip-group`의 휠 변환·스크롤바 변경(`65da877`)을 확인했다(버전 동일). 2026-12-08 `sy-main` `4f123ca`에서 `loading` 어댑터(`Spinner`)와 선택 prop `label`을 확인했다(버전 동일). `44531e1`의 `choice-card-group`은 HeroUI가 아니라 `react-aria-components`(선언 `^1.20.0`, 설치본 1.20.0)의 `RadioGroup`·`Radio`를 직접 감싸므로 이 문서의 계약 대상이 아니다. 그 밖의 어댑터(`date-picker`, `date-range-picker`, `toggle-switch`, `tabs`, `pagination` 등)는 실제 파일을 읽고 판단한다.

### 어댑터 계약

| 어댑터 | 프로젝트 입력 → 라이브러리 연결 |
| --- | --- |
| `button/button.tsx` | `onClick()` → `onPress`; `disabled` → `isDisabled`; `isLoading` → `isPending`; `title` → `aria-label`. `fullWidth` 기본 true |
| Button의 `className` | 공백으로 나눈 토큰 중 처음 일치하는 `primary/secondary/outline/cancel(→secondary)/ghost/danger`로 variant를 고르고 전체 className은 그대로 전달한다. 미일치 기본은 primary. admin-ui와 해석 방식이 다르다(`button.test.tsx`) |
| `icon-button/icon-button.tsx` | `isIconOnly`; 접근 가능한 이름은 `aria-label`, 없으면 `title`. `onClick()` → `onPress`; `disabled` → `isDisabled`. `isLoading`·pending prop은 없으므로 진행 중에는 `disabled`만 쓴다. 토큰 `primary/primary-light(→secondary)/secondary/ghost/danger`, 미일치 기본은 secondary |
| `text-area/text-area.tsx` | `className="text-area-component"`를 붙이고 나머지 props(`color` 제외)를 HeroUI `TextArea`에 그대로 넘긴다. `forwardRef`로 `HTMLTextAreaElement`를 노출한다. 아래 `### TextArea` 참조 |
| `text-input/text-input.tsx` | HeroUI `InputGroup`. `size`·`color`·`prefix`를 뺀 input props를 `InputGroup.Input`에 spread한다. `enableClear`(기본 true), `enableShow`(기본 false), `error` → wrapper `data-invalid`. `aria-invalid`는 붙이지 않는다. 아래 `### TextInput` 참조 |
| `dropdown/dropdown.tsx` | `index` → `Select.selectedKey`(음수는 `null`); `onSelect(type, index)`에서 null 또는 같은 인덱스 재선택은 -1; `disabled` → `isDisabled`; `isLoading`이면 항목을 비우고 로딩 문구를 표시하며 wrapper에 `aria-busy`; 빈 목록은 `allowsEmptyCollection`과 `emptyLabel`(기본 "선택 가능한 항목이 없습니다.", admin-ui의 "빈 items는 disabled"와 다르다); `DropdownItem.disabled` → `ListBox.Item isDisabled`와 `.dropdown-item--disabled`; `aria-label`은 `label ?? placeholder ?? "선택"` |
| `drawer/drawer.tsx` | `open` → `Drawer.Backdrop.isOpen`; `onOpenChange(false)` → `close()`; `title` → `Drawer.Heading`(dialog 접근 이름); `children` → `Drawer.Body`. 배치는 `right` 고정이고 `Drawer.Root`는 없다. 아래 `### Drawer` 참조 |
| `accordion/accordion.tsx` | `items`(`{ id, title, content }`) → `Accordion.Item id`·`Trigger`·`Body`; `allowsMultipleExpanded`(기본 false) 그대로 전달; `variant`(`divided`/`card`, 기본 divided) → 루트 class `shared-accordion--<variant>`, `card`면 `hideSeparator`; `marker?` → 제목 앞 `aria-hidden` 표식. 비제어형. 아래 `### Accordion` 참조 |
| `quantity-stepper/quantity-stepper.tsx` | HeroUI `NumberField`. `value`·`label`(→ `aria-label`)·`onChange` 필수; `min`(기본 1) → `minValue`; `max?` → `maxValue`(없으면 상한 없음); `disabled` → `isDisabled`; `formatOptions={{ maximumFractionDigits: 0 }}`. 유한한 숫자만 `onChange`로 전달. 아래 `### QuantityStepper` 참조 |
| `chip-group/chip-group.tsx` | HeroUI `TagGroup`·`Tag`, `selectionMode="single"`·`disallowEmptySelection`. `value`(`TValue \| null`) → `selectedKeys`; `onChange(value)`는 현재 값과 다른 항목을 골랐을 때만; `disabled` → 모든 항목 `disabledKeys`; `layout`(`scroll`/`wrap`, 기본 scroll) → class. 아래 `### ChipGroup` 참조 |
| `loading/loading.tsx` | `Spinner size="lg" color="accent"`를 `.loading-component`(absolute 전체 채움·가운데·`pointer-events: none`, z-index 900)로 감싼다. `label?`이 비어 있지 않으면 루트에 `loading-component--labeled`, `Spinner`에 `aria-hidden="true"`, 아래 `<p class="loading-component__label" role="status">`. 없으면 이전과 같은 DOM. admin-ui의 `isOverlay` 계약과 다르다. 아래 `### Spinner(Loading)` 참조 |

```tsx
import Button from "~/shared/ui/button/button";

<Button className="outline ec-order-card__detail" fullWidth={false} onClick={onOpen}>상세보기</Button>
```

### 생성 클래스와 크기 덮어쓰기

- HeroUI `Button`이 만드는 클래스는 `button`, `button--<size>`, `button--<variant>`, `button--icon-only` 등이다. 설치본에 `heroui-button` 클래스는 없으므로 `.heroui-button` 선택자는 어떤 요소에도 적용되지 않는다.
- 기본 크기는 `.button`의 `h-10 md:h-9`, `.button--icon-only`의 `w-10 p-0 md:w-9`로 768px 미만 40px, 이상 36px이다.
- 버튼 안 svg는 `.button svg`의 `size-5 sm:size-4`로 640px 미만 20px, 이상 16px이다. CSS가 SVG `width`·`height` 속성보다 우선하므로 lucide `size` prop만 바꾸면 표시 크기가 바뀌지 않는다. 크기를 바꾸려면 화면 CSS에서 `.<scope> .button svg`를 지정하고 `size` prop도 같은 값으로 맞춘다.
- HeroUI 스타일은 `@layer components` 안에 있어 layer 없이 import되는 화면 CSS가 specificity와 관계없이 우선한다.
- 덮어쓰기는 `{{PATH:user-ui:shared.ui.search-state-bar.searchStateBar-css}}`처럼 화면 범위 클래스 아래의 `.button`을 대상으로 한다.

### TextArea

- HeroUI `TextArea`(3.2.3, `dist/components/textarea/textarea.js`)는 react-aria-components `TextArea`를 감싼 스타일 래퍼다. 받은 props를 `<textarea>`에 그대로 펼치고 `className`도 textarea 자신에 붙는다. 래퍼 요소가 없으므로 `.<scope> .text-area-component textarea` 같은 자손 선택자는 어떤 요소에도 맞지 않는다. `.<scope> .text-area-component`로 직접 선택한다.
- `maxLength`, `aria-invalid`, `aria-describedby`, `aria-required`는 DOM에 그대로 붙는다. react-aria는 `aria-invalid`가 참이고 `"false"`가 아니면 `data-invalid="true"`를 더한다(`react-aria-components/dist/private/TextArea.mjs`).
- 글자 수·설명·오류 slot은 없다. 라벨·필수 표시·오류 문단·글자 수는 `{{PATH:user-ui:shared.ui.field-group.field-group}}`(`FieldGroup`)를 쓴다. 오류 문단 id는 `${htmlFor}-error`, 글자 수 id는 `counter.id`다. 입력의 `aria-describedby`는 호출처가 오류 id, 글자 수 id 순으로 붙인다. `2350854`부터 FieldGroup에 `hint`(라벨 오른쪽, id `${htmlFor}-hint`)와 `description`(입력 바로 아래, id `${htmlFor}-description`)도 있으며, 두 id의 `aria-describedby` 연결도 호출처가 한다.
- HeroUI의 `.textarea[data-invalid=true]`(`status-invalid-field`) 규칙은 `@layer components` 안에 있다. layer 밖의 `{{PATH:common:shared.ui.text-area.text-area-css}}` 1행 `border` 단축 속성이 이를 덮으므로 HeroUI 기본 invalid 테두리는 보이지 않는다.
- 공용 `text-area.css`에는 invalid 테두리가 없다. `5db3f5b` 기준 invalid 테두리는 신고 팝업 범위의 `{{PATH:user-ui:features.citizen-participation.ui.report.citizen-report-css}}`(`.cp-field--report .text-area-component[aria-invalid="true"]`)에만 있었다. `ce0f151` 기준으로 해커톤 범위의 `{{PATH:user-ui:features.hackathon.ui.hackathon-css}}`(`.hk-screen .text-area-component[aria-invalid="true"]`, 같은 파일 `:474`는 readonly 바탕)도 있다. 다른 화면에 필요하면 화면 범위 CSS에 둔다. 공용 `text-area.css`에 두면 모든 사용처가 바뀐다.
- 포커스 시 `text-area.css`가 `min-height: 8.5rem`과 `box-shadow`를 준다. 화면 범위 invalid 규칙(클래스 3개)은 `:focus`보다 명시도가 높아 포커스 중에도 유지된다.

```tsx
import FieldGroup from "~/shared/ui/field-group/field-group";
import TextArea from "~/shared/ui/text-area/text-area";

<FieldGroup label="상세 사유" htmlFor="report-detail" required {...(error === null ? {} : { error })} counter={{ id: "report-detail-count", current: value.length, max: 500 }}>
  <TextArea
    id="report-detail"
    value={value}
    maxLength={500}
    aria-invalid={error !== null}
    aria-required
    aria-describedby={error === null ? "report-detail-count" : "report-detail-error report-detail-count"}
    onChange={(event) => onChange(event.target.value)}
  />
</FieldGroup>
```

- `tsconfig.app.json`이 `exactOptionalPropertyTypes: true`라 선택 prop은 값이 있을 때만 spread로 넘긴다.
- 폼 제출이 없는 화면에서 네이티브 `required`는 브라우저 검증 문구만 만들므로 쓰지 않고 `aria-required`로 알린다.
- props 전달·`aria-*`·글자 수 텍스트는 `{{PATH:user-ui:shared.ui.field-group.field-group-test}}`, `{{PATH:user-ui:pages.citizen-participation.ui.CitizenCommentRoutes-test}}`처럼 jsdom으로 확인한다. 테두리 색과 layer 우선순위는 jsdom이 계산하지 않으므로 화면에서 확인한다.

### TextInput

2026-11-10 `sy-main` `ce0f151`의 `{{PATH:common:shared.ui.text-input.text-input}}`(마지막 변경 `f6273c4`)와 설치본 `@heroui/styles` 3.2.3 `input-group.css`를 확인했다. 사용처는 15개 파일이다.

- 공개 import는 `~/shared/ui/text-input/text-input`(default)이다. HeroUI `InputGroup`을 감싸고 지우기·보기 아이콘은 자체 SVG 세트를 쓴다.
- `InputGroup.Input`의 props에서 `size`·`color`·`prefix`를 뺀 나머지는 모두 input에 spread된다. `type`은 spread보다 앞에서 정해지므로 직접 넘기면 `enableShow` 토글보다 우선한다. `enableShow`와 `type`을 함께 넘기지 않는다.
- `enableClear`(기본 true): `value`가 truthy이고 `disabled`·`readOnly`가 아닐 때 "입력 지우기" 버튼을 보이고 `onClear()`를 부른다. 값을 비우는 일은 소비처가 한다.
- `enableShow`(기본 false): "비밀번호 보기/숨기기" 토글을 보인다. 표시 상태는 어댑터 내부에 있다.
- `error`는 wrapper `data-invalid`만 붙인다. 설치본 `.input-group[data-invalid="true"]`가 invalid 테두리를 준다. `aria-invalid`와 오류 문단의 `aria-describedby`는 소비처가 직접 넘긴다(`{{PATH:user-ui:features.auth.ui.SignUpPage}}`). `exactOptionalPropertyTypes` 때문에 `aria-describedby`는 조건부 spread로 넘긴다.
- `disabled`는 `InputGroup.isDisabled`와 input 양쪽에 반영된다. `startContent`는 `InputGroup.Prefix`, `endContent`는 `InputGroup.Suffix.text-input-end`로 들어간다. forwardRef는 없다.
- `text-input.css`는 안쪽 input(`[data-slot="input-group-input"]`)의 포커스 outline을 끄고 suffix 간격과 버튼 모양만 정한다. 테두리·focus·invalid 표시는 HeroUI `.input-group`이 맡는다. 버전을 올릴 때는 slot 이름을 다시 확인한다.

```tsx
import TextInput from "~/shared/ui/text-input/text-input";

<TextInput
  id="signup-id"
  value={loginId}
  error={loginIdError !== undefined}
  aria-invalid={loginIdError !== undefined}
  {...(loginIdError === undefined ? {} : { "aria-describedby": LOGIN_ID_ERROR_ID })}
  onChange={(event) => onLoginIdChange(event.target.value)}
  onClear={() => onLoginIdChange("")}
/>
```

### Drawer

2026-11-10 `sy-main` `ce0f151`(어댑터 commit `1935f32`)의 `{{PATH:user-ui:shared.ui.drawer.drawer}}`·`{{PATH:user-ui:shared.ui.drawer.drawer-css}}`·`{{PATH:user-ui:shared.ui.drawer.drawer-test}}`, 소비처 `{{PATH:user-ui:app.layout.AppMenuDrawer}}`·`{{PATH:user-ui:app.layout.UserAppShellView}}`, 설치본 `@heroui/react` 3.2.3 `dist/components/drawer/drawer.js`·`close-button/close-button.js`를 확인했다. 소비처는 공통 셸의 전체 메뉴 1곳이다.

- 공개 import는 `~/shared/ui/drawer/drawer`(default, `index.ts` 없음)다. props는 모두 필수다: `open: boolean`, `close: () => void`, `title: string`, `children: ReactNode`. 배치·크기·variant·className 옵션은 없다.
- 제어형이다. 열림 상태는 소비처가 가진다. ESC·배경 클릭·닫기 버튼은 `onOpenChange(false)` → `close()`로 이어지고 소비처가 `open`을 false로 바꾼다. 내용 안에서 닫을 때는 같은 `close`를 부른다(`AppMenuDrawer`의 `NavLink onClick={close}`).
- 구조: `Drawer.Backdrop`(`isOpen`, `onOpenChange`) > `Drawer.Content placement="right"`(설치본 기본은 `bottom`) > `Drawer.Dialog` > `CloseTrigger aria-label="닫기"`, `Header` > `Heading`(`title`), `Body`(`children`). 범위 클래스는 `drawer-component`, `drawer-component__{content,dialog,close,header,heading,body}`이며 소비처가 직접 쓰지 않는다.
- `Drawer.Root`·`Trigger`·`Handle`·`Footer`는 쓰지 않는다. 트리거가 상단 바 안에 있어도 되도록 Backdrop에 열림 상태를 준다. 이 구성에서는 트리거 버튼에 `aria-expanded`·`aria-haspopup`이 자동으로 붙지 않는다.
- 접근성: dialog 이름은 `title` heading이 준다. 소비처 내부 제목은 `h3`부터 쓴다. `CloseTrigger`는 기본 `aria-label="Close"` 뒤에 나머지 props를 펼치므로 어댑터의 "닫기"가 이긴다.
- `drawer.css`는 layer 밖에 두어 HeroUI `@layer components`를 덮는다. backdrop `z-index: var(--z-popup-component)`, content `max-width: var(--app-mobile-max)`·가운데 정렬·`overflow: hidden`, dialog `width: min(320px, 85%)`, 닫기 버튼 44px이다. 뷰포트 너비 미디어 쿼리는 없다. 어댑터 CSS를 `@layer` 안으로 옮기면 이 값을 다시 검토한다.
- `drawer.test.tsx`(jsdom)는 닫힘이면 dialog 없음, `aria-labelledby` 제목과 children, 닫기 버튼으로 close 1회, ESC로 close 1회를 확인한다. 셸 오른쪽 정렬, 배경 클릭 닫힘, 포커스 복귀, z-index는 화면에서 확인한다.

### Accordion

2026-11-19 `sy-main` `44531e1`의 `{{PATH:user-ui:shared.ui.accordion.accordion}}`·`{{PATH:user-ui:shared.ui.accordion.accordion-css}}`(`b52a5bc`)와 설치본 `@heroui/react` 3.2.3 `dist/components/accordion/accordion.js`, `@heroui/styles` 3.2.3 `accordion.css`를 확인했다. 사용처는 `{{PATH:user-ui:features.ec.ui.product.EcProductDetailPage}}`(상품 안내, `allowsMultipleExpanded`)와 `{{PATH:user-ui:features.ec.ui.support.EcSupportPage}}`(FAQ, `marker="Q."`)다.

- 공개 import는 `~/shared/ui/accordion/accordion`(default, type `AccordionItem`)이다. 비제어형이며 처음에는 모두 접혀 있다. `expandedKeys`·`defaultExpandedKeys`·`onExpandedChange`·항목 disabled 옵션은 없다.
- `title`·`content`는 `ReactNode`, `id`는 항목 key다. 펼침 버튼의 `aria-expanded`와 키보드 동작은 HeroUI `Accordion`(react-aria-components `DisclosureGroup`·`Disclosure`)이 맡는다.
- `Accordion.Heading`에 `level`을 넘기지 않아 react-aria-components `Heading` 기본값인 `h3`로 렌더된다. 어댑터에 heading 레벨 옵션은 없다.
- `Accordion.Indicator`에 요소 children(lucide `ChevronDown`)을 주면 HeroUI가 그 요소를 clone해 `accordion__indicator`·`shared-accordion__indicator` class와 `data-expanded`를 붙인다. 래퍼가 없으므로 회전(`[data-expanded="true"]`의 `-rotate-180`)과 HeroUI `size-4`가 svg 자신에 적용된다. CSS가 SVG 속성보다 우선하므로 lucide `size={20}`만으로는 표시 크기가 바뀌지 않는다(화면 확인 안 함).
- `Accordion.Body`의 `className`은 안쪽 `div.accordion__body-inner`에 붙고 바깥 `div.accordion__body`에는 붙지 않는다. HeroUI `body-inner`의 `px-4 pb-4 text-muted`는 `.shared-accordion .shared-accordion__body`(padding `0 4px 16px`, `--text`, `white-space: pre-line`)가 덮는다. `content` 문자열의 줄바꿈은 그대로 보인다.
- `accordion.css`는 layer 밖에서 HeroUI 기본값을 덮는다. trigger는 최소 높이 52px·15px/600, `[data-focus-visible]` outline `--focus`다. `card`는 항목마다 테두리·12px 모서리·간격 8px을 준다. `divided`의 구분선은 HeroUI `.accordion__item::after`(마지막 항목 제외)를 그대로 쓴다.
- HeroUI `.accordion__panel`의 height·opacity 전환(200ms, `motion-reduce` 시 없음)은 어댑터 CSS가 덮지 않는다. user-ui `DESIGN.md`의 레이아웃 속성 애니메이션 금지와의 관계는 결정되지 않았다.

### QuantityStepper

2026-11-19 `sy-main` `44531e1`의 `{{PATH:user-ui:shared.ui.quantity-stepper.quantity-stepper}}`·`{{PATH:user-ui:shared.ui.quantity-stepper.quantity-stepper-css}}`(`b52a5bc`), 설치본 `@heroui/react` 3.2.3 `dist/components/number-field/number-field.js`, `react-stately` 3.49.0 `useNumberFieldState`, `react-aria` `useNumberField`를 확인했다. 사용처는 `{{PATH:user-ui:features.ec.ui.product.EcProductDetailPage}}`(구매 수량, `disabled={!canPurchase}`)와 `{{PATH:user-ui:features.ec.ui.cart.EcCartPage}}`(항목 수량, disabled 없음)다. 둘 다 `maxQuantity`가 null이 아닐 때만 `max`를 spread한다.

- 공개 import는 `~/shared/ui/quantity-stepper/quantity-stepper`(default)다. 제어형이며 수량은 소비처가 가진다.
- `onChange`는 `Number.isFinite`인 값만 부른다. 입력을 비우고 커밋하면 NumberField가 NaN을 보내지만 어댑터가 무시하고, controlled 값이 그대로라 입력은 이전 값으로 돌아간다. 직접 입력한 값은 커밋 때 `minValue`·`maxValue`와 step 1로 맞춘 뒤 전달된다.
- `−`/`+` 버튼의 `aria-label`은 어댑터의 "수량 줄이기"/"수량 늘리기"이며 react-aria 기본(`Decrease/Increase <label>`)을 대신한다. 상품 이름은 입력의 `aria-label`(`label`)에만 있다.
- react-aria가 두 버튼을 `excludeFromTabOrder`로 탭 순서에서 뺀다. 키보드 사용자는 입력에서 ↑/↓로 바꾼다. 최솟값·최댓값에서는 해당 버튼이 disabled(`data-disabled`)가 된다.
- 버튼 children으로 lucide 요소를 주면 HeroUI 기본 아이콘(`IconMinus`/`IconPlus`) 대신 그 요소를 그린다.
- `quantity-stepper.css`(layer 밖): group `inline-grid` `40px 44px 40px`·높이 40px·둥근 테두리, 버튼 40px, `[data-disabled]`는 `--border` 색, 입력은 15px/700 가운데 정렬 `tabular-nums`다. 크기·폭 옵션은 없다.

### ChipGroup

2026-11-19 `sy-main` `44531e1`의 `{{PATH:user-ui:shared.ui.chip-group.chip-group}}`·`{{PATH:user-ui:shared.ui.chip-group.chip-group-css}}`(`b52a5bc`), 설치본 `@heroui/react` 3.2.3 `dist/components/tag-group/tag-group.js`·`tag/tag.js`, `react-aria` `useTagGroup`을 확인했다. 2026-11-30 `sy-main` `ab84302`에서 휠 변환·스크롤바 변경(`65da877`)을 다시 확인했으며 공개 props는 그대로다. 휠·스크롤바·테스트의 상세 계약은 user-ui의 컴포넌트 참고 문서 `component-chip-group`에 있다(admin-ui에는 없다). 사용처는 `{{PATH:user-ui:features.ec.ui.market.EcMarketPage}}`(상품 카테고리, `scroll`)와 `{{PATH:user-ui:features.ec.ui.support.EcInquiryWritePage}}`(문의 유형, `wrap`, `disabled={isSubmitting}`)다.

- 공개 import는 `~/shared/ui/chip-group/chip-group`(default, type `ChipItem`)이다. `TValue extends string` 제네릭이고 제어형이다.
- 단일 선택만 지원한다. `disallowEmptySelection`이라 선택된 칩을 다시 눌러도 해제되지 않는다. "전체" 같은 해제 항목이 필요하면 items의 값으로 둔다.
- `disabled`는 모든 항목을 `disabledKeys`로 넘겨 구현한다. 항목별 disabled 옵션은 없다.
- 선택된 칩 앞에 lucide `Check`(14px, `aria-hidden`)를 그린다. children이 아이콘과 문자열이라 `textValue={item.label}`을 명시한다.
- react-aria `useTagGroup`은 항목이 있으면 `role="grid"`(없으면 `group`)를 쓴다. 라디오 의미의 카드형 단일 선택은 `choice-card-group`(react-aria-components `RadioGroup`)을 쓴다.
- 오류 표시 옵션(`error`, `aria-describedby`)은 없다. `EcInquiryWritePage`는 칩 묶음 아래에 `role="alert"` 문단을 따로 둔다.
- `chip-group.css`(layer 밖): `scroll`은 한 줄 `overflow-x: auto`이고 스크롤바는 터치·비마우스 환경에서 숨기고 마우스 환경(`(hover: hover) and (pointer: fine)`)에서 6px(Firefox는 `thin`)로 보인다. `wrap`은 줄바꿈이다. 칩은 최소 높이 40px·둥근 테두리, `[data-selected]`는 `--accent` 배경·흰 글자, `[data-disabled]`는 opacity 0.45, `[data-focus-visible]`는 outline이다. HeroUI `size`·`variant`를 넘기지 않아 기본 `tag--md`·`tag--default` class 위를 덮는다.
- `scroll` 배치는 목록이 넘칠 때 `TagGroup.List`의 `ref`에 등록한 네이티브 `wheel` 리스너(`passive: false`)로 세로 휠을 가로 스크롤로 바꾼다. `ctrl`·`shift`·가로 우세 입력과 스크롤 끝은 브라우저 기본 동작에 맡긴다.

### Spinner(Loading)

2026-12-08 `sy-main` `4f123ca`의 `{{PATH:common:shared.ui.loading.loading}}`·`{{PATH:common:shared.ui.loading.loading-css}}`, 설치본 `@heroui/react` 3.2.3 `dist/components/spinner/spinner.js`, `@heroui/styles` 3.2.3 `dist/components/spinner.css`를 확인했다. 공용 계약·사용 예시·테스트는 user-ui의 컴포넌트 참고 문서 `component-loading`에 있다(admin-ui의 같은 이름 문서는 `isOverlay` 계약이다).

- 공개 import는 `~/shared/ui/loading`(default)이다. index가 `loading.css`·`loading.custom.css`를 import하므로 `~/shared/ui/loading/loading` 직접 import는 CSS를 받지 않는다.
- `Spinner` 루트는 `<span role="status" aria-label="Loading" data-slot="spinner">`이고 안의 svg는 `aria-hidden`이다. 나머지 props를 기본값 뒤에 펼치므로 `aria-hidden`·`aria-label`을 덮을 수 있다. 어댑터는 `label`이 있을 때만 `aria-hidden="true"`를 넘겨 문구 요소가 status를 맡게 한다.
- 스타일: `.spinner`는 `inline-flex size-6 animate-spin-fast motion-reduce:animate-none`(모션 감소 시 회전 정지), `.spinner--lg`는 `size-8`(32px)이다. 색 변형은 `accent`(`color: var(--accent)`)·`current`(`inherit`)·`danger`·`success`·`warning`이다. 어댑터는 `accent`로 고정하므로 색은 사용하는 쪽 범위의 `--accent` 재정의로 바꾼다(`.ec-app`, 회의 입장 오버레이 `.meeting-room__entering-overlay`의 `--accent: var(--text-on-dark)`).
- 회전 애니메이션은 spinner span에 걸린다. 공용 `Popup`의 닫힘 처리(`completeAfterAnimation`)는 dialog 요소 자신의 `getAnimations()`만 보므로 안의 스피너가 닫힘을 늦추지 않는다.

### 적용되지 않는 선택자

`ce0f151` 기준 `.heroui-button`을 대상으로 한 다음 규칙은 적용되지 않는다. 정리는 별도 작업이며 정리 후 이 목록을 갱신한다. `screen.css`의 앱바 규칙은 `7c22acb`에서 `.cp-app-bar .button`으로 고쳐져 목록에서 뺐다.

- `{{PATH:user-ui:features.ec.ui.cart.ec-cart-css}}`
- `{{PATH:user-ui:features.ec.ui.checkout.ec-checkout-css}}`
- `{{PATH:user-ui:shared.ui.screen.screen-css}}`
- `{{PATH:user-ui:shared.ui.load-error.load-error-css}}`
- `{{PATH:user-ui:features.citizen-participation.ui.parts.citizen-parts-css}}`, `:269`
- `{{PATH:user-ui:features.citizen-participation.ui.main.citizen-main-css}}`
- `{{PATH:user-ui:features.meeting-reservation.ui.layout.meeting-reservation-css}}`

`ce0f151` 기준 TextArea 안의 `textarea`를 대상으로 한 다음 규칙은 적용되지 않는다(위 `### TextArea` 참조). 정리는 별도 작업이다.

- `{{PATH:user-ui:features.citizen-participation.ui.parts.citizen-form-css}}`, `:4`, `:7`, `:10`, `:13`, `:16`(`.cp-field--title`·`--background`·`--detail`·`--effect`·`--reference`·`--report` `.text-area-component textarea`)
- `{{PATH:user-ui:features.meeting-reservation.ui.parts.meeting-reservation-parts-css}}`(`.vo-field--agenda .text-area-component textarea`)

### 변경·검증

버전 갱신 시 생성 클래스 이름, 크기 utility, layer 순서와 disabled·pending·접근 가능한 이름을 확인한다. 크기 덮어쓰기는 640px·768px 경계 양쪽 화면에서 확인하며 빌드 통과만으로 화면 검증을 완료 처리하지 않는다. Drawer는 ESC·배경 클릭·닫기 버튼 닫힘, 포커스 복귀, z-index와 셸 정렬을 함께 확인한다. TextInput은 `InputGroup` slot 이름과 `data-invalid` 표시를 확인한다. Accordion·QuantityStepper에는 전용 jsdom 테스트가 없다(`44531e1`, `ab84302`에서도 같다). ChipGroup의 휠 변환·같은 값 재선택 무시는 `chip-group.test.tsx`(`ab84302`)가 검사한다. Spinner(Loading)는 `loading.test.tsx`(`4f123ca`)가 label 없음·공백·있음의 DOM·`role`·`aria-hidden`을 검사하고, `.loading-component`를 찾는 기존 화면 테스트(해커톤 6곳, ACP 2곳, `MeetingEntryRoute.test.tsx`, `e25d6b1`의 `address-search-popup.test.tsx`)가 label 없는 DOM을 확인한다. 버전 갱신 때 `Spinner`의 `role`·`aria-label` 기본값, props 펼침 순서, `motion-reduce` 처리, 색 변형 이름을 확인한다. NaN 무시, 같은 값 재선택 무시, 펼침 계약을 바꿀 때는 테스트를 먼저 더한다. 펼침 전환, indicator 크기, 칩 가로 스크롤, 수량 버튼 disabled 표시는 화면에서 확인한다.
