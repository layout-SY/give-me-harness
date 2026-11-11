---
name: reference-ui-library-heroui
description: admin-ui·user-ui의 HeroUI v3 기반 shared/ui 어댑터를 재사용하거나 수정할 때 확인할 프로젝트별 버전·스타일·입출력 계약.
---

# HeroUI

이 문서의 구현 근거는 프로젝트별 절에 한정한다. 한 프로젝트의 어댑터 계약을 다른 프로젝트에 적용하지 않는다.

## admin-ui

### 목적과 확인 범위

버튼·선택·모달 등 기본 UI를 기존 디자인·입출력 계약으로 제공한다. 2026-11-10 관리자 프로젝트 `sy-main` `c30f265`의 선언은 `@heroui/react ^3.2.3`, package-lock.json과 설치본은 `@heroui/react`·`@heroui/styles` 모두 **3.2.4**다. 사용자 프로젝트 또는 다른 major 버전에 그대로 적용하지 않는다.

기존 `src/shared/ui` 어댑터를 사용한다. `src/app/styles/heroui.css`에서 `tailwindcss`와 `@heroui/react/styles`를 import한다. 확인한 프로젝트 구성은 HeroUI Provider를 추가하지 않는다. 다른 버전의 초기화 코드를 혼합하지 않는다.

### 어댑터 계약

| 어댑터 | 프로젝트 입력 → 라이브러리 연결 |
| --- | --- |
| `button/button.tsx` | `onClick()` → `onPress`; `disabled` → `isDisabled`; `isLoading` → `isPending` |
| Button의 `className` | 전체 문자열이 `primary/secondary/outline/cancel/ghost/danger` 중 하나일 때 variant 매핑. 여러 클래스를 토큰별로 해석하지 않는다. 미일치 기본은 primary |
| Button의 `fullWidth` | 기본 true. 인라인 버튼에는 false 명시 |
| `dropdown/dropdown.tsx` | `index` → `Select.selectedKey`; `onSelect(type, index)`에 인덱스 전달. null 또는 같은 인덱스 재선택은 -1. 빈 items는 disabled |
| `modal/modal.tsx` | `open` → `Modal.Root.isOpen`; `onOpenChange(false)` → `close()` |
| `category/category-badge.tsx` | `category`(대문자로 정규화해 `title`·`data-category`), `color?`(`purple/gray/green/blue` → Chip `accent/default/success/accent`), `label?`, `imageUrl?`. 빈 `category`는 `null`. 아래 `### Chip` 참조 |
| `status/status-badge.tsx` | `status?`, `label`, `variant?`(`default/compact` → Chip `size` `md/sm`), `color?`. `status`가 없으면 Chip 없이 `-`를 표시. `status-badge.css`가 Chip 배경·여백·모서리를 덮어 점+텍스트로 그리고 점은 `data-color`가 있을 때만 그린다. 그래서 두 variant의 모양은 같다 |
| `text-input/text-input.tsx` | `InputGroup` + `InputGroup.Input`. `disabled` → `isDisabled`; `error` → wrapper `data-invalid`(시각 상태만); `enableClear`(기본 true)·`enableShow`(기본 false)·`unit`·`action`은 Suffix. 아래 `### TextInput과 스크롤 영역 잘림` 참조 |

페이지·기능은 라이브러리를 직접 import하지 않고 공용 어댑터를 사용한다. EC의 key 기반 계약은 `widgets/ec/ui/ec-select.tsx`가 index 기반 Dropdown을 감싼다. API key·DTO를 라이브러리 선택 상태로 직접 노출하지 않는다.

```tsx
import Button from "~/shared/ui/button/button";

<Button className="primary" fullWidth={false} onClick={onSubmit}>저장</Button>
```

모달 내용의 제목·접근성 이름, 선택 입력의 `ariaLabel`·label은 소비처에서 확인한다. 모달 닫힘은 위 callback에 연결되며 버전 변경 시 ESC·백드롭 동작도 검증한다. Pagination·DateRangePicker 등 표에 없는 어댑터는 실제 파일을 읽고 판단한다. Table·KpiCard·FilterTabs·Dialog(`useDialog`)는 이 문서만으로 HeroUI 컴포넌트라고 판단하지 않는다.

### Chip

