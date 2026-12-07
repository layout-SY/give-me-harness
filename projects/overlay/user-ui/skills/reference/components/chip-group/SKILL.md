---
name: component-chip-group
description: {{PROJECT_NAME}}의 공용 단일 선택 칩 묶음 ChipGroup(HeroUI TagGroup 어댑터) 사용 및 수정 가이드. scroll·wrap 배치, scroll 배치의 휠 변환·스크롤바 규칙을 다룰 때 사용.
---

# ChipGroup

2026-11-30 `sy-main` `ab84302`(휠 가로 스크롤 `65da877` 병합 뒤)에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 대상

- `{{PATH:user-ui:shared.ui.chip-group.chip-group}}`
- `{{PATH:user-ui:shared.ui.chip-group.chip-group-css}}`
- `{{PATH:user-ui:shared.ui.chip-group.chip-group-test}}`
- 의존: `@heroui/react` `TagGroup`·`Tag`(선언 `^3.2.3`, 설치본 3.2.3), `lucide-react` `Check`

HeroUI 쪽 계약은 공통 HeroUI 라이브러리 문서의 user-ui `ChipGroup` 절도 함께 본다.

## 공개 import

```tsx
import ChipGroup, { type ChipItem } from "~/shared/ui/chip-group/chip-group";
```

## props와 동작 계약

| prop | 타입·기본값 | 동작 |
| --- | --- | --- |
| `items` | `readonly ChipItem<TValue>[]` (`{ label, value }`) | 칩 목록. `value`가 `Tag` `id`·React key |
| `value` | `TValue \| null` | 제어형 선택값. `null`이면 선택 없음 |
| `label` | `string` | 칩 묶음의 접근 가능한 이름(`aria-label`) |
| `layout` | `"scroll" \| "wrap"`, 기본 `"scroll"` | 루트 class `chip-group--<layout>`. scroll은 한 줄 가로 스크롤, wrap은 줄바꿈 |
| `disabled` | `boolean`, 기본 `false` | 모든 항목을 `disabledKeys`로 넘긴다. 항목별 disabled 없음 |
| `onChange` | `(value: TValue) => void` | 현재 값과 다른 항목을 골랐을 때만 호출. `disallowEmptySelection`이라 재선택 해제 없음 |

- 선택된 칩 앞에 `Check`(14px, `aria-hidden`)를 그리고 `textValue={item.label}`을 명시한다.
- React Aria `useTagGroup`은 항목이 있으면 `role="grid"`다. 방향키 이동은 React Aria가 맡는다.

## scroll 배치의 휠 변환

- `ChipGroup` 내부에 있다(공용 hook 없음). `useRef<HTMLDivElement>`를 `TagGroup.List`에 `ref`로 넘긴다. React 19에서 `ref`는 HeroUI `TagGroupList`의 나머지 props로 react-aria-components `TagList`에 전달되어 `.chip-group__list`(`role="grid"`, 스크롤 컨테이너) div에 붙는다.
- `useEffect(…, [layout])`에서 `layout === "scroll"`일 때만 네이티브 `wheel` 리스너를 `{ passive: false }`로 등록하고 cleanup에서 해제한다. scroll→wrap 전환·언마운트 때 해제된다. React `onWheel`은 passive라 `preventDefault`가 무시되므로 쓰지 않는다.
- 판정 순서(이벤트마다 치수를 다시 읽고 캐시하지 않는다)
  1. `ctrlKey`(핀치 줌)·`shiftKey`(브라우저 기본 가로 스크롤)면 개입하지 않는다.
  2. `Math.abs(deltaX) >= Math.abs(deltaY)`(가로 입력 우세, `deltaY` 0 포함)면 개입하지 않는다.
  3. `max = scrollWidth - clientWidth`가 0 이하(넘치지 않음)면 개입하지 않는다.
  4. `deltaY`를 픽셀로 환산한다: `DOM_DELTA_LINE`은 1줄 40px(`WHEEL_LINE_PX`), `DOM_DELTA_PAGE`는 목록 `clientWidth`, 그 밖은 그대로.
  5. 위로(음수) 굴렸고 `scrollLeft <= 0`이거나, 아래로(양수) 굴렸고 `scrollLeft >= max - 1`이면 개입하지 않아 페이지 세로 스크롤로 넘긴다. `- 1`은 확대 배율의 소수 `scrollLeft` 오차 허용이다.
  6. 그 외에는 `preventDefault()` 후 `scrollLeft += 환산값`(즉시 이동, smooth 없음).
- 리스너는 스크롤 위치만 바꾸고 state·선택·포커스·`onChange`를 건드리지 않는다. 방향키로 포커스된 칩을 보이게 하는 일은 React Aria `scrollIntoView`가 맡는다. 터치 스와이프는 wheel 이벤트가 아니므로 영향이 없다.

## scroll 배치의 스크롤바

