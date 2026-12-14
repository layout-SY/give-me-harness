---
name: component-popup
description: {{PROJECT_NAME}}의 공용 모달 Popup(dialog.custom-popup)과 표준 파트(PopupBody 등) 사용 및 수정 가이드. 열림 상태 소유, 닫기 경로(ESC·배경 클릭)와 닫힘 애니메이션, 크기·모서리 계약(셸 폭에서 좌우 24px 여백, 모서리 8px, 전역 Dialog와 같은 값)과 덮어쓰기 규칙, 테스트 stub 관례를 다룰 때 사용.
---

# 공용 팝업(Popup)

2026-12-14 `sy-main` `7189328`(팝업·대화 상자 모서리·폭 변경 `2ef9973` 포함)에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다. 화면 측정·시각 확인은 하지 않았다(아래 "확인 범위").

## 대상

- `{{PATH:common:shared.ui.popup.index}}`: 공개 export. CSS import 순서는 `popup.css` → `popup.responsive.css`(주석 한 줄, 뷰포트 분기 없음) → `./popup` → `./parts/popup-parts`(`popup-parts.css`를 import)다.
- `{{PATH:common:shared.ui.popup.popup}}`: `Popup` 컴포넌트(default export).
- `{{PATH:common:shared.ui.popup.popup-css}}`: `dialog.custom-popup`의 배경·폭·모서리·쌓임 순서·애니메이션, `::backdrop`, `.custom-popup-content`. `.popup-item`·`.popup-button` 규칙은 TSX에서 쓰이지 않는다.
- `{{PATH:user-ui:shared.ui.popup.parts.popup-parts}}`·`popup-parts.css`: 표준 파트. `popup-parts.css`는 `.custom-popup-content`와 같은 요소에 붙으므로 `popup.css`보다 뒤에 로드되어야 한다.
- 의존: `~/shared/lib/utils/complete-after-animation`(`completeAfterAnimation`).

## 공개 import

```ts
import Popup, { PopupActions, PopupBody, PopupCallout, PopupFootnote, PopupHeading, PopupIcon, PopupMeta, PopupNotice } from "~/shared/ui/popup";
```

- CSS는 `index.ts`가 import한다. 소비처는 `popup.css`를 따로 import하지 않는다.

## props와 동작 계약

제어형이다. 열림 상태는 소비처가 갖고 `Popup`은 스스로 닫지 않는다. props는 `HTMLAttributes<HTMLDialogElement>`를 확장한다.

| prop | 타입·필수 | 동작 |
| --- | --- | --- |
| `open` | `boolean`, 필수 | true면 `closing` class를 지우고 `active`를 붙인 뒤 닫혀 있으면 `showModal()`. false가 되고 dialog가 열려 있으면 `active`를 지우고 `closing`을 붙여 `CustomDialogSlideOutToBottom` 애니메이션이 끝난 뒤 `dialog.close()`하고 `closing`을 지운다 |
| `close` | `() => void`, 필수 | ESC(dialog 요소의 `keyup`, `preventDefault`·`stopPropagation`)와 배경 클릭(`click` 이벤트의 `target`이 dialog 자신)에서 부른다. 소비처가 `open`을 false로 바꾼다 |
| `children` | `ReactNode`, 필수 | dialog 안에 그대로 렌더한다. 닫혀 있어도 렌더한다 |
| 그 밖의 dialog 속성 | `HTMLAttributes<HTMLDialogElement>` | dialog에 그대로 넘긴다(`aria-labelledby`, `id`, `role` 등). `className`은 `custom-popup` 뒤에 붙는다. `onCancel`·`tabIndex`는 컴포넌트가 덮어쓴다(`onCancel`은 기본 동작을 막고, `tabIndex`는 `-1`) |

