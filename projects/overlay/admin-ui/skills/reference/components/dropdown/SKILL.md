---
name: component-dropdown
description: {{PROJECT_NAME}}의 공용 Dropdown(src/shared/ui/dropdown) 사용 및 수정 가이드. index 기반 선택 계약과 동일 항목 재선택 해제 동작, 내용 폭 고정(fitContent)과 EC key 기반 어댑터 EcSelect를 다룰 때 사용.
---

# Dropdown

`fitContent`·`dropdown.css`·`EcSelect` 전달은 2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다.

## 대상

- `{{PATH:common:shared.ui.dropdown.dropdown}}`
- `{{PATH:common:shared.ui.dropdown.dropdown-css}}` (`fitContent` 경로 전용 규칙. `dropdown.tsx`가 import한다)
- EC 어댑터: `{{PATH:admin-ui:widgets.ec.ui.ec-select}}`(`EcSelect`, `~/widgets/ec`에서 export)

## 계약

`@heroui/react`의 `Select`와 `ListBox`를 감싼 제네릭 래퍼다. 타입 파라미터 `TType`은 `string | number`다.

| prop | 설명 |
| --- | --- |
| `type` | 선택 그룹 식별자. 콜백 첫 인자로 되돌아온다 |
| `index` | 현재 선택 인덱스. 미선택은 `-1` |
| `items` | `{ label: string; value: unknown }[]` |
| `onSelect` | `(type, index) => void` |
| `id`, `ariaLabel`, `label`, `placeholder`, `disabled` | 선택 사항 |
| `fitContent` | 선택 사항, 기본 `false`. 아래 "내용 폭 고정" |

동작에서 반드시 알아야 할 두 가지가 있다.

- **값이 아니라 인덱스로 통신한다.** `items[i].value`는 컴포넌트가 해석하지 않는다. 소비처가 인덱스로 조회한다.
- **같은 항목을 다시 고르면 해제된다.** 재선택 시 `onSelect(type, -1)`이 호출된다. 단일 선택 토글로 동작한다.

`items`가 비어 있으면 `disabled` 값과 무관하게 비활성이다. `aria-label`은 `ariaLabel → label → placeholder → "선택"` 순서로 결정된다. `label`을 주면 trigger에는 선택과 관계없이 `label`이 표시된다.

## 내용 폭 고정 (`fitContent`)

- `false`(기본): HeroUI `Select`에 `fullWidth`를 주어 칸 전체 폭이다. root에 class를 붙이지 않고 trigger는 `Select.Value` + `Select.Indicator`다.
- `true`: `fullWidth`를 끄고 root에 `dropdown--fit`을 준다. trigger 안에서 `Select.Value`와 숨은 측정용 문구를 `span.dropdown__fit`(inline-grid) 한 칸에 겹친다. 칸 폭이 표시될 수 있는 가장 긴 문구의 내용 폭이 되어 선택값이 바뀌어도 trigger 폭이 흔들리지 않는다. JS 측정은 없다.
  - 측정 대상: `label`이 있으면 `label` 하나. 없으면 `placeholder`와 모든 `items[].label`(빈 문자열 제외, 같은 문구는 한 번).
  - 측정용 문구는 `span.dropdown__measure[aria-hidden="true"]`이고 `height: 0; overflow: hidden; visibility: hidden`이라 trigger 높이와 접근성 트리에 들어가지 않는다. 글자 크기는 HeroUI `.select__value`와 같게 1rem, 40rem(640px) 이상 0.875rem이다.
  - trigger 이름·키보드·포커스 ring·팝오버는 HeroUI 그대로다. 팝오버는 trigger 폭 이상으로 열린다.
  - 폭은 바깥 칸이 정한다. root는 블록 수준 flex라 일반 블록 안에서는 여전히 칸을 채운다. 내용 폭이 되는 곳은 바깥이 내용 폭으로 계산되는 칸(`FilterBar`의 `size: "content"` 칸, 표 카드 툴바의 flex 항목)이다. `FilterBar` 767px 이하처럼 칸이 한 줄 전체가 되면 trigger도 칸을 채운다.
