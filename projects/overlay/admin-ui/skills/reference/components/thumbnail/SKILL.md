---
name: component-thumbnail
description: {{PROJECT_NAME}}의 공용 썸네일(src/shared/ui/thumbnail) 사용 및 수정 가이드. 목록·상세 썸네일, 아바타, 로고 미리보기, 틀 채우기 이미지의 크기·fallback·접근성 계약을 다룰 때 사용.
---

# Thumbnail

2026-11-19 `sy-main` `4ee1c23`(이미지 공용화 `726a78f` 병합 뒤)에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 대상

- `{{PATH:common:shared.ui.thumbnail.thumbnail}}`(default export `Thumbnail`, 타입 `ThumbnailSize`·`ThumbnailFallback`·`ThumbnailProps`)
- `{{PATH:common:shared.ui.thumbnail.thumbnail-css}}`

## 계약

| prop | 타입·기본값 | 의미 |
| --- | --- | --- |
| `url` | `string \| null`, 필수 | 이미지 주소. `null`·빈 문자열이면 fallback을 그린다 |
| `alt` | `string`, 필수 | 대체 텍스트. 도메인 문구는 호출부가 정한다. `""`이면 장식으로 본다 |
| `size` | `"table" \| "wide" \| "sm" \| "md" \| "lg" \| "fill"`, `"table"` | 크기와 비율. 비율을 따로 정하는 prop은 없다 |
| `shape` | `"rounded" \| "circle"`, `"rounded"` | `circle`은 `border-radius: 9999px`(아바타·원형 로고) |
| `fit` | `"cover" \| "contain"`, `"cover"` | 이미지의 `object-fit` |
| `fallback` | `"dash" \| "icon" \| { content: ReactNode }`, `"dash"` | 빈 값과 로드 실패에 같은 내용을 쓴다 |
| `emptyLabel` | `string`, `"썸네일 없음"` | 빈 값·로드 실패 칸의 접근성 이름 |

| size | 크기·비율 | 테두리·모서리·배경 |
| --- | --- | --- |
| `table` | 폭 6rem, 16:9, `margin-inline: auto`(표 칸 가운데) | gray-200 1px, 0.375rem, cool-gray-100 |
| `wide` | 폭 `--cp-preview-wide`, `max-width: 100%`, 16:9, 왼쪽 맞춤 | `table`과 같다 |
| `sm`·`md`·`lg` | 2.5rem·3.5rem·`--cp-preview-square` 정사각, `inline-grid`, `flex-shrink: 0` | cool-gray-200 1px, 0.5rem, cool-gray-100 |
| `fill` | 부모의 100%×100%, 비율 없음 | 테두리 없음, `border-radius: inherit`, 배경 투명. 틀은 부모가 가진다 |

- fallback
  - `"dash"`: `aria-hidden` "-" 문자.
  - `"icon"`: `ImagePlusLineIcon`(`~/shared/assets/icons/line-icons`)을 칸의 45% 크기, `aria-hidden`으로 그린다. class는 `thumbnail__icon`.
  - `{ content }`: 호출부가 넣는 노드(이니셜, `UserLineIcon`·`StoreLineIcon`, "이미지 없음" 문구 등). 노드 안의 아이콘은 호출부가 `aria-hidden`을 준다.
- 로드 실패: `img`의 `onError`가 실패한 URL을 state에 기억하고 fallback을 그린다. 같은 칸에 다른 URL이 오면 다시 이미지를 그린다.
- 접근성
  - url이 있으면 `<img src alt loading="lazy">`를 `span.thumbnail` 안에 그린다.
  - 빈 값·로드 실패이고 `alt === ""`이면 칸을 `aria-hidden="true"`로 두고 role을 주지 않는다(장식).
  - 그 밖의 빈 값·로드 실패는 `role="img"` + `aria-label={emptyLabel}`이다.
- class: 기본값(`table`·`rounded`·`cover`)은 `thumbnail` 하나만 붙는다. 변형은 `is-wide`·`is-sm`·`is-md`·`is-lg`·`is-fill`·`is-circle`·`is-contain`이고 CSS는 `.thumbnail:where(.is-*)`로 써서 명시도가 `.thumbnail`과 같다.
- 업로드·확대 보기 기능은 없다. 확대는 소비처 버튼이 `open-image`를 발행하거나 `ImagePreviewModal`을 연다(`image-modal`·`image-preview` reference).