- 브라우저 기본 ESC 닫기(`cancel`)는 막고 `close()`로만 닫는다.
- dialog의 `onClose`를 받는 prop과 내부 ref 공개는 없다. 닫힌 뒤 시점이 필요하면 자식에서 `closest("dialog")`로 찾은 dialog의 `close` 이벤트를 구독한다(`{{PATH:user-ui:shared.ui.address-search.address-search-popup}}` 선례).

표준 파트(모두 `readonly` props):

| 파트 | props와 기본값 | DOM·규격 |
| --- | --- | --- |
| `PopupBody` | `children`, `align`(`"start"`·`"center"`, 기본 `"start"`), `tone`(`"accent"`·`"danger"`, 기본 `"accent"`), `id`, `className` | `div.custom-popup-content.popup-body`(+ `--center`·`--danger`). 패딩 `24px 20px`, 간격 `12px` |
| `PopupIcon` | `children`, `tone` | `span.popup-icon`, `aria-hidden="true"` |
| `PopupHeading` | `title`, `titleId`(팝업 `aria-labelledby`가 가리키는 id), `subtitle` | `h2.popup-heading__title`. 빈 `subtitle`은 그리지 않는다 |
| `PopupMeta` | `name`, `detail` | 빈 `detail`은 그리지 않는다 |
| `PopupNotice` | `title`, `description`, `emphasis`, `tone`(`"tint"`·`"outline"`, 기본 `"tint"`) | 팝업 밖 페이지 본문에서도 같은 규격으로 쓴다 |
| `PopupCallout` | `children` | `div.popup-callout`. 안에는 `p`를 넣는다 |
| `PopupFootnote` | `children` | `p.popup-footnote` |
| `PopupActions` | `children` | `div.popup-actions`. 자식이 둘 이상이면 `--pair`(1:1 그리드), 하나면 전체 폭. 버튼 최소 높이 48px, 간격 8px |

## 크기·모서리 계약

user-ui 작업 `modal-shape`(2026-12-11, 사용자 결정 D1·D2·D7)에서 정했다. `DESIGN.md` 5절 "팝업·대화 상자"와 같다.

- 폭: `width: calc(min(var(--app-mobile-max), 100%) - 2 * var(--space-6));`. 고정 모바일 셸 폭(`--app-mobile-max` 480px)에서 좌우 24px(`--space-6`) 여백을 뺀다. 화면 폭 320px → 272px, 375px → 327px, 412px → 364px, 480px 이상 → 432px(계산값). 뷰포트 미디어 쿼리는 쓰지 않는다.
- 모서리: `border-radius: 8px;`(`DESIGN.md` 7절 패널/타일 8px).
- 두 토큰은 `{{PATH:user-ui:index-css}}`의 `:root`에 있다. `.meeting-app`이 `--space-6`을 같은 24px로 다시 선언하므로 회의 화면 안 팝업도 폭이 같다. dialog는 top layer에 그려져도 사용자 정의 속성은 DOM 부모에서 물려받는다.
- 전역 `Dialog`(`{{PATH:common:shared.ui.dialog.dialog-css}}`의 `.custom-dialog`)도 같은 폭 식과 `8px`를 직접 적는다. 전역 토큰은 두지 않았다(D7). 한쪽을 바꾸면 다른 쪽과 `DESIGN.md`, 이 문서와 `dialog` 문서, 주소 검색 문서·`react-daum-postcode` 문서의 폭 수치를 함께 고친다.
- 그 밖의 값: 배경 `--clr-white`, `margin: auto`, 쌓임 순서 `--z-popup-component`, `::backdrop` `#1f1f1f1f`. 패딩·테두리는 Tailwind preflight(`*`의 `padding: 0`·`border: 0 solid`)로 0이고, 패딩은 `PopupBody`가 준다.
- 높이·`overflow`·`max-width`·`max-height`는 지정하지 않아 modal dialog의 브라우저 기본값(`overflow: auto`, 최대 폭·높이 `calc(100% - 6px - 2em)`)을 쓴다. 위 폭 계산값은 기본 최대 폭보다 작아 그대로 그려진다. 가장자리에 닿는 자식(주소 검색 프레임)의 둥근 모서리 밖 잘림도 이 기본 `overflow`에 맡긴다(D9).
- 애니메이션: 열 때 `CustomDialogSlideInFromBottom`, 닫을 때 `CustomDialogSlideOutToBottom`(150ms, 이동 10px·불투명도). `prefers-reduced-motion: reduce`에서 끈다.