2026-10-27 `feature/ec-admin-ui` `d101e48`의 `CategoryBadge`·`StatusBadge`와 설치본 3.2.4를 확인했다. 이 commit은 2026-10-29 `3b6744b`로 `sy-main`에 병합됐고, 두 어댑터 파일은 2026-11-10 `sy-main` `c30f265`과 같다. 알약 안 왼쪽에 원형 이미지를 넣는 사용법이 이 절의 대상이다.

- HeroUI `Chip`(`dist/components/chip/chip.js`)은 `children`이 문자열·숫자일 때만 `ChipLabel`(`span[data-slot="chip-label"]`, `.chip__label`)로 감싼다. fragment·요소·배열은 그대로 렌더한다. `Chip`은 `Chip.Root`·`Chip.Label`을 가진 compound다.
- 문자열 라벨은 그대로 넘긴다. `Chip.Label`로 다시 감싸면 `.chip__label`이 이중으로 생긴다.
- 이미지와 라벨을 함께 넣을 때는 자동 감싸기가 없다. `<img>`를 Chip의 직계 자식으로 두고 라벨만 `<Chip.Label>`로 감싼다. 이미지는 `.chip`의 flex 정렬과 gap을 그대로 받는다.
- 이미지는 옆 라벨과 같은 정보이므로 장식 이미지(`alt=""`)로 두고 `loading="lazy"`를 준다. 의미는 텍스트 라벨이 전달한다.
- `.chip`·`.chip__label`과 수정자는 `layer(components)` 안에 있다. layer 밖의 어댑터 CSS가 명시도와 관계없이 우선하므로 `.category-badge--with-image .chip__label { padding-left: 0 }`, `.status-badge .chip__label { padding-inline: 0 }`이 HeroUI 기본 여백을 덮는다. 어댑터 CSS를 `@layer` 안으로 옮기거나 HeroUI 스타일 import 방식을 바꾸면 이 우선순위가 바뀌므로 알약 여백과 색을 다시 확인한다.
- `Chip`은 `shared/ui` 어댑터(`category-badge`, `status-badge`, `author/author-badge`) 안에서만 import한다. 기능·페이지는 어댑터를 쓰고 `Chip`·`.chip*` class를 직접 쓰지 않는다. 색·라벨·이미지 URL은 호출부가 정해 넘기며 어댑터는 API·상태를 모른다.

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

2026-11-10 `sy-main` `c30f265`의 `src/shared/ui/text-input/text-input.tsx`·`text-input.css`, `src/shared/assets/css/_cp-admin.css`(`13283d5`)와 `@heroui/styles` 3.2.4 설치본을 확인했다.

- props는 `InputHTMLAttributes<HTMLInputElement>`에서 `size`·`color`를 뺀 것과 `enableClear?`·`enableShow?`·`error?`·`onClear?`·`action?`·`unit?`이다. 나머지 props는 `InputGroup.Input`에 펼친다. `type`은 spread보다 앞에서 정해지므로 호출부가 넘긴 값이 우선한다.
- Suffix 순서는 clear → show → unit → action이고 하나도 없으면 렌더하지 않는다. clear·show 버튼은 `tabIndex={-1}`이며, clear는 `value`가 있고 disabled·readOnly가 아닐 때만 보인다. 값 비우기는 `onClear`에서 호출부가 한다. `unit`을 주면 wrapper에 `data-unit`이 붙는다.
- `error`는 시각 상태만 바꾼다. `aria-invalid`·`aria-describedby`·label 연결은 호출부가 `<input>`에 넘긴다.
- 테두리·radius·hover·focus는 HeroUI `.input-group`이 그린다. 기본 테마는 `--field-border-width: 0px`·`--field-border: transparent`이고 경계는 `--field-shadow`로 표현한다. field 토큰을 바꾸면 TextInput·Select 등 모든 입력이 바뀐다.
- 상자 밖으로 그려지는 표시는 InputGroup 포커스 ring, invalid outline, Select 트리거·Button 키보드 포커스 ring + offset이다(합쳐서 최대 약 4px). ring·outline은 레이아웃 크기에 들어가지 않아 `overflow`가 `visible`이 아닌 조상의 경계에 붙으면 잘린다. `overflow-y: auto`만 줘도 `overflow-x`가 `auto`로 계산된다.
- 보정은 입력 어댑터나 토큰이 아니라 스크롤 영역에서 한다. 공용 팝업 본문은 `.cp-popup__body { margin: -0.25rem; padding: 0.25rem; overflow-y: auto; }`로 4px 안쪽 여백과 같은 크기의 음수 바깥 여백을 준다. 바깥 여백이 없는 스크롤 영역에 같은 방식을 쓰면 늘어난 4px가 부모 밖으로 나간다.
- 링 잘림은 빌드나 정적 검사로 확인되지 않는다. 화면에서 마지막·좌우 끝 입력에 포커스하고 Tab으로 Select·Button 포커스를 확인한다.