```tsx
import Thumbnail from "~/shared/ui/thumbnail/thumbnail";

// 표 셀(src/widgets/ec/ui/ec-table-cells.tsx)
<Thumbnail url={imageUrl} alt={name} size="sm" fallback="icon" />

// 원형 로고, 빈 값은 장식(src/pages/ec-settings/ui/ec-settings-profile-view.tsx)
<Thumbnail
  url={form.brandLogoUrl}
  alt={form.brandLogoUrl ? "현재 브랜드 로고" : ""}
  size="lg"
  shape="circle"
  fallback={{ content: <StoreLineIcon aria-hidden="true" /> }}
/>

// 부모 틀 채우기(src/widgets/event-admin/ui/event-config-list.tsx)
<Thumbnail url={hasImage ? field.value : null} alt="" size="fill" fit="contain" fallback={{ content: <span className="event-config-image__empty">이미지 없음</span> }} />
```

## 사용처(확인 시점)

`{{PATH:common:src.dir}}` 19개 파일이 import한다. 사용 전 `git grep -l "~/shared/ui/thumbnail/thumbnail" -- src`로 다시 센다.

- `table` 기본값: video 목록·재생목록(`{{PATH:admin-ui:pages.video.ui.video-table}}`, `playlist-editor-view.tsx`).
- `wide`: billboard 상세 미리보기(`{{PATH:admin-ui:pages.billboard.ui.billboard-detail-view}}`).
- `sm`·`md`·`lg`: EC 표 셀 `EcProductCell`(`{{PATH:admin-ui:widgets.ec.ui.ec-table-cells}}`), EC 관리자 상세·목록(`{{PATH:admin-ui:pages.ec-admin-all-glob}}`), 문의 첨부(`{{PATH:admin-ui:pages.ec-inquiry.dir}}`), 카테고리 아이콘(원형), 판매자 사이드바 아바타(`{{PATH:admin-ui:widgets.ec-seller.ui.ec-seller-profile}}`, 원형·`UserLineIcon`), 리뷰 작성자 아바타(원형·이니셜), 브랜드 로고(ec-settings 원형, ec-seller-apply 사각).
- `fill`: 상품 대표·등록 이미지(`{{PATH:admin-ui:pages.ec-product.dir}}`), 이벤트 설정 카드(`contain`), image-manager 슬롯(`ImageSlotItem`·`ImageSlotRow`).

## 사용 기준

- 이미지 표시 칸(썸네일·아바타·로고 미리보기·틀 채우기)은 `<img>`를 직접 쓰지 말고 이 컴포넌트를 쓴다. 별도 Avatar·EcThumbnail 같은 래퍼를 새로 만들지 않는다(`EcThumbnail`·`EcAdminCategoryAvatar`는 이 컴포넌트로 흡수되어 삭제됐다).
- 화면별 크기·테두리·색 차이는 소비처 범위 CSS `.<scope> .thumbnail`로 덮는다. 변형 CSS가 `:where()`라서 범위 CSS가 로드 순서와 관계없이 이긴다. 예: `.ec-seller-profile .thumbnail`(2.25rem·테두리 없음), `.ec-apply .ec-upload-box > .thumbnail`(테두리 없음·gray-500·아이콘 1.5rem).
- 틀(비율·테두리·배경·오버레이)이 화면 고유이면 `size="fill"`로 두고 틀은 부모 CSS가 가진다.
- 이름이 버튼 `aria-label`이나 인접 텍스트에 있으면 `alt=""`로 장식 처리한다. 빈 칸만 장식으로 둘 때는 `alt={url ? "…" : ""}`처럼 넘긴다.
- 이니셜 계산 등 도메인 값은 소비처가 만들어 `{ content }`로 넘긴다.
- 정적 장식 이미지(월드맵, 카테고리 배지 아이콘)와 큰 미리보기 대화상자는 대상이 아니다.

## 수정 규칙

- 기본값(`table`·`rounded`·`cover`·`"dash"`·"썸네일 없음")과 기본 마크업(class `thumbnail` 하나)은 video 소비처와의 계약이다. 바꾸면 기본값 사용처를 모두 확인한다.
- 변형 class 규칙은 `:where()` 밖으로 꺼내지 않는다. 꺼내면 소비처 범위 CSS가 지는 경우가 생긴다.
- `alt === ""`의 장식 규칙과 `role="img"`·`aria-label` 분기를 유지한다.
- 빈 값과 로드 실패에 다른 fallback을 주는 prop을 추가하려면 먼저 요구를 확인한다(현재는 같다).
- 새 size를 추가할 때는 사용처가 둘 이상인지 확인하고, 1곳뿐이면 범위 CSS로 해결한다.
- 검증: `{{PATH:admin-ui:tests.thumbnail-view-test}}`(9건, `renderToString`)를 함께 고친다.
