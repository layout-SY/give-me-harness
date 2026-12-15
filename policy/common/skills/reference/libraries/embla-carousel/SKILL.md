---
name: reference-ui-library-embla-carousel
description: user-ui의 embla-carousel-react 기반 공용 이미지 캐러셀 어댑터(src/shared/ui/image-carousel의 ImageCarousel·ImageFrame과 이를 감싼 ImageGalleryModal)를 재사용하거나 수정할 때 확인할 버전·입력·접근성·스타일 계약.
---

# embla-carousel

이 문서의 구현 근거는 프로젝트별 절에 한정한다. admin-ui `sy-main`(`4ee1c23`, 2026-11-19)에는 `embla-carousel*`가 선언되어 있지 않다.

## user-ui

### 목적과 확인 범위

여러 장의 상품 이미지를 가로 스와이프로 넘기는 캐러셀을 공용 어댑터로 제공한다. 2026-11-19 사용자 프로젝트 `sy-main` `44531e1`을 확인했다. 선언은 `embla-carousel-react ^8.6.0`(`b52a5bc`, 2026-09-28 추가)이고 package-lock.json과 설치본은 `embla-carousel-react`·`embla-carousel`·`embla-carousel-reactive-utils` 모두 **8.6.0**이다. `embla-carousel-react`의 peer는 `react ^16.8.0 || ^17.0.1 || ^18.0.0 || ^19.0.0`이고 프로젝트 선언은 `react ^19.2.8`이다. 공식 문서와의 원문 대조와 브라우저 확인은 하지 않았다. 계약은 어댑터 코드와 설치본 기준이다. 2026-12-15 user-ui `sy-main` `bedf450`에서 선언·설치 버전(8.6.0), 어댑터·전체 보기 계약, 사용처와 `ImageFrame`의 주소 처리(`a3fdae2`, `cb7757b`에서 병합)를 다시 확인했다.

- 어댑터: `{{PATH:user-ui:shared.ui.image-carousel.image-carousel}}`·`{{PATH:user-ui:shared.ui.image-carousel.image-frame}}`·`{{PATH:user-ui:shared.ui.image-carousel.image-carousel-css}}`·`{{PATH:user-ui:shared.ui.image-carousel.index}}`. 공개 import는 `~/shared/ui/image-carousel`(default `ImageCarousel`, named `ImageFrame`, type `CarouselImage`)다. `embla-carousel-react` import는 `image-carousel.tsx`에만 있다. 이 폴더는 `b52a5bc` 뒤로 `image-frame.tsx`만 `a3fdae2`(이미지 출처 허용 정책 제거)에서 바뀌었고 나머지 세 파일은 `b52a5bc` 그대로다.
- 전체 보기: `{{PATH:user-ui:shared.ui.image-gallery-modal.image-gallery-modal}}`(default `ImageGalleryModal`, `index.ts` 없음)가 `ImageCarousel`을 `fit="contain"`으로 감싼다.
- 사용처: `{{PATH:user-ui:features.ec.ui.product.EcProductDetailPage}}`(`ImageCarousel`·`ImageGalleryModal`), `{{PATH:user-ui:features.ec.ui.parts.ProductCard}}`(`ImageFrame`만 사용, embla 없음).
- 제외: 루프, 자동 재생, 한 화면에 여러 장 표시, 플러그인. 어댑터는 플러그인 없이 `{ startIndex, align: "start", containScroll: "trimSnaps" }`만 넘기고 슬라이드 폭은 100%다. 필요하면 어댑터 확장을 먼저 확인받는다.
- 한 줄 가로 스크롤 칩은 캐러셀이 아니라 CSS 가로 스크롤(`ChipGroup layout="scroll"`)을 쓴다. 한 장 확대는 전역 `ImageModal`(pubsub `open-image`, user-ui `reference/components`의 `component-image-modal` 문서)을 쓴다.

### 어댑터 계약

| `ImageCarousel` prop | 필수·기본값 | 계약 |
| --- | --- | --- |
| `images` | 필수 | `readonly CarouselImage[]`(`{ src, alt }`). 빈 배열이면 캐러셀 없이 `ImageFrame` 빈 상태와 `overlay`만 그린다 |
| `label` | 필수 | 캐러셀 영역의 `aria-label` |
| `startIndex` | `0` | embla `startIndex`와 점 표시의 초기값. 내부 선택 상태는 마운트 때 한 번만 이 값으로 정한다. 위치를 새로 정하려면 다시 마운트한다(`ImageGalleryModal`은 열릴 때 내용을 새로 마운트한다) |
| `fit` | `"cover"` | `ImageFrame`의 `data-fit`. `contain`은 전체 보기용 |
| `onIndexChange` | 선택 | embla `select` 이벤트에서 `selectedScrollSnap()` 값으로 호출한다. `select`는 위치가 바뀔 때만 발생하므로 마운트 직후에는 호출하지 않는다 |
| `onImageClick` | 선택 | 있으면 슬라이드마다 `button.cp-carousel__hit`(`aria-label="${alt} 크게 보기"`)로 감싼다. 드래그 이동이 설치본 기본 `dragThreshold`(10px)를 넘으면 embla가 click을 막아 호출되지 않는다 |
| `overlay` | 선택 | viewport 밖, 점 표시 앞에 한 번 그린다. 위치는 소비처 CSS가 정한다 |