### 변경·검증

어댑터에서 의존을 관리하고 기존 호출 계약을 유지한다. 버전 갱신 시 lockfile, export, 스타일 순서, 선택·disabled·pending·모달 닫힘·키보드 접근성을 확인한다. 포맷 후 lint·build를 실행하며 빌드 통과만으로 화면·접근성 검증을 완료 처리하지 않는다.

## user-ui

### 확인 범위

2026-10-23 사용자 프로젝트 `sy-main` `fe49b87`을 확인했다. 선언은 `@heroui/react ^3.2.3`, package-lock.json과 설치본은 `@heroui/react`·`@heroui/styles` 모두 **3.2.3**이다. `src/index.css`에서 `@heroui/react/styles`를 import한다. 화면(feature·page·app)은 HeroUI를 직접 import하지 않는다. `src/shared/ui/`의 어댑터가 HeroUI를 감싼다. 이 문서는 `button`·`icon-button`(`fe49b87`)과 `text-area`(2026-10-27 `5db3f5b`) 어댑터를 확인했다. 2026-11-10 `sy-main` `ce0f151`에서 `drawer`(`1935f32`), `text-input`, `dropdown` 어댑터와 `icon-button`의 입력 매핑을 확인했다(버전 동일). 그 밖의 어댑터(`date-picker`, `chip-group`, `toggle-switch` 등)는 실제 파일을 읽고 판단한다.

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

```tsx
import Button from "~/shared/ui/button/button";

<Button className="outline ec-order-card__detail" fullWidth={false} onClick={onOpen}>상세보기</Button>
```

### 생성 클래스와 크기 덮어쓰기

- HeroUI `Button`이 만드는 클래스는 `button`, `button--<size>`, `button--<variant>`, `button--icon-only` 등이다. 설치본에 `heroui-button` 클래스는 없으므로 `.heroui-button` 선택자는 어떤 요소에도 적용되지 않는다.
- 기본 크기는 `.button`의 `h-10 md:h-9`, `.button--icon-only`의 `w-10 p-0 md:w-9`로 768px 미만 40px, 이상 36px이다.
- 버튼 안 svg는 `.button svg`의 `size-5 sm:size-4`로 640px 미만 20px, 이상 16px이다. CSS가 SVG `width`·`height` 속성보다 우선하므로 lucide `size` prop만 바꾸면 표시 크기가 바뀌지 않는다. 크기를 바꾸려면 화면 CSS에서 `.<scope> .button svg`를 지정하고 `size` prop도 같은 값으로 맞춘다.
- HeroUI 스타일은 `@layer components` 안에 있어 layer 없이 import되는 화면 CSS가 specificity와 관계없이 우선한다.
- 덮어쓰기는 `src/shared/ui/search-state-bar/searchStateBar.css:26`처럼 화면 범위 클래스 아래의 `.button`을 대상으로 한다.

### TextArea