- HeroUI 쪽 구조(`fullWidth` 변형 class, `.select__value` 글자 크기, 팝오버 최소 폭 `--trigger-width`)와 버전 갱신 때 확인할 점은 공통 libraries `heroui` 문서 admin-ui "Select 내용 폭(fitContent)"이 다룬다.
- 제한: `placeholder` 없이 미선택이면 react-aria 기본 안내 문구가 보이는데 이 문구는 재지 않는다. 미선택이 될 수 있는 select에는 `placeholder`를 함께 준다. 옵션 수만큼 숨은 텍스트 노드가 생긴다(필터 select 규모를 전제로 한다).

```tsx
import Dropdown from "~/shared/ui/dropdown/dropdown";

<Dropdown type="status" id="status" index={statusIndex} items={statusItems} placeholder="전체" fitContent onSelect={onStatusSelect} />;
```

## `EcSelect` 어댑터

EC 화면의 key 기반 선택 계약(`selectedKey: string | null`, `onChange(key | null)`)을 index 기반 Dropdown에 연결한다. `selectedKey`가 옵션에 없으면 index `-1`(미선택)이고, 재선택 해제는 `onChange(null)`로 돌아온다. `fitContent?: boolean`은 Dropdown에 그대로 넘긴다(미전달이면 Dropdown 기본 `false`).

```tsx
import { EcSelect } from "~/widgets/ec";

<EcSelect id="order-status" ariaLabel="주문 상태" options={statusOptions} selectedKey={statusKey} placeholder="전체" fitContent onChange={onStatusChange} />;
```

## 사용 기준

- 선택 상태는 소비처가 인덱스로 보관한다. 미선택은 `-1`로 표현한다.
- 해제가 허용되지 않는 화면이라면 `-1` 수신 시 소비처가 이전 값을 유지해야 한다. 컴포넌트는 해제를 막지 않는다.
- `fitContent`는 바깥 칸이 내용 폭일 때만 준다. `FilterBar`의 select 칸(`size: "content"`)과 표 카드 툴바의 select에 준다. 폼처럼 칸을 채우는 자리에서는 생략한다. 비 EC 목록 툴바는 공용 `ListToolbar`가 이미 `fitContent`를 준다(공통 utils의 `list-query` 문서).
- 사용처를 다시 셀 때: `git grep -l "<Dropdown" -- src`(확인 기준 33개 파일, `EcSelect` 정의 포함), `git grep -l "<EcSelect" -- src`(14개 파일), `git grep -l "fitContent" -- src`(36개 파일. 화면 29개와 Dropdown·`EcSelect`·`FilterBar`·`ListToolbar`·`table-card.css` 정의·주석 파일 포함).

## 수정 규칙

- index 기반 계약과 재선택 해제 동작은 다수 화면이 의존한다. 값 기반으로 바꾸지 않는다.
- `items` 비었을 때 자동 비활성 규칙을 유지한다.
- 다중 선택이 필요하면 이 컴포넌트를 확장하지 말고 사용자에게 요청한다.
- `fitContent` 기본값 `false`와 기본 경로(`fullWidth`, root class 없음, trigger 구조)를 유지한다. 폼·팝업의 select는 기본 경로에 의존한다.
- `dropdown.css`는 `.dropdown--fit` 아래로만 쓴다. 기본 경로 Select에 영향을 주는 전역 `.select*` 규칙을 두지 않는다.
- 측정용 글자 크기는 HeroUI `.select__value`를 따라야 하므로 HeroUI 버전을 올리면 다시 확인한다.

## 함께 고칠 테스트

- Dropdown·`EcSelect`를 렌더해 단언하는 테스트는 없다(확인 기준 `git grep -l -E "Dropdown|EcSelect|dropdown--fit" -- tests` 0건). `fitContent` 경로나 기본 경로를 바꾸면 SSR 마크업으로 기본 경로(`dropdown--fit` 없음)와 `fitContent` 경로(`dropdown--fit`, `dropdown__measure[aria-hidden]` 개수)를 단언하는 테스트 추가를 검토하고, 화면에서 선택 전후 trigger 폭과 640px 경계 글자 크기를 확인한다.
