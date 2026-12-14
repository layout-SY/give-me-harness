---
name: component-dialog
description: {{PROJECT_NAME}}의 전역 알림·확인 대화 상자 Dialog(.custom-dialog)와 useDialog hook 사용 및 수정 가이드. 앱에 한 번 렌더하는 위치, alert·confirm 인자·기본값·반환, 버튼 라벨, ESC 동작, 크기·모서리 계약(공용 Popup과 같은 폭, 모서리 8px), 테스트 stub 관례를 다룰 때 사용.
---

# 전역 대화 상자(Dialog, useDialog)

2026-12-14 `sy-main` `7189328`(팝업·대화 상자 모서리·폭 변경 `2ef9973` 포함)에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다. 공통 `reference/custom-hooks`의 `useDialog` 행은 admin-ui 계약이므로 user-ui에는 이 문서를 쓴다. 화면 측정·시각 확인은 하지 않았다.

## 대상

- `{{PATH:common:shared.ui.dialog.index}}`: 공개 export. `dialog.css` → `dialog.custom.css` 순서로 CSS를 import한다.
- `{{PATH:common:shared.ui.dialog.dialog}}`: `Dialog` 컴포넌트(props 없음).
- `{{PATH:common:shared.ui.dialog.hook}}`: `useDialog`.
- `{{PATH:common:shared.ui.dialog.dialog-store}}`: zustand store `useDialogStore`, 타입 `AlertProps`·`ConfirmProps`, 상수 `DIALOG_TYPES`. `index.ts`로 공개하지 않는다.
- `{{PATH:common:shared.ui.dialog.dialog-css}}`: `.custom-dialog`의 폭·모서리·크기·배치·애니메이션, `::backdrop`, `.header`·`.content`·`.footer`.
- `{{PATH:common:shared.ui.dialog.dialog-custom-css}}`: 배경 `--clr-white`만.
- 의존: `~/shared/ui/button/button`(공용 `Button`), `~/shared/lib/utils/complete-after-animation`.

## 공개 import

```ts
import { Dialog, useDialog } from "~/shared/ui/dialog";
```

- 예외: `{{PATH:user-ui:app.providers.ApiErrorDialogBridge}}`는 열림 상태·본문을 읽으려고 `~/shared/ui/dialog/dialog.store`의 `useDialogStore`와 `~/shared/ui/dialog/hook`을 직접 import한다. 기능 코드는 `useDialog`만 쓴다.

## 렌더 위치

- `{{PATH:user-ui:App}}`에서 `<Dialog />`를 한 번 렌더한다(`ApiErrorDialogBridge` 뒤). 기능 화면에서 다시 렌더하지 않는다.
- 열려 있지 않고 닫히는 중도 아니면 `null`을 렌더한다.

## useDialog 계약

`useDialog()`는 `{ alert, confirm }`을 돌려준다(`useMemo`로 안정된 객체).

| 함수 | 인자 | 반환·동작 |
| --- | --- | --- |
| `alert` | `AlertProps { header?: string; content: ReactNode; callback?: () => void }` | `void`. `header`가 없으면 `"Alert"`. 확인 버튼 하나("확인")를 그린다. 닫힐 때(확인·ESC) `callback`을 부른다 |
| `confirm` | `ConfirmProps { header?: string; content: ReactNode; confirmLabel?: string; cancelLabel?: string }` | `Promise<boolean>`. `header`가 없으면 `"Confirm"`. 취소 버튼(`cancelLabel`, 기본 "취소", class `cancel`) → `false`, 확인 버튼(`confirmLabel`, 기본 "확인") → `true`, ESC → `false` |