- HeroUI `TextArea`(3.2.3, `dist/components/textarea/textarea.js`)는 react-aria-components `TextArea`를 감싼 스타일 래퍼다. 받은 props를 `<textarea>`에 그대로 펼치고 `className`도 textarea 자신에 붙는다. 래퍼 요소가 없으므로 `.<scope> .text-area-component textarea` 같은 자손 선택자는 어떤 요소에도 맞지 않는다. `.<scope> .text-area-component`로 직접 선택한다.
- `maxLength`, `aria-invalid`, `aria-describedby`, `aria-required`는 DOM에 그대로 붙는다. react-aria는 `aria-invalid`가 참이고 `"false"`가 아니면 `data-invalid="true"`를 더한다(`react-aria-components/dist/private/TextArea.mjs`).
- 글자 수·설명·오류 slot은 없다. 라벨·필수 표시·오류 문단·글자 수는 `src/shared/ui/field-group/field-group.tsx`(`FieldGroup`)를 쓴다. 오류 문단 id는 `${htmlFor}-error`, 글자 수 id는 `counter.id`다. 입력의 `aria-describedby`는 호출처가 오류 id, 글자 수 id 순으로 붙인다. `2350854`부터 FieldGroup에 `hint`(라벨 오른쪽, id `${htmlFor}-hint`)와 `description`(입력 바로 아래, id `${htmlFor}-description`)도 있으며, 두 id의 `aria-describedby` 연결도 호출처가 한다.
- HeroUI의 `.textarea[data-invalid=true]`(`status-invalid-field`) 규칙은 `@layer components` 안에 있다. layer 밖의 `src/shared/ui/text-area/text-area.css` 1행 `border` 단축 속성이 이를 덮으므로 HeroUI 기본 invalid 테두리는 보이지 않는다.
- 공용 `text-area.css`에는 invalid 테두리가 없다. `5db3f5b` 기준 invalid 테두리는 신고 팝업 범위의 `src/features/citizen-participation/ui/report/citizen-report.css:46`(`.cp-field--report .text-area-component[aria-invalid="true"]`)에만 있었다. `ce0f151` 기준으로 해커톤 범위의 `src/features/hackathon/ui/hackathon.css:477`(`.hk-screen .text-area-component[aria-invalid="true"]`, 같은 파일 `:474`는 readonly 바탕)도 있다. 다른 화면에 필요하면 화면 범위 CSS에 둔다. 공용 `text-area.css`에 두면 모든 사용처가 바뀐다.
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
- props 전달·`aria-*`·글자 수 텍스트는 `src/shared/ui/field-group/field-group.test.tsx`, `src/pages/citizen-participation/ui/CitizenCommentRoutes.test.tsx`처럼 jsdom으로 확인한다. 테두리 색과 layer 우선순위는 jsdom이 계산하지 않으므로 화면에서 확인한다.

### TextInput

2026-11-10 `sy-main` `ce0f151`의 `src/shared/ui/text-input/text-input.tsx`(마지막 변경 `f6273c4`)와 설치본 `@heroui/styles` 3.2.3 `input-group.css`를 확인했다. 사용처는 15개 파일이다.

- 공개 import는 `~/shared/ui/text-input/text-input`(default)이다. HeroUI `InputGroup`을 감싸고 지우기·보기 아이콘은 자체 SVG 세트를 쓴다.
- `InputGroup.Input`의 props에서 `size`·`color`·`prefix`를 뺀 나머지는 모두 input에 spread된다. `type`은 spread보다 앞에서 정해지므로 직접 넘기면 `enableShow` 토글보다 우선한다. `enableShow`와 `type`을 함께 넘기지 않는다.
- `enableClear`(기본 true): `value`가 truthy이고 `disabled`·`readOnly`가 아닐 때 "입력 지우기" 버튼을 보이고 `onClear()`를 부른다. 값을 비우는 일은 소비처가 한다.
- `enableShow`(기본 false): "비밀번호 보기/숨기기" 토글을 보인다. 표시 상태는 어댑터 내부에 있다.
- `error`는 wrapper `data-invalid`만 붙인다. 설치본 `.input-group[data-invalid="true"]`가 invalid 테두리를 준다. `aria-invalid`와 오류 문단의 `aria-describedby`는 소비처가 직접 넘긴다(`src/features/auth/ui/SignUpPage.tsx`). `exactOptionalPropertyTypes` 때문에 `aria-describedby`는 조건부 spread로 넘긴다.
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

2026-11-10 `sy-main` `ce0f151`(어댑터 commit `1935f32`)의 `src/shared/ui/drawer/{drawer.tsx,drawer.css,drawer.test.tsx}`, 소비처 `src/app/layout/{AppMenuDrawer.tsx,UserAppShellView.tsx}`, 설치본 `@heroui/react` 3.2.3 `dist/components/drawer/drawer.js`·`close-button/close-button.js`를 확인했다. 소비처는 공통 셸의 전체 메뉴 1곳이다.