- 이동: 포인터 드래그·스냅은 embla가 맡는다. viewport(`tabIndex=0`)의 ←/→ 키는 `scrollPrev`/`scrollNext`, 점 버튼은 `scrollTo(index)`를 부른다. 점은 이미지가 2장 이상일 때만 그린다.
- `ImageFrame`: `image: CarouselImage | undefined`, `fit?`, `overlay?`. 1:1 비율이다. 출처·형식 검사 없이(user-ui `a3fdae2`에서 출처 허용 정책 제거) 받은 `image.src`를 다듬지 않고 그대로 `<img draggable={false} referrerPolicy="no-referrer">`에 넣는다. trim은 값 유무 판단(`image && image.src.trim() ? image.src : null`)에만 쓴다. `image`가 없거나 `image.src`가 `""`·공백뿐이거나 로드에 실패하면 `role="img"` 대체 아이콘(`aria-label`은 `image.alt`, `image`가 없으면 `"이미지 없음"`)을 그린다. 로드 실패는 그 주소를 기억해 판단하므로 `src`가 바뀌면 다시 시도한다.
- `ImageGalleryModal`: `open`·`images`·`onClose` 필수, `startIndex?`(0), `label?`("이미지 전체 보기"). 네이티브 `<dialog>`를 `showModal()`로 연다. 닫기 버튼, Esc(`cancel`), 배경 클릭이 `onClose()`로 이어지고 열림 상태는 소비처가 가진다. 열려 있을 때만 내용을 그리고 `n / 전체` 카운터(`aria-live="polite"`)를 `onIndexChange`로 갱신한다.

### 접근성과 스타일

- 영역은 `role="region"`·`aria-roledescription="carousel"`·`aria-label`, 슬라이드는 `role="group"`·`aria-roledescription="slide"`·`aria-label="n / 전체"`, 점 버튼은 `aria-label="n번째 이미지 보기"`·`aria-current`다.
- 화면 밖 슬라이드의 확대 버튼에 `inert`·`aria-hidden`을 두지 않으므로 탭 순서에 남는다. 이때 화면 동작은 확인하지 않았다.
- `image-carousel.css`가 track `display: flex`·`touch-action: pan-y pinch-zoom`, slide `flex: 0 0 100%`, `--focus` outline을 정한다. 점은 24px 버튼 안의 8px 원이고 현재 점은 폭 18px이다. 전환 효과는 두지 않는다(user-ui `DESIGN.md`의 레이아웃 속성 애니메이션 금지).
- class는 `cp-carousel*`, `cp-image-frame*`이다. 소비처는 `overlay` 요소와 바깥 배치만 화면 CSS로 정한다.

```tsx
import ImageCarousel, { type CarouselImage } from "~/shared/ui/image-carousel";
import ImageGalleryModal from "~/shared/ui/image-gallery-modal/image-gallery-modal";

<ImageCarousel
  images={images}
  label={`${product.name} 이미지`}
  onIndexChange={setImageIndex}
  onImageClick={(index) => {
    setImageIndex(index);
    setIsGalleryOpen(true);
  }}
/>
<ImageGalleryModal open={isGalleryOpen} images={images} startIndex={imageIndex} label={`${product.name} 이미지 전체 보기`} onClose={() => setIsGalleryOpen(false)} />
```

### 변경·검증

- jsdom에는 embla 초기화에 쓰이는 `ResizeObserver`·`IntersectionObserver`·`matchMedia`가 없어 테스트에서 stub한다(`{{PATH:user-ui:shared.ui.image-gallery-modal.image-gallery-modal-test}}`, `{{PATH:user-ui:features.ec.ui.EcPages-test}}`). 이 테스트는 렌더·카운터·닫기·모달 열기와 `ImageFrame`의 주소 처리(다른 출처 주소를 그대로 그림, 공백 주소는 대체 아이콘. `image-gallery-modal.test.tsx`)만 확인하고 드래그·스냅은 확인하지 않는다. `ImageFrame` 전용 테스트 파일은 없다.
- `ImageFrame`에 출처 허용 목록이나 주소 정규화를 다시 넣지 않는다(사용자 확정 2026-12-04). `<img>`에 넣는 값은 `trim()`하지 않는다. 출처 제한이 다시 필요해 보이면 요구사항을 먼저 확인받는다.
- 어댑터 변경 후 `npm run lint`·`npm run build`·`npm run test`를 실행하고 화면에서 드래그 스냅, 드래그 후 click 차단, 방향키, 점 이동, 전체 보기 시작 위치를 확인한다. 빌드 통과만으로 화면 검증을 완료 처리하지 않는다.
- major 갱신 시 `select` 이벤트, `selectedScrollSnap`, `dragThreshold`의 click 차단, `useEmblaCarousel` 반환 형태를 다시 확인한다.

## 중앙 등록

- 세션 초안: user-ui `ec-구매자-UI`(2026-09-28)의 `unknown/skill-drafts.md` 1절.
- 2026-11-19 `sy-main` `44531e1` 코드와 대조해 등록했다. 초안의 번들 크기(약 7KB gzip)는 확인하지 않아 넣지 않았다. 초안에 없던 `startIndex` 초기화 시점, `onIndexChange` 호출 시점, 화면 밖 슬라이드의 탭 순서를 코드 기준으로 더했다.
- 갱신(2026-12-15): user-ui `ec-product-image`(2026-12-04)의 갱신 요청을 `sy-main` `bedf450` 코드와 대조해 확인 범위, 폴더 변경 이력, `ImageFrame`의 주소 처리, 테스트 범위와 수정 규칙을 고쳤다. 이번 변경으로 화면 확인은 하지 않았다.
