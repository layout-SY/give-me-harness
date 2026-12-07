---
name: reference-ui-library-lucide-react
description: admin-ui·user-ui의 line-icons 어댑터와 user-ui의 남은 직접 import 현황에서 lucide-react 아이콘을 사용할 때 확인할 프로젝트별 버전·접근성·import 계약.
---

# lucide-react

이 문서의 구현 근거는 프로젝트별 절에 한정한다. 한 프로젝트의 import 계약을 다른 프로젝트에 적용하지 않는다.

## admin-ui

### 목적과 확인 범위

관리자 프로젝트의 기존 SVG 세트에 없는 커머스·지표 아이콘을 기존 의존성으로 제공한다. 2026-11-19 `sy-main` `4ee1c23`의 package.json(`^1.25.0`), package-lock.json·설치본(`1.25.0`), `{{PATH:common:shared.assets.icons.line-icons}}`(마지막 변경 `f078b9d`, named re-export 45개)를 확인했다. 다른 프로젝트나 버전에는 현재 계약을 재확인한다.

어댑터는 `b6fc92d`(2026-09-30)로 추가되어 `sy-main`에 있다. 신규 설치가 필요한 프로젝트에는 기존 의존성이라는 설명을 적용하지 않는다.

### 구현 계약과 사용법

- 새 소비처는 직접 패키지 import 대신 `~/shared/assets/icons/line-icons`의 `<Name>LineIcon`을 사용한다. 2026-11-19 기준 `lucide-react`를 직접 import하는 파일은 `line-icons.ts` 하나다(meeting 기능은 `d641bef`에서 제거됨).
- 어댑터는 named re-export이며 `size`, `strokeWidth`, `className`, SVG 접근성 속성 등 원래 props를 유지한다. 색은 `currentColor`; 호출부 CSS의 width·height로 크기를 맞출 수 있다.
- 필요한 아이콘만 어댑터에 추가한다. 전체 namespace import나 모든 아이콘의 동적 registry는 만들지 않는다. named export는 미사용 export 제거를 지원하지만 실제 번들 크기 검증을 대신하지 않는다.
- 확인된 이름은 `Package`, `TrendingUp`, `TrendingDown`, `Minus`, `CircleCheck`, `CircleAlert`, `ChartColumn` 등이다. 이름 변경을 추정하지 말고 설치본의 export를 확인한다.
- 장식 아이콘은 `aria-hidden="true"`; 의미는 인접 텍스트나 부모의 접근성 이름으로 전달한다. 아이콘만 있는 버튼은 버튼 자체의 이름을 제공한다.

```tsx
import { PackageLineIcon } from "~/shared/assets/icons/line-icons";

<span className="nav-link__icon"><PackageLineIcon aria-hidden="true" /></span>
```

ReactNode를 받는 `.ts` 모델에 넣어야 하면 `createElement(PackageLineIcon)`을 사용한다. 2026-11-19 현재 이 방식의 사용처는 없다. 사이드바 `{{PATH:admin-ui:widgets.side-navigation.model._navigation8}}`는 `ec75775`부터 `*.icon.tsx` 세트를 쓴다. 어댑터 사용처는 39개 파일이다: `{{PATH:admin-ui:pages.ec-all-glob}}` 28개, `{{PATH:admin-ui:pages.hackathon-all-glob}}` 5개, `{{PATH:admin-ui:widgets.ec.ui.dir}}` 2개, `{{PATH:admin-ui:widgets.ec-seller.ui.dir}}` 2개, 공용 `{{PATH:common:shared.ui.dir}}`의 `TrendBadge`·`Thumbnail` 2개(`Thumbnail`의 `fallback="icon"`이 `ImagePlusLineIcon`을 쓴다). 어댑터 수정 후 타입 검사·lint·build에서 export와 사용처를 확인한다.

## user-ui

### 확인 범위와 현재 상태

2026-11-19 사용자 프로젝트 `sy-main` `44531e1`을 확인했다. 선언은 `^1.25.0`, package-lock.json과 설치본은 **1.28.0**이다.

