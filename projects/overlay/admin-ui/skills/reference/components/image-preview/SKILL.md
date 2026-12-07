---
name: component-image-preview
description: {{PROJECT_NAME}}의 공용 이미지 미리보기 대화상자(src/shared/ui/image-preview) 사용 및 수정 가이드. 이미지를 크게 보는 대화상자의 열림 계약, 실제 크기 규칙, 딤 영역과 접근성 한계를 다룰 때 사용.
---

# ImagePreviewModal

2026-11-19 `sy-main` `4ee1c23`(이미지 공용화 `726a78f` 병합 뒤)에서 확인했다. HeroUI는 `@heroui/react`·`@heroui/styles` 3.2.4다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 대상

- `{{PATH:admin-ui:shared.ui.image-preview.image-preview-modal}}`(default export `ImagePreviewModal`, 타입 `ImagePreviewModalProps`)
- `{{PATH:admin-ui:shared.ui.image-preview.image-preview-modal-css}}`
- 크기 토큰: `{{PATH:admin-ui:shared.assets.css._cp-admin-css}}`의 `--cp-preview-modal-w`·`--cp-preview-modal-h`·`--cp-card-pad`
- 딤 offset 변수: `--cp-shell-nav-offset`(`{{PATH:admin-ui:app.router.cp-admin-shell-css}}`)

## 계약

| prop | 타입 | 의미 |
| --- | --- | --- |
| `url` | `string \| null`, 필수 | 미리볼 이미지 주소. `null`이면 닫혀 있다 |
| `alt` | `string`, 필수 | 이미지 대체 텍스트. 화면 문구는 호출부가 정한다 |
| `onClose` | `() => void`, 필수 | 닫기 버튼·ESC·딤 클릭 때 부른다 |

- 렌더: 공용 `Modal`(`~/shared/ui/modal`, HeroUI `Modal` 래퍼)에 `open={url !== null}`, `close={onClose}`, `className="image-preview"`를 넘기고, 안에 `img.image-preview__image`와 "닫기" `Button`(`className="secondary"`)을 둔다.
- 열림 상태는 호출부가 가진다. 내부 상태와 구독은 없다.
- 닫힘 경로는 "닫기" 버튼, ESC, 딤 클릭 세 가지다. ESC·딤은 HeroUI 기본 동작이다. 이미지 클릭으로는 닫히지 않는다.
- 포커스 가두기·복귀는 HeroUI가 맡는다. "닫기"는 실제 `Button`이라 키보드로 닿는다.

### 크기 규칙(CSS)

- 이미지
  - 원본 픽셀 크기로 그리고 **작은 원본은 키우지 않는다**(`width: auto`, `height: auto`).
  - **큰 원본은 비율을 지켜 줄인다**: `max-width: 100%`(대화상자 폭), `max-height: var(--cp-preview-modal-h)`, `object-fit: contain`.
  - `align-self: center`가 없으면 flex의 stretch로 이미지 폭이 대화상자만큼 늘어난다. 지우지 않는다.
- 대화상자(`.image-preview`)
  - 폭은 이미지에 맞추고 최대 `--cp-preview-modal-w`(`min(100%, max(28rem, 80vw))`)까지 넓힌다.
  - 최소 폭은 `min(28rem, calc(100vw - var(--cp-shell-nav-offset, 0px) - 5rem))`이다. 본문 영역이 28rem보다 좁으면 그 폭에 맞춘다.
  - 세로 배치 gap 0.75rem, 패딩 `--cp-card-pad`(1.5rem, 767px 이하 1rem).
  - 높이 한도 `--cp-preview-modal-h`는 `min(70vh, calc(100vh - 12rem))`이다. 낮은 화면에서 닫기 버튼이 잘리지 않게 뺀 값이다.
- 딤: `.modal__backdrop:has(.image-preview)`가 `left`·`width`를 `--cp-shell-nav-offset`만큼 좁혀 대화상자를 본문 영역(사이드바 오른쪽) 가운데에 둔다. 셸 밖(변수 없음)에서는 0px로 전체 화면이다.

```tsx
import ImagePreviewModal from "~/shared/ui/image-preview/image-preview-modal";

// 화면 controller가 preview: { url, onOpen(index), onClose }를 가진다(src/pages/npc/ui/npc-editor-view.tsx)
<ImagePreviewModal url={preview.url} alt="NPC 이미지 미리보기" onClose={preview.onClose} />
```

