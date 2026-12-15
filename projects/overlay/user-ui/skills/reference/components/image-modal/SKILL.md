---
name: component-image-modal
description: {{PROJECT_NAME}}의 전역 한 장 이미지 미리보기 ImageModal(src/shared/ui/image-modal, pub-sub open-image) 사용 및 수정 가이드. 여는 이벤트 계약과 빈 값 처리, 앱 마운트 위치를 다룰 때 사용.
---

# ImageModal

2026-12-15 user-ui `sy-main` `bedf450`에서 확인했다(이미지 출처 정책 제거 `a3fdae2`는 `cb7757b`에서 병합). 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

같은 이름의 admin-ui 컴포넌트와는 표현(네이티브 `<dialog>` 대 `ImagePreviewModal`)과 마운트 위치가 다르다. admin-ui 문서를 이 프로젝트에 적용하지 않는다.

## 대상

- `{{PATH:common:shared.ui.image-modal.image-modal}}`(default export `ImageModal`)
- `{{PATH:user-ui:shared.ui.image-modal.image-modal-css}}`(`.image-modal`, z-index `--z-image-modal-component`)
- `{{PATH:user-ui:shared.ui.image-modal.image-modal-test}}`
- 이벤트 계약: `{{PATH:common:shared.lib.pub-sub.events}}`의 `"open-image": string`
- 의존: `usePubSub`(`~/shared/lib/pub-sub`), 닫기 아이콘 `~/shared/assets/icons/close.icon`

## 공개 import

```tsx
import ImageModal from "~/shared/ui/image-modal/image-modal";
```

`index.ts`는 없다.

## 계약

**props가 없다.** `{{PATH:user-ui:App}}`에 한 번 놓인 앱 싱글턴이고, pub-sub 이벤트 `open-image`(payload는 이미지 주소 문자열)를 구독해 열린다.

| 발행한 값 | 결과 |
| --- | --- |
| `""`·공백뿐인 문자열 | 열리지 않는다. 열려 있는 동안 발행되면 닫힌다 |
| 그 밖의 문자열 | 다듬지 않고 그대로 `<img src referrerPolicy="no-referrer">`에 넣어 네이티브 `<dialog>`를 `showModal()`로 연다 |

- 출처·형식 검사는 하지 않는다. 다른 출처 주소도 그대로 연다.
- 닫기: 닫기 버튼(`aria-label="이미지 닫기"`), Esc(`cancel`), 배경 클릭. 모두 열림 주소를 `null`로 만든다. dialog의 `aria-label`과 이미지 `alt`는 `"이미지 미리보기"`다.
- 열림 주소가 없으면 `null`을 반환해 dialog를 그리지 않는다.
- 로드 실패 때의 대체 표시는 없다(`onError` 없음).

## 사용 기준과 예시

- 한 장을 크게 볼 때 쓴다. 여러 장을 넘겨 보는 전체 보기는 `{{PATH:user-ui:shared.ui.image-gallery-modal.image-gallery-modal}}`(`ImageGalleryModal`, 화면 state로 여는 제어형 모달)를 쓴다.
- 화면마다 새로 배치하지 않는다. 앱에 한 번 놓인 이 컴포넌트에 `open-image`를 발행한다.
- 확인 시점에 `open-image`를 발행하는 운영 코드는 없다(발행은 테스트에만 있다). 다시 볼 때: `git grep -n 'publish("open-image"' -- src`. 아래는 테스트의 발행 형태다.

```tsx
const { pubsub } = usePubSub();
pubsub.publish("open-image", imageUrl);
```

## 수정 규칙

- 값 유무 판단(`url.trim() ? url : null`)은 사용자 확정 동작이다(2026-12-04). 출처 허용 목록이나 주소 정규화를 다시 넣지 않는다. 출처 제한이 다시 필요해 보이면 요구사항을 먼저 확인받는다.
- 발행된 값을 `trim()`하거나 바꿔서 `<img>`에 넣지 않는다.
- 로드 실패 대체 표시는 요구가 확인되기 전에는 추가하지 않는다.
- 구독 `useEffect`는 마운트 때 1회 구독하고 정리 함수로 해제한다(의존성은 `pubsub`). 이 형태를 유지한다.
- props 기반 제어를 추가하면 싱글턴 전제가 깨진다. 화면 state로 열어야 하면 `ImageGalleryModal`을 쓰거나 사용자에게 요청한다.
- 이벤트 이름이나 payload 타입을 바꾸면 `events.ts`, 발행처와 이 문서를 함께 고친다.

## 함께 고칠 테스트

- `{{PATH:user-ui:shared.ui.image-modal.image-modal-test}}`(jsdom): dialog·닫기 버튼 이름, 다른 출처 주소로 열리고 `src`가 받은 값과 같음, 공백 값이면 열리지 않음. jsdom에 없는 `showModal`·`close`는 `beforeEach`에서 stub한다.
- `{{PATH:user-ui:App-test}}`는 이 컴포넌트를 mock으로 바꾼다. 경로를 옮기면 mock 경로도 함께 고친다.