## 덮어쓰기 규칙

- 소비처는 dialog의 폭·모서리를 덮지 않고 물려받는다. 소비처 CSS는 dialog 자체 class(`hk-submit-confirm`, `cp-report-popup`, `address-search-popup` 등)를 자손 선택자의 기준이나 범위 토큰 선언에만 쓴다(`{{PATH:user-ui:features.citizen-participation.ui.report.citizen-report-css}}`의 `dialog.custom-popup.cp-report-popup`은 팝업 안에서 쓰는 `--cp-*` 토큰만 다시 선언).
- 유일한 덮어쓰기 선례: 회의 입장 처리 중 전체 화면 오버레이 `.meeting-app dialog.custom-popup.meeting-room__entering-overlay`(`{{PATH:user-ui:features.meeting.ui.room.meeting-room-css}}`, 특정도 0,3,1). `position: fixed; inset: 0; width·height: 100%; max-width·max-height: none; margin·padding·border: 0; overflow: hidden; animation: none`으로 뷰포트 전체를 덮는다. 모서리는 덮지 않아 8px를 물려받고, `::backdrop`이 투명이라 화면 네 모서리 틈으로 dim 없는 아래 화면이 보인다. 사용자가 이를 알고 그대로 두기로 정했다(D6).
- 새 덮어쓰기가 필요하면 `popup.css`(특정도 0,1,1, `.active`·`.closing` 0,2,1)보다 높은 특정도를 쓰고, 폭·모서리를 바꾸는 이유를 그 규칙 주석에 적는다.

## 사용 기준과 예시

- 화면 안 카드형 모달은 이 컴포넌트와 표준 파트로 만든다. 확인 버튼 하나로 닫는 안내는 `~/shared/ui/notice-popup`(`NoticePopup`)을, 버튼 둘인 확인·취소는 파트를 직접 조립한다. 앱 전역 알림·확인(문자열·간단한 본문, Promise 결과)은 `useDialog`(`~/shared/ui/dialog`, `dialog` 문서)를 쓴다.
- 사용처(`<Popup` 직접 렌더 13곳):
  - 해커톤: `{{PATH:user-ui:features.hackathon.ui.SubmitConfirmPopup}}`·`ApplyCompletePopup.tsx`
  - 회의: `{{PATH:user-ui:features.meeting.ui.room.MeetingExitConfirmPopup}}`·`DeviceCheckView.tsx`(입장 오버레이)
  - 회의 예약: `{{PATH:user-ui:features.meeting-reservation.ui.ReserveCompletePopup}}`·`ReservationRestrictedPopup.tsx`·`ReservationCancelConfirmPopup.tsx`·`ReservationCancelCompletePopup.tsx`
  - 시민참여 신고: `{{PATH:user-ui:features.citizen-participation.ui.report.ReportPopup}}`
  - 공용: `{{PATH:user-ui:shared.ui.image-upload.image-upload}}`, `{{PATH:user-ui:shared.ui.notice-popup.notice-popup}}`, `{{PATH:common:shared.ui.reason-prompt.reason-prompt}}`, `{{PATH:user-ui:shared.ui.address-search.address-search-popup}}`