- 공용 아이콘 어댑터 `{{PATH:common:shared.assets.icons.line-icons}}`가 있다(`04de5aa`에서 추가, `8b760c0`·`f5fb627`·`464bf3b`에서 확장). admin-ui와 같은 위치·이름 규칙이며 named re-export만 한다. `size`, `strokeWidth`, `className`, SVG 접근성 속성 등 원래 props를 유지하고 색은 `currentColor`다.
- export는 13종이다: `ArrowUpRightLineIcon`, `CheckLineIcon`, `ChevronLeftLineIcon`, `ChevronRightLineIcon`, `CircleLineIcon`, `CircleDotLineIcon`, `InfoLineIcon`, `LockLineIcon`, `MenuLineIcon`, `PencilLineIcon`, `ShieldCheckLineIcon`, `StarLineIcon`, `Trash2LineIcon`. 각각 lucide 1.28.0의 같은 이름 export를 감싼다.
- 어댑터 사용처는 11개 파일이다. `{{PATH:user-ui:shared.ui.screen.screen-header}}`(`onBack`의 뒤로 버튼), `{{PATH:user-ui:features.hackathon.ui.dir}}` 7개, `{{PATH:user-ui:features.citizen-participation.ui.dir}}` 3개(공지 목록, 댓글 목록, 제안 상세) 파일이다.
- 어댑터 밖에서 27개 파일이 `lucide-react`를 직접 import한다. 내역은 `{{PATH:common:shared.ui.dir}}` 10개(`accordion`, `chip-group`, `choice-card-group`, `image-carousel/image-frame`, `image-gallery-modal`, `load-error`, `progress-steps`, `quantity-stepper`, `screen/top-app-bar`, `thumbnail`), `{{PATH:common:features.ec.dir}}` 12개, `{{PATH:user-ui:features.meeting.dir}}` 4개, `{{PATH:user-ui:app.layout.UserAppShellView}}` 1개다. 예: `{{PATH:user-ui:features.ec.ui.parts.ProductCard}}`의 `ShoppingCart`. 직접 import는 [UI 자산 선정과 라이브러리 정책](../../../policy/ui-library/SKILL.md)의 공용 어댑터 규칙과 맞지 않는 현재 상태다. 기존 사용처의 정리는 별도 작업이다.
- `UserAppShellView.tsx`의 `LogOut`·`Menu`는 어댑터가 없던 시점에 그 소비처 한정으로 직접 import를 택했다. 지금은 같은 아이콘을 감싼 `MenuLineIcon`이 있다. 이 파일은 새 소비처의 기준이 아니며 정리 대상이다.
- 같은 프로젝트에 자체 SVG 세트 `{{PATH:common:shared.assets.icons.icon-files-glob}}`가 있으며 20개 파일이 사용한다(테스트 제외). `siren.icon.tsx`는 lucide `siren`의 path를 옮긴 자체 SVG이며 ISC 고지를 주석에 둔다. 이 파일은 `lucide-react`를 import하지 않으므로 직접 import 파일 수는 문자열 검색이 아니라 `from "lucide-react"`로 센다.
- 새 소비처는 패키지를 직접 import하지 않고 `~/shared/assets/icons/line-icons`의 `<Name>LineIcon`을 쓴다. 필요한 아이콘은 설치본의 export 이름을 확인한 뒤 named re-export로 한 줄씩 추가한다. 전체 namespace import나 동적 registry는 만들지 않는다. 기존 직접 import를 새 소비처의 기준으로 삼지 않는다.
- 어댑터 추가는 공용 경로(`{{PATH:common:shared.assets.dir}}`) 변경이므로 작업 범위에 포함됐는지 먼저 확인한다.

```tsx
import { ChevronRightLineIcon } from "~/shared/assets/icons/line-icons";

// src/features/hackathon/ui/MySubmissionPage.tsx
<button type="button" className="hk-text-action" onClick={onViewResult}>
  결과 보기
  <ChevronRightLineIcon aria-hidden="true" size={16} />
</button>
```

### 사용 시 주의

- 장식 아이콘은 `aria-hidden="true"`로 숨기고, 아이콘만 있는 버튼은 `IconButton`의 `aria-label` 또는 `title`로 버튼 자체의 이름을 제공한다.
- HeroUI `Button`·`IconButton` 안의 아이콘 크기는 HeroUI CSS(`.button svg`)가 정하므로 `size` prop만으로는 표시 크기가 바뀌지 않는다. [HeroUI user-ui 절](../heroui/SKILL.md#user-ui)에 따라 화면 CSS와 `size` 값을 함께 맞춘다.
- 이름 변경을 추정하지 말고 설치본 1.28.0의 export를 확인한다.
- 어댑터를 바꾼 뒤에는 타입 검사·lint·build로 export와 사용처를 확인한다.
