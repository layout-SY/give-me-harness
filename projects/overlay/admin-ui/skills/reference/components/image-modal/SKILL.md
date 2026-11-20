---
name: component-image-modal
description: {{PROJECT_NAME}}의 전역 이미지 미리보기(src/shared/ui/image-modal) 사용 및 수정 가이드. pub-sub `open-image`로 열리는 셸 싱글턴, 발행처·셸 마운트, 화면 state로 여는 미리보기와의 구분을 다룰 때 사용.
---

# ImageModal

2026-11-19 `sy-main` `4ee1c23`(이미지 공용화 `726a78f` 병합 뒤)에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 대상

- `src/shared/ui/image-modal/image-modal.tsx`
- 표현: `src/shared/ui/image-preview/image-preview-modal.tsx`(`ImagePreviewModal`, `image-preview` reference)
- 이벤트 계약: `src/shared/lib/pub-sub/events.ts`의 `"open-image": string`

`image-modal.css`와 `--z-image-modal-component`(`_variables.css`)는 삭제됐다. 표현·크기·딤은 `ImagePreviewModal`이 가진다.

## 계약

**props가 없다.** 소비처가 직접 렌더하지 않고 pub-sub 이벤트로 여는 셸 싱글턴이다.

- `~/shared/lib/pub-sub`의 `usePubSub`으로 `open-image`를 구독하고 열림 URL을 state(`imageUrl: string | null`)로 가진다.
- 이벤트 이름은 `open-image`이고 payload는 이미지 URL 문자열이다. 열려면 `pubsub.publish("open-image", url)`을 부른다.
- 렌더는 `<ImagePreviewModal url={imageUrl || null} alt="이미지 미리보기" onClose={…} />` 한 줄이다. 빈 문자열이 발행되면 열지 않는다.
- 닫힘은 "닫기" 버튼, ESC, 딤 클릭이며 모두 `imageUrl`을 `null`로 만든다. ESC·딤은 HeroUI 기본 동작이다. 이미지 클릭으로는 닫히지 않는다.
- 공용화 전과 달라진 점: 네이티브 `<dialog>`(top layer, 검은 딤 + X 아이콘)가 HeroUI overlay(카드 + "닫기" 버튼)로 바뀌었다. alt는 "preview"에서 "이미지 미리보기"로 바뀌었다. 크기 규칙(작은 원본은 키우지 않고 큰 원본은 비율을 지켜 줄임)은 `image-preview` reference를 따른다.

## 셸 마운트(확인 시점 3곳)

| 셸 | 위치 | 비고 |
| --- | --- | --- |
| 이벤트 관리 | `src/app/router/event-admin-shell.tsx` | |
| 관리자(manage) | `src/app/router/manage-admin-shell.tsx` | item·EC 관리자 리뷰 화면 포함 |
| `/ec` 판매자 센터 | `src/app/router/ec-seller-shell.tsx` `EcSellerCenter`의 `cp-shell` 첫 자식 | 승인 상태 분기에만 둔다. 거부·확인 중 분기에는 두지 않는다 |

- `/ec/apply`(`src/app/router/ec-apply-shell.tsx` `EcApplyShell`)에는 마운트하지 않았다. 신청·신청 완료 화면에 미리보기 트리거가 없다. 그 셸에 미리보기가 생기면 그때 마운트를 정한다.
- 다시 셀 때: `git grep -n "<ImageModal" -- src/app/router`.

## 발행처(확인 시점 6곳)

| 화면 | 위치 | 발행 조건 |
| --- | --- | --- |
| billboard 상세 | `src/pages/billboard/hook/use-billboard-detail-controller.ts` `preview.onOpen` | `url`이 있을 때 |
| 사용하지 않는 파일 | `src/pages/unused-files/hook/use-unused-files-controller.ts` `onPreview` | `url`이 있을 때 |
| 이벤트 설정 | `src/widgets/event-admin/hook/use-event-configs.ts` `onImagePreview` | `url`이 있을 때 |
| item 이미지 | `src/pages/item/hook/use-item-form-image.ts` `onPreview` | `url`이 있을 때(공용화 전 `window.open`) |
| EC 관리자 리뷰 첨부 | `src/pages/ec-admin-review/hook/use-ec-admin-review-controllers.ts` `onAttachmentOpen` | `isEcAdminReviewAttachmentUrl(url)`(http·https)일 때. 리뷰 첨부는 이미지다(공용화 전 `window.open`) |
| EC 판매자 문의 첨부 | `src/pages/ec-inquiry/hook/use-ec-inquiry-controllers.ts` `onAttachmentOpen` | http(s)이고 `isEcInquiryImageAttachment`가 true일 때. 그 밖의 http(s) 첨부는 `window.open(url, "_blank", "noopener,noreferrer")`로 새 탭을 유지한다 |