```tsx
// NoticePopup(notice-popup.tsx 발췌): 열림 상태는 호출부가 갖고, 제목 id를 aria-labelledby로 잇는다.
import Popup, { PopupBody, PopupFootnote, PopupHeading, PopupIcon, PopupNotice } from "~/shared/ui/popup";

<Popup open={open} close={close} aria-labelledby={headingId}>
  <PopupBody align="center" tone={tone}>
    <PopupIcon tone={tone}>{icon}</PopupIcon>
    <PopupHeading title={title} titleId={headingId} subtitle={subtitle} />
    {footnote !== undefined && <PopupFootnote>{footnote}</PopupFootnote>}
    <Button className="primary" onClick={() => (onConfirm ?? close)()}>
      {confirmLabel}
    </Button>
  </PopupBody>
</Popup>;
```

## 수정 규칙

- 제어형을 유지한다. 열림 상태를 `Popup`에 두거나 콜백 뒤 스스로 닫지 않는다.
- 폭·모서리는 모든 팝업에 같은 값이다. 크기 variant prop이나 소비처별 폭 조정을 더하지 않는다. 바꿀 때는 위 "크기·모서리 계약"의 함께 고칠 곳을 모두 고친다.
- 뷰포트 미디어 쿼리를 더하지 않고 최대 폭은 `--app-mobile-max`를 참조한다(`DESIGN.md` 4절 앱 셸). 새 색을 만들지 않는다.
- 닫힘은 `completeAfterAnimation`으로 애니메이션 종료를 기다린다. 시간 지연(`setTimeout`)으로 바꾸지 않는다.
- 접근 이름은 소비처가 `aria-labelledby`(표준 파트 `PopupHeading`의 `titleId`)로 준다.
- `.popup-item`·`.popup-button`은 쓰이지 않는 규칙이다. 정리는 별도 작업에서 한다.

## 함께 고칠 테스트

- CSS 값·`custom-popup` class·`popup.css`를 읽거나 단언하는 테스트는 없다(2026-12-11 `*.test.ts(x)` grep 0건). 폭·모서리만 바꾸면 고칠 테스트가 없고, jsdom은 레이아웃을 계산하지 않아 폭·모서리는 테스트로 확인할 수 없다.
- 동작을 바꾸면 소비처 테스트를 함께 본다: `{{PATH:user-ui:shared.ui.notice-popup.notice-popup-test}}`, `{{PATH:user-ui:shared.ui.address-search.address-search-popup-test}}`, `{{PATH:user-ui:shared.ui.reason-prompt.reason-prompt-host-test}}`, `{{PATH:user-ui:features.hackathon.ui.SubmitConfirmPopup-test}}`·`ApplyCompletePopup.test.tsx`, `{{PATH:user-ui:features.meeting.ui.room.DeviceCheckView-test}}`·`MeetingRoomPopups.test.tsx`, `{{PATH:user-ui:features.meeting-reservation.ui.dir}}`의 `*Popup.test.tsx`.
- dialog stub 관례(`notice-popup.test.tsx`): `HTMLElement.prototype.getAnimations`를 `() => []`로, `HTMLDialogElement.prototype.showModal`·`close`를 `Object.defineProperty`로 `open = true`·`false`만 바꾸게 둔다. 닫힌 뒤 시점을 보려면 `close`에서 `dispatchEvent(new Event("close"))`도 보낸다(`address-search-popup.test.tsx`).
- 변경 뒤 `npm run lint`·`npm run test`·`npm run build`를 실행한다.

## 확인 범위

- 확인한 것: 위 경로의 코드와 선언, 13개 사용처의 dialog 폭·모서리 덮어쓰기 여부, CSS를 단언하는 테스트 없음. `2ef9973` 뒤 `7189328`까지 `~/shared/ui/popup`·`~/shared/ui/dialog`·`~/shared/ui/address-search` 폴더 변경 없음.
- 확인하지 않은 것: 실제 화면에서의 폭·모서리(320·375·480px 이상), 좁은 폭에서 소비처 내용의 넘침, 오래된 WebView에서 modal dialog 기본 `overflow`에 의한 모서리 잘림. 이미지 캡처·시각 확인은 하지 않았다(D5).