- 한 번에 하나만 보인다. 열린 채 다시 부르면 payload를 바꾸고 dialog를 닫았다가 다시 연다.
- 접근 이름은 `aria-label={header || "알림"}`이다. 기본 header("Alert"/"Confirm")를 쓰면 그 영문이 접근 이름이 되므로 사용자에게 보일 제목을 넘긴다.
- ESC는 열려 있는 동안 `window`의 `keyup`에서 처리한다. 브라우저 기본 `cancel`은 막는다. 배경 클릭으로는 닫히지 않는다.
- 닫힘: store `isOpen`을 false로 바꾸고 `closing` class를 붙여 `CustomDialogSlideOutToBottom`이 끝난 뒤 `dialog.close()`한다. 닫힌 뒤 payload를 비운다(같은 commit에서 앞선 형제가 먼저 연 alert는 지우지 않는다).

## 크기·모서리 계약

user-ui 작업 `modal-shape`(2026-12-11, 사용자 결정 D1·D2·D7)에서 정했다. `DESIGN.md` 5절 "팝업·대화 상자"와 같다.

- 폭: `width: calc(min(var(--app-mobile-max), 100%) - 2 * var(--space-6));`. 공용 `Popup`(`dialog.custom-popup`)과 같은 식이다. 화면 폭 320px → 272px, 375px → 327px, 412px → 364px, 480px 이상 → 432px(계산값). 이전의 410px 고정 상한은 없앴다. 뷰포트 미디어 쿼리는 쓰지 않는다.
- 모서리: `border-radius: 8px;`(`DESIGN.md` 7절 패널/타일 8px).
- 그대로인 값: `padding: 2rem`(본문 폭은 320px 208px, 375px 263px, 480px 이상 368px), `min-height: 200px`, `max-height: 80vh`, `margin: auto`, 세로 flex(`align-items: center`, `gap: 1rem`), `scrollbar-width: thin`, 쌓임 순서 `var(--z-dialog-component, 9000)`, `::backdrop` `rgba(0, 0, 0, 0.4)`, 배경 `--clr-white`(`dialog.custom.css`). `overflow`는 modal dialog 기본값(`auto`)이다.
- footer는 오른쪽 정렬 flex(`gap: 1rem`). 버튼은 공용 `Button`(HeroUI, `fullWidth` 기본 true)이다.
- 애니메이션은 `Popup`과 같은 이름·값(150ms)이고 `prefers-reduced-motion: reduce`에서 끈다.
- 폭 식과 `8px`는 `{{PATH:common:shared.ui.popup.popup-css}}`에도 같은 값으로 직접 적는다(전역 토큰 없음, D7). 한쪽을 바꾸면 다른 쪽과 `DESIGN.md`, 이 문서와 `popup` 문서를 함께 고친다.

## 사용 기준과 예시

- 요청 결과 알림, 되돌릴 수 없는 동작 전 확인처럼 문자열·간단한 본문과 boolean 결과면 충분한 경우에 쓴다. 화면 고유 구성(아이콘·안내 박스·여러 입력)이 필요하면 공용 `Popup`과 표준 파트로 만든다(`popup` 문서).
- 호출처(`useDialog()`, 19곳):
  - 앱: `{{PATH:user-ui:app.providers.ApiErrorDialogBridge}}`
  - 인증: `{{PATH:user-ui:features.auth.hook.useAppLogout}}`, `{{PATH:user-ui:features.auth.testing.SignUpTestPage}}`
  - 해커톤: `{{PATH:user-ui:features.hackathon.hook.useHackathonApplyController}}`·`useHackathonSubmitController.ts`·`useMySubmissionController.ts`
  - 회의 예약: `{{PATH:user-ui:features.meeting-reservation.hook.useMeetingReservation}}`·`useMeetingReservationMutation.ts`
  - 회원 탈퇴: `{{PATH:user-ui:features.withdraw.hook.useWithdrawController}}`
  - 시민참여: `{{PATH:user-ui:features.citizen-participation.hook.useCitizenReport}}`·`useCitizenCommentActions.ts`·`useNoticeCommentActions.ts`·`useDiscussionParticipation.ts`, `{{PATH:user-ui:pages.citizen-participation.model.useDiscussionDetailController}}`·`useSurveyDetailController.ts`
  - EC: `{{PATH:user-ui:pages.ec.model.useEcSupportControllers}}`·`useEcProductController.ts`·`useEcMarketController.ts`
  - 공용: `{{PATH:user-ui:shared.ui.image-upload.image-upload}}`