- 공개 import는 `~/shared/ui/drawer/drawer`(default, `index.ts` 없음)다. props는 모두 필수다: `open: boolean`, `close: () => void`, `title: string`, `children: ReactNode`. 배치·크기·variant·className 옵션은 없다.
- 제어형이다. 열림 상태는 소비처가 가진다. ESC·배경 클릭·닫기 버튼은 `onOpenChange(false)` → `close()`로 이어지고 소비처가 `open`을 false로 바꾼다. 내용 안에서 닫을 때는 같은 `close`를 부른다(`AppMenuDrawer`의 `NavLink onClick={close}`).
- 구조: `Drawer.Backdrop`(`isOpen`, `onOpenChange`) > `Drawer.Content placement="right"`(설치본 기본은 `bottom`) > `Drawer.Dialog` > `CloseTrigger aria-label="닫기"`, `Header` > `Heading`(`title`), `Body`(`children`). 범위 클래스는 `drawer-component`, `drawer-component__{content,dialog,close,header,heading,body}`이며 소비처가 직접 쓰지 않는다.
- `Drawer.Root`·`Trigger`·`Handle`·`Footer`는 쓰지 않는다. 트리거가 상단 바 안에 있어도 되도록 Backdrop에 열림 상태를 준다. 이 구성에서는 트리거 버튼에 `aria-expanded`·`aria-haspopup`이 자동으로 붙지 않는다.
- 접근성: dialog 이름은 `title` heading이 준다. 소비처 내부 제목은 `h3`부터 쓴다. `CloseTrigger`는 기본 `aria-label="Close"` 뒤에 나머지 props를 펼치므로 어댑터의 "닫기"가 이긴다.
- `drawer.css`는 layer 밖에 두어 HeroUI `@layer components`를 덮는다. backdrop `z-index: var(--z-popup-component)`, content `max-width: var(--app-mobile-max)`·가운데 정렬·`overflow: hidden`, dialog `width: min(320px, 85%)`, 닫기 버튼 44px이다. 뷰포트 너비 미디어 쿼리는 없다. 어댑터 CSS를 `@layer` 안으로 옮기면 이 값을 다시 검토한다.
- `drawer.test.tsx`(jsdom)는 닫힘이면 dialog 없음, `aria-labelledby` 제목과 children, 닫기 버튼으로 close 1회, ESC로 close 1회를 확인한다. 셸 오른쪽 정렬, 배경 클릭 닫힘, 포커스 복귀, z-index는 화면에서 확인한다.

### 적용되지 않는 선택자

`ce0f151` 기준 `.heroui-button`을 대상으로 한 다음 규칙은 적용되지 않는다. 정리는 별도 작업이며 정리 후 이 목록을 갱신한다. `screen.css`의 앱바 규칙은 `7c22acb`에서 `.cp-app-bar .button`으로 고쳐져 목록에서 뺐다.

- `src/features/ec/ui/cart/ec-cart.css:33`
- `src/features/ec/ui/checkout/ec-checkout.css:22`
- `src/shared/ui/screen/screen.css:124`
- `src/shared/ui/load-error/load-error.css:17`
- `src/features/citizen-participation/ui/parts/citizen-parts.css:105`, `:269`
- `src/features/citizen-participation/ui/main/citizen-main.css:100`
- `src/features/meeting-reservation/ui/layout/meeting-reservation.css:98`

`ce0f151` 기준 TextArea 안의 `textarea`를 대상으로 한 다음 규칙은 적용되지 않는다(위 `### TextArea` 참조). 정리는 별도 작업이다.

- `src/features/citizen-participation/ui/parts/citizen-form.css:1`, `:4`, `:7`, `:10`, `:13`, `:16`(`.cp-field--title`·`--background`·`--detail`·`--effect`·`--reference`·`--report` `.text-area-component textarea`)
- `src/features/meeting-reservation/ui/parts/meeting-reservation-parts.css:36`(`.vo-field--agenda .text-area-component textarea`)

### 변경·검증

버전 갱신 시 생성 클래스 이름, 크기 utility, layer 순서와 disabled·pending·접근 가능한 이름을 확인한다. 크기 덮어쓰기는 640px·768px 경계 양쪽 화면에서 확인하며 빌드 통과만으로 화면 검증을 완료 처리하지 않는다. Drawer는 ESC·배경 클릭·닫기 버튼 닫힘, 포커스 복귀, z-index와 셸 정렬을 함께 확인한다. TextInput은 `InputGroup` slot 이름과 `data-invalid` 표시를 확인한다.