## 사용처(확인 시점)

| 소비처 | 여는 방식 | alt |
| --- | --- | --- |
| `{{PATH:common:shared.ui.image-modal.image-modal}}`(`ImageModal`) | `open-image` 구독 state. `url={imageUrl \|\| null}`로 빈 문자열은 열지 않는다 | "이미지 미리보기" |
| `{{PATH:admin-ui:pages.npc.ui.npc-editor-view}}` | 화면 controller `preview` state | "NPC 이미지 미리보기" |
| `{{PATH:admin-ui:pages.tutorial.ui.tutorial-editor-view}}` | 화면 controller `preview` state | "튜토리얼 페이지 미리보기" |

`open-image` 발행처와 셸 마운트는 `image-modal` reference에 있다.

## 사용 기준

- 이미지를 크게 보는 대화상자를 화면마다 만들지 않는다. 로컬 `Modal` + `img` 조합 대신 이 컴포넌트를 쓴다.
- 여는 방식을 고른다.
  - 화면 controller가 이미 열림 상태(`preview.url` 등)를 가지면 이 컴포넌트를 직접 렌더한다(npc·tutorial).
  - 그 밖의 단순 "크게 보기"는 `pubsub.publish("open-image", url)`로 셸의 `ImageModal`을 쓴다.
- 새 탭(`window.open`)으로 이미지를 여는 대신 이 미리보기를 쓴다. 이미지가 아닐 수 있는 첨부는 이미지로 판정될 때만 미리보기로 연다(문의 첨부, `image-modal` reference).
- `alt`는 이미지의 의미를 적는다. 일반 문구 "preview" 같은 영어 대체 텍스트를 쓰지 않는다.
- 현재 소비처는 모두 다른 오버레이 밖에서 연다. 다른 오버레이 안에서 여는 경우는 겹침을 확인한 선례가 없으므로 새로 쓸 때 확인한다.

## 현재 한계

- **대화상자에 접근 가능한 이름이 없다.** HeroUI `Modal.Dialog`에 제목(`Modal.Heading`)도 `aria-label`도 주지 않는다. 공용화 전 NPC·tutorial 대화상자와 네이티브 `<dialog>` `ImageModal`도 같아 회귀는 아니지만, 공용화로 모든 미리보기에 같은 상태가 퍼졌다. 개선 후보는 `alt`를 대화상자 이름으로도 쓰는 것이며(마크업 한 줄), 적용 여부는 사용자 결정 뒤에 정한다. 그 전까지 계약에 이름 prop을 임의로 추가하지 않는다.
- **최소 폭은 HeroUI 내부 class에 의존한다.** HeroUI 3.2.4 Modal 컨테이너가 내용 폭(sm 이상 `w-fit`)에 좌우 `p-10`이라 %로 하한을 두면 사라진다. 그래서 최소 폭의 `5rem`은 컨테이너 좌우 여백(`p-10` = 2.5rem × 2)을 뺀 값이다. 딤 규칙도 `.modal__backdrop`(fixed `inset-0` `w-full`) 내부 class에 의존한다. HeroUI를 올리면 두 규칙을 다시 확인한다.
- 수치(28rem, 5rem, 0.75rem, 토큰 값)는 위 CSS 파일을 기준으로 다시 확인한다. 이 문서의 값은 확인 시점의 값이다.

## 수정 규칙

- props(`url`·`alt`·`onClose`)와 `url !== null` 열림 조건을 유지한다. 빈 문자열 처리는 호출부(`ImageModal`)가 한다.
- 작은 원본을 확대하지 않는 규칙과 비율 유지 축소 규칙을 함께 유지한다. `width: 100%`나 `object-fit: cover`로 바꾸지 않는다.
- 크기 값은 토큰(`--cp-preview-modal-w`·`-h`·`--cp-card-pad`)으로 바꾼다. 화면별로 덮지 않는다.
- ESC·딤 닫힘을 자체 리스너로 다시 구현하지 않는다(`modal` reference와 같다).
- 공용 `Modal`의 구조(`Modal.Root > Backdrop > Container > Dialog`)를 바꾸면 딤·최소 폭 규칙이 함께 깨진다.
- 검증: `{{PATH:admin-ui:tests.image-preview-modal-view-test}}`(4건, `executeTsx` mock 방식)를 함께 고친다. 크기 규칙·딤 정렬·사이드바 접기 상태는 브라우저에서 수동으로 본다.