- 라벨 지정 예: `useMySubmissionController.ts`, `useCitizenCommentActions.ts`, `useSurveyDetailController.ts`.

```ts
// useMySubmissionController.ts의 payload 상수(발췌)
export const HACKATHON_CANCEL_CONFIRM = {
  header: "참가 신청을 취소할까요?",
  content: "제출한 IDEA도 함께 삭제됩니다.",
  cancelLabel: "닫기",
  confirmLabel: "신청 취소",
} as const;
export const HACKATHON_CANCELED_ALERT = { header: "안내", content: "참가 신청이 취소되었습니다." } as const;

// 호출 형태
const dialog = useDialog();
const confirmed = await dialog.confirm(HACKATHON_CANCEL_CONFIRM);
if (!confirmed) return;
dialog.alert(HACKATHON_CANCELED_ALERT);
```

- 위 "호출 형태"는 계약을 보이는 예시다. 실제 controller의 호출 순서·오류 처리는 해당 파일을 본다.

## 수정 규칙

- 공개 계약(`useDialog` 반환, `AlertProps`·`ConfirmProps` 필드, 기본 라벨·header, ESC 결과 `false`)을 바꾸면 위 호출처와 그 테스트를 함께 고친다.
- 폭·모서리는 공용 `Popup`과 같은 값을 유지한다. `Dialog`만 다른 폭을 두지 않는다(D2). 바꿀 때는 위 "크기·모서리 계약"의 함께 고칠 곳을 모두 고친다.
- 뷰포트 미디어 쿼리를 더하지 않고 최대 폭은 `--app-mobile-max`를 참조한다. 새 색을 만들지 않는다.
- 닫힘은 `completeAfterAnimation`으로 애니메이션 종료를 기다린다. 시간 지연으로 바꾸지 않는다.
- 좁은 폭에서 confirm 버튼 두 개가 한 줄에 들어가야 한다. 320px 화면에서 버튼 하나의 글자 영역은 약 64px(본문 208px, 버튼 좌우 16px, `nowrap`)이라 라벨은 짧게 둔다(가장 긴 기존 라벨 "신청 취소", 정적 추정).

## 함께 고칠 테스트

- CSS 값·`custom-dialog` class·`dialog.css`를 읽거나 단언하는 테스트는 없다(2026-12-11 `*.test.ts(x)` grep 0건). 폭·모서리만 바꾸면 고칠 테스트가 없다.
- 동작 테스트: `{{PATH:user-ui:shared.ui.dialog.dialog-test}}`(4건: 같은 commit 앞선 형제의 alert 유지, confirm 기본 라벨 순서, 지정 라벨과 취소 false, 라벨 지정 confirm의 ESC false), `{{PATH:user-ui:app.providers.ApiErrorDialogBridge-test}}`, 호출처 hook·라우트 테스트.
- dialog stub 관례(`dialog.test.tsx`): `beforeAll`에서 `HTMLElement.prototype.getAnimations`를 `() => []`로 두고 `HTMLDialogElement.prototype.showModal`·`close`에 `open = true`·`false`만 바꾸는 함수를 직접 대입한다.
- 변경 뒤 `npm run lint`·`npm run test`·`npm run build`를 실행한다.

## 확인 범위

- 확인한 것: 위 경로의 코드와 선언, 호출처 목록, CSS를 단언하는 테스트 없음.
- 확인하지 않은 것: 실제 화면에서의 폭·모서리, 320px에서 confirm 버튼 두 개의 줄바꿈, 긴 본문 스크롤. 이미지 캡처·시각 확인은 하지 않았다(D5).