- 공통: `.chip-group--scroll .chip-group__list { flex-wrap: nowrap; overflow-x: auto; padding-bottom: 2px; }`.
- 터치·비마우스(`@media not all and (hover: hover) and (pointer: fine)`): `scrollbar-width: none`, `::-webkit-scrollbar { display: none }`으로 숨긴다.
- 마우스(`@media (hover: hover) and (pointer: fine)`): `padding-bottom: 6px`(칩과 스크롤바 간격), `::-webkit-scrollbar { height: 6px }`, track `transparent`, thumb `var(--clr-cool-gray-300)`·`border-radius: 999px`. Firefox용 `scrollbar-width: thin`·`scrollbar-color: var(--clr-cool-gray-300) transparent`는 `@supports not selector(::-webkit-scrollbar)` 안에 둔다.
- 구조 이유: Chromium 121+는 같은 요소에 `scrollbar-width`·`scrollbar-color`가 `auto`가 아니면 `::-webkit-scrollbar`를 무시한다. 숨김 규칙을 기본 규칙에 두거나 thin을 함께 두면 Chrome에서 6px 둥근 thumb가 적용되지 않는다.
- Firefox thin 두께는 브라우저가 정한다. 브라우저·OS별 실제 스크롤바 표시와 칩과의 6px 간격은 화면에서 확인하지 않았다.
- 스크롤바 전용 토큰은 없다. 화면 기준은 프로젝트 `DESIGN.md`의 칩 선택 `scroll` 배치 항목이다.
- 알려진 제한: `overflow-x: auto`가 세로도 잘라 `[data-focus-visible]` outline(2px + offset 2px)이 위아래에서 일부 잘릴 수 있다.

## 사용 기준과 예시

- 한 줄에 다 들어가지 않을 수 있는 카테고리 필터는 `scroll`, 폼 안의 유형 선택처럼 모두 보여야 하는 선택지는 `wrap`을 쓴다. 라디오 의미의 카드형 단일 선택은 `choice-card-group`을 쓴다.
- 사용처: `{{PATH:user-ui:features.ec.ui.market.EcMarketPage}}`(상품 카테고리, scroll), `{{PATH:user-ui:features.ec.ui.support.EcInquiryWritePage}}`(문의 유형, wrap, `disabled={isSubmitting}`).

```tsx
<ChipGroup items={categories} value={category} label="상품 카테고리" onChange={(next) => onCategoryChange?.(next)} />
<ChipGroup items={TYPE_ITEMS} value={values.type} label="문의 유형" layout="wrap" disabled={isSubmitting} onChange={(next) => onTypeChange?.(next)} />
```

## 수정 규칙

- 기능·페이지는 HeroUI `TagGroup`·`Tag`를 직접 import하지 않고 이 어댑터를 쓴다.
- 공개 props를 바꾸면 위 두 사용처와 이 문서, 공통 HeroUI 문서의 user-ui `ChipGroup` 절을 함께 고친다.
- 휠 리스너는 passive로 바꾸지 않는다. 끝 처리·가로 입력 예외를 없애면 페이지 스크롤이 칩 위에서 막히므로 사용자 확인 없이 바꾸지 않는다.
- 휠 판정 치수는 effect에서 캐시하지 않고 이벤트마다 읽는다. 줄 환산값 40px은 사용자 확정값이므로 임의로 바꾸지 않는다.
- 스크롤바 표준 속성(`scrollbar-width: thin`·`scrollbar-color`)을 `@supports not selector(::-webkit-scrollbar)` 밖으로 꺼내지 않는다.
- 다른 가로 스크롤 영역에도 같은 휠 변환이 필요해지면 그때 공용 hook으로 승격을 제안한다. 지금은 이 컴포넌트에만 있다.
- `chip-group.css`는 layer 밖이라 HeroUI `tag--md`·`tag--default` class 위를 덮는다. layer 배치를 바꾸면 칩 크기·색을 다시 확인한다.

## 함께 고칠 테스트

- `{{PATH:user-ui:shared.ui.chip-group.chip-group-test}}`(jsdom, 휠 9건·선택 2건): 넘칠 때 변환·`preventDefault`·`role="grid"`, 넘치지 않음, 왼쪽 끝 위로·오른쪽 끝 아래로, 가로 우세·`ctrlKey`·`shiftKey`, 줄 40px·페이지 `clientWidth` 환산, wrap 개입 없음, scroll→wrap 전환 뒤 해제, 언마운트 해제, 다른 칩 클릭 시 `onChange` 1회, 선택된 칩 재클릭 시 미호출.
- jsdom에는 레이아웃이 없으므로 `scrollWidth`·`clientWidth`를 `.chip-group__list` 인스턴스에 `Object.defineProperty`로 정의한다. `scrollLeft`도 클램프되지 않아 끝 판정은 값을 직접 지정해 검사한다. `new WheelEvent`에 `cancelable: true`를 빼면 `defaultPrevented`가 항상 false다.
- `{{PATH:user-ui:features.ec.ui.EcPages-test}}`, `{{PATH:user-ui:pages.ec.model.useEcControllers-test}}`를 사용처 회귀로 함께 실행한다.
- 실제 넘침·스크롤바 표시는 PC 브라우저 화면에서 확인한다.