- 다시 셀 때: `git grep -n 'publish("open-image"' -- src`. 구독은 `image-modal.tsx` 1곳, 타입 선언은 `events.ts` 1곳이다.
- 발행하는 화면은 반드시 위 셸 중 하나 아래에 있어야 한다. 셸에 `ImageModal`이 없으면 발행해도 아무것도 열리지 않는다.

### 문의 첨부 이미지 판정(`src/pages/ec-inquiry/lib/ec-inquiry-attachment.ts`)

문의 첨부에는 형식 필드가 없어 확장자로 판정한다.

1. `name`을 trim해 값이 있으면 **name의 확장자만** 본다. URL은 보지 않는다.
2. name이 `null`·공백이면 URL에서 `scheme://authority`(userinfo 포함, 첫 `/`·`?`·`#` 앞까지)를 지운 경로를 만들고, 그 경로의 첫 `?`·`#` 앞까지에서 확장자를 본다. 호스트 이름 끝의 `.png`를 확장자로 읽지 않기 위해서다.
3. 확장자는 마지막 `/` 뒤 파일명의 마지막 `.` 뒤를 소문자로 비교한다. `jpg`·`jpeg`·`png`·`gif`·`webp`일 때만 이미지다.

경계 사례(현재 동작)

| 입력 | 결과 | 이유 |
| --- | --- | --- |
| name `photo.JPG` | 이미지 | 대소문자 무시 |
| name에 확장자가 없거나 `.pdf`, URL은 `.png` | 이미지 아님 | name이 있으면 URL을 보지 않는다 |
| name `.png`(점으로 시작) | 이미지 | 확장자 `png`로 읽는다 |
| name `photo.` | 이미지 아님 | 빈 확장자 |
| name null, URL `…/a.webp?v=2` | 이미지 | 쿼리 제외 |
| name null, URL 쿼리 안에만 `.png` | 이미지 아님 | 쿼리 제외 |
| name null, URL `https://cdn.example.png`(경로 없음) | 이미지 아님 | 경로가 비어 있다 |
| name null, 퍼센트 인코딩 경로 `a.png%3F…` | 이미지 아님 | 디코딩하지 않는다 |

판정이 틀리면 새 탭으로 열리는 쪽이라 안전하다. 규칙을 바꾸면 `tests/ec-inquiry-attachment.test.mjs`(3건)와 `tests/ec-seller-api.test.mjs`의 문의 첨부 분기 테스트를 함께 고친다.

## 사용 기준

- 셸에 한 번만 마운트한다. 화면마다 새로 배치하지 않는다.
- 화면에서 단순히 이미지를 크게 보려면 대화상자를 만들지 말고 `open-image`를 발행한다. 빈 URL은 발행하지 않는다(`if (url) pubsub.publish("open-image", url)`).
- 화면 controller가 이미 미리보기 열림 상태를 가지면(npc·tutorial의 `preview: { url, onOpen(index), onClose }`) `ImagePreviewModal`을 화면에서 직접 렌더한다. 두 경로 모두 표현은 같다.
- 새 탭(`window.open`)으로 이미지를 열지 않는다. 이미지가 아닐 수 있는 첨부는 판정 뒤 이미지일 때만 발행하고 나머지는 새 탭을 유지한다.
- 외부 입력 URL은 발행 전에 http(s)를 확인한다(리뷰·문의 선례). `javascript:` 같은 URL은 발행하지 않는다.
- `Thumbnail`에는 확대 기능을 넣지 않는다. 소비처 버튼이 발행한다.

## 수정 규칙

- 이벤트 이름 `open-image`와 payload(URL 문자열)는 발행 측과의 계약이다. 바꾸면 위 발행처를 모두 찾아 함께 고친다.
- 구독 `useEffect`는 마운트 때 1회 구독하고 정리 함수로 해제한다(의존성은 `pubsub`). 이 형태를 유지한다.
- props 기반 제어를 추가하면 싱글턴 전제가 깨진다. 화면 state로 열어야 하면 `ImagePreviewModal`을 직접 쓴다. 이 컴포넌트에 props를 더해야 하면 사용자에게 요청한다.
- 표현(마크업·CSS·크기)은 이 파일에서 바꾸지 않고 `ImagePreviewModal`에서 바꾼다.
- 셸을 추가하거나 셸 구조를 바꾸면 마운트 목록과 셸 렌더 테스트를 확인한다. `tests/unused-files-route-menu.test.mjs`는 `ImageModal`을 mock해 manage 셸에 1개인지 보고(event 셸 단언은 없다), `tests/ec-seller-api.test.mjs`는 실제 `ImageModal`이 든 승인 상태 `SellerShell`을 `renderToString`한다.
