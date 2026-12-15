---
name: component-thumbnail
description: {{PROJECT_NAME}}의 공용 미리보기 썸네일 Thumbnail(src/shared/ui/thumbnail) 사용 및 수정 가이드. 크기, 값이 없을 때와 로드 실패 때의 대체 아이콘 계약을 다룰 때 사용.
---

# Thumbnail

2026-12-15 user-ui `sy-main` `bedf450`에서 확인했다(이미지 출처 정책 제거 `a3fdae2`는 `cb7757b`에서 병합). 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

같은 이름의 admin-ui 컴포넌트와는 props·크기·fallback 계약이 다르다. admin-ui 문서를 이 프로젝트에 적용하지 않는다.

## 대상

- `{{PATH:common:shared.ui.thumbnail.thumbnail}}`(default export `Thumbnail`)
- `{{PATH:common:shared.ui.thumbnail.thumbnail-css}}`
- `{{PATH:user-ui:shared.ui.thumbnail.thumbnail-test}}`
- 의존: `lucide-react` `ImageOff`

## 공개 import

```tsx
import Thumbnail from "~/shared/ui/thumbnail/thumbnail";
```

`index.ts`는 없다.

## props와 동작 계약

| prop | 타입·기본값 | 동작 |
| --- | --- | --- |
| `src` | `string \| null \| undefined` | 이미지 주소. 받은 값을 그대로 `<img src>`에 넣는다 |
| `alt` | `string` | `<img alt>`이자 대체 아이콘의 `aria-label` |
| `size` | `"sm" \| "md" \| "lg"`, 기본 `"md"` | 56px(첨부 타일)·72px(목록)·88px(주문 상품). 루트 class `cp-thumbnail--<size>` |

| `src` 입력 | 결과 |
| --- | --- |
| `null`·`undefined`·`""`·공백뿐인 문자열 | `<img>`를 그리지 않고 대체 아이콘 |
| 그 밖의 문자열 | 다듬지 않고 그대로 `<img loading="lazy" referrerPolicy="no-referrer">` |
| 로드 실패(`onError`) | 그 주소를 `failedSrc`로 기억하고 대체 아이콘으로 바꾼다. `src`가 다른 값으로 바뀌면 다시 시도한다 |

- 출처·형식 검사는 하지 않는다. 다른 출처(`https://...`) 주소도 그대로 그린다.
- 대체 아이콘은 `span.cp-thumbnail__fallback`(`role="img"`, `aria-label={alt}`) 안의 `ImageOff`(`sm` 18px, 그 밖 24px, `aria-hidden`)다.
- 루트는 `span.cp-thumbnail`(`inline-flex`, `flex-shrink: 0`)이고 크기는 CSS 변수 `--cp-thumbnail-size`, 모서리는 `md` 14px·`sm` 10px·`lg` 16px, 배경은 `--field-bg`다. 이미지는 `object-fit: cover`다.

## 사용 기준과 예시

- 목록·주문 행·첨부 타일의 작은 라운드 사각 미리보기에 쓴다. 1:1 대표 이미지와 캐러셀은 `~/shared/ui/image-carousel`의 `ImageFrame`·`ImageCarousel`을 쓴다(공통 `embla-carousel` 라이브러리 문서의 user-ui 절).
- 사용처: `{{PATH:user-ui:features.ec.ui.parts.ProductLineItem}}`(`thumbnailSize` prop, 기본 `"lg"`), `{{PATH:user-ui:features.ec.ui.parts.AttachmentTiles}}`(`"lg"`). 다시 셀 때: `git grep -l "~/shared/ui/thumbnail/thumbnail" -- src`.
- 확대 보기 기능은 없다.

```tsx
<Thumbnail src={imageUrl} alt={name} size={thumbnailSize} />
<Thumbnail src={attachment.url} alt={attachment.name} size="lg" />
```

## 수정 규칙

- 값 유무 판단(`src && src.trim() ? src : null`)은 사용자 확정 동작이다(2026-12-04). 출처 허용 목록이나 주소 정규화를 다시 넣지 않는다. 출처 제한이 다시 필요해 보이면 요구사항을 먼저 확인받는다.
- `<img>`에 넣는 값을 `trim()`하거나 바꾸지 않는다. `failedSrc`는 받은 문자열과 비교한다.
- `referrerPolicy="no-referrer"`와 `onError` 대체 처리는 유지한다.
- props를 바꾸면 위 사용처와 `DESIGN.md`의 "EC 구매자 화면용 공용 요소" 표 "미리보기 썸네일" 행을 함께 고친다.

## 함께 고칠 테스트

- `{{PATH:user-ui:shared.ui.thumbnail.thumbnail-test}}`(jsdom): 같은 출처 렌더, 다른 출처 주소를 그대로 `src`에 넣음, `null`·`""`·공백 값의 대체 표시와 `aria-label`, 로드 실패 뒤 대체 표시
- `{{PATH:user-ui:features.ec.ui.EcPages-test}}`를 사용처 회귀로 함께 실행한다.
