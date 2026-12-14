---
name: component-address-search
description: {{PROJECT_NAME}}의 공용 주소 검색 팝업 AddressSearchPopup(react-daum-postcode KakaoPostcodeEmbed를 공용 Popup 안에 넣은 제어형 컴포넌트) 사용 및 수정 가이드. 열림 상태 소유, 콜백 시점, 닫힌 뒤 포커스(onClosed), 로딩·실패 동작과 감지하지 못하는 실패, 소비처 책임, 테스트 mock 방법을 다룰 때 사용.
---

# 주소 검색 팝업(AddressSearchPopup)

2026-12-10 `sy-main` `e25d6b1`(EC 결제 주소 검색 `a8bb1fc` 병합)에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

2026-12-14 `sy-main` `7189328`에서 결제 화면의 사용 방식(직접 입력 보조 버튼 제거 `d9206b3`)과 팝업 폭(공용 `Popup` 폭 변경 `2ef9973`)을 다시 확인해 고쳤다. 어댑터 코드·공개 계약은 `a8bb1fc` 그대로이고, `2ef9973`은 `address-search.css` 주석의 폭 수치만 바꿨다. 패키지 쪽 계약은 공통 라이브러리 문서 `reference-ui-library-react-daum-postcode`를 함께 본다.

## 대상

- `{{PATH:user-ui:shared.ui.address-search.index}}`: 공개 export
- `{{PATH:user-ui:shared.ui.address-search.address-search-types}}`: 공개 타입 `AddressSearchResult`·`AddressSearchPopupProps`. 공급자 타입 import 없음
- `{{PATH:user-ui:shared.ui.address-search.address-search-popup}}`: 공개 컴포넌트. 패키지 값 import는 named `KakaoPostcodeEmbed` 하나
- `{{PATH:user-ui:shared.ui.address-search.address-search-css}}`: 팝업 범위 스타일. 컴포넌트가 import하므로 소비처는 import하지 않는다
- `{{PATH:user-ui:shared.ui.address-search.use-address-search-popup}}`: 비공개 상태 hook `useAddressSearchPopup`. 패키지 값 import는 `loadPostcode` 하나, 타입 `Address`
- `{{PATH:user-ui:shared.ui.address-search.to-address-search-result}}`: 비공개 변환(공급자 `Address` → `AddressSearchResult`)
- 그대로 재사용하는 공용 자산(수정 없음): `~/shared/ui/popup`(`Popup`, `PopupHeading`), `~/shared/ui/loading`(`Loading`), `~/shared/ui/icon-button/icon-button`(`IconButton`), `~/shared/assets/icons/close.icon`
- 의존: `react-daum-postcode`(선언 `^4.0.0`, lockfile 4.0.0)
- 새 창 방식 hook(`useAddressSearch`, 패키지 `useKakaoPostcodePopup` 래퍼)은 작업 branch에만 있다가 지워져 `sy-main`에 병합된 적이 없다. 남은 참조를 찾거나 되살리지 않는다.

## 공개 import

```ts
import { AddressSearchPopup, type AddressSearchResult } from "~/shared/ui/address-search";
// props 타입이 필요한 곳(테스트 mock 등)
import type { AddressSearchPopupProps } from "~/shared/ui/address-search";
```

- 공개 export는 `AddressSearchPopup`과 타입 `AddressSearchPopupProps`·`AddressSearchResult`뿐이다. `useAddressSearchPopup`·`toAddressSearchResult`는 공개하지 않는다.
- `react-daum-postcode` import, 공급자 타입(`Address`, `KakaoPostcodeEmbedProps` 등), 스크립트 주소는 이 폴더 밖으로 내보내지 않는다(`DESIGN.md` "공유 기본 요소"의 외부 경계).

## props와 동작 계약

제어형이다. 열림 상태는 소비처가 갖고, 어댑터는 어떤 콜백 뒤에도 스스로 닫지 않는다. props는 모두 `readonly`다.

| prop | 타입·필수 | 동작 |
| --- | --- | --- |
| `open` | `boolean`, 필수 | true면 공용 `Popup`이 `showModal()`로 연다. true가 될 때마다 `loadPostcode()`로 공급자 스크립트 준비를 확인하고, 준비 전에는 프레임 안에 공용 `Loading`, 준비되면 `KakaoPostcodeEmbed`를 그린다. false가 되면 프레임 안을 바로 비우고(embed unmount) 공용 `Popup`이 닫힘 애니메이션(150ms, 모션 감소 설정이면 없음) 뒤 `dialog.close()`한다 |
| `onClose` | `() => void`, 필수 | 닫기 버튼·ESC(dialog `keyup`)·배경 클릭으로 선택 없이 닫기를 요청할 때. 이때 `onComplete`·`onError`는 부르지 않는다. 소비처가 `open`을 false로 바꾼다 |
| `onComplete` | `(result: AddressSearchResult) => void`, 필수 | 사용자가 검색 화면에서 주소를 고르면 한 번. 소비처가 `open`을 false로 바꾼다 |
| `onError` | `() => void`, 필수 | `loadPostcode`가 거부되면(스크립트 로드 실패, 받았지만 Postcode 모듈 없음) 그 열림에서 최대 한 번. 닫힌 뒤 늦게 온 실패는 버린다. 소비처가 `open`을 false로 바꾼다. 실패는 패키지 로더에 새로고침 전까지 캐시돼 다시 열 때마다 다시 온다 |
| `onClosed` | `() => void`, 선택 | 닫히는 이유와 상관없이 dialog가 실제로 닫힐 때마다(dialog `close` 이벤트). 팝업 밖 요소로 포커스를 옮기는 시점이다. 열려 있는 동안에는 부르지 않고, 마지막 렌더에서 받은 함수를 부른다 |

`AddressSearchResult`(모든 필드 `readonly`):

| 필드 | 공급자 필드 | 값 |
| --- | --- | --- |
| `zipCode` | `zonecode` | 5자리 국가기초구역번호 |
| `roadAddress` | `roadAddress` | 도로명 주소. 지번을 고르고 연관 도로명에서 "선택 안함"이면 `""` |
| `jibunAddress` | `jibunAddress` | 지번 주소. 도로명을 고르고 연관 지번에서 "선택 안함"이면 `""` |
| `selectedType` | `userSelectedType` | `'R'` → `"road"`, 그 밖 → `"jibun"` |
| `extraAddress` | `bname`·`buildingName`·`apartment` | 도로명을 골랐을 때만 만든다. `bname`이 `/[동로가]$/u`(법정동, 법정리 제외)면 넣고, `apartment === "Y"`이고 `buildingName`이 있으면 넣어 `", "`로 잇는다. 괄호 없음. 지번이거나 해당 값이 없으면 `""`(공급자 공식 안내 sample6 규칙) |

- 공급자 `address`·`addressType`(검색 결과 첫 줄 기준)과 `auto*`("선택 안함" 추정값)는 쓰지 않는다.

화면과 동작 세부:

- DOM: `dialog.custom-popup.address-search-popup[aria-labelledby=<제목 id>]` > `div.address-search-popup__content`(ref) > `div.address-search-popup__header`(`PopupHeading` 제목 "주소 검색" + `IconButton className="ghost" aria-label="주소 검색 닫기"`, 아이콘 `close.icon`, `onClick={onClose}`) + `div.address-search-popup__frame`(로딩 `.loading-component` 또는 embed).
- 접근성: dialog 이름은 제목 "주소 검색"(`useId` 제목 id를 `aria-labelledby`로 연결). 닫기 버튼 접근 이름 "주소 검색 닫기", 44px. 공급자 iframe 안의 접근성은 공급자 소관이다.
- 크기(`address-search.css`): 팝업 폭은 공용 `Popup` 규칙을 따른다(375px 화면에서 327px, 320px 화면에서 272px). 프레임 아래 모서리는 공용 `Popup`의 `border-radius: 8px`와 modal dialog 기본 `overflow`로 잘린다(별도 규칙 없음). 머리 행은 60px(닫기 버튼 44px + 위아래 8px), 제목 시작 여백 20px(`--space-5`). 프레임은 좌우 여백 없이 팝업 폭 전체, 높이 `min(480px, calc(100vh - 8rem))` 뒤 `@supports (height: 100svh)`로 `100svh` 값으로 덮는다. `overflow: hidden`, 위쪽 1px 구분선(`--border`), `position: relative`(공용 `Loading`의 기준). 팝업 자체에는 세로 스크롤이 생기지 않고 스크롤은 검색 화면(iframe) 안에서만 일어나게 한 값이다. `:root` 토큰만 쓴다.
- embed 옵션: `onComplete={handlePostcodeComplete}`와 `style={EMBED_STYLE}`(`{ width: "100%", height: "100%" }`, 패키지 기본 인라인 높이 400px을 덮어 프레임을 채움) 두 개만 넘긴다. `autoClose`(패키지 기본 true)·`scriptUrl`·`defaultQuery`·`theme`·`errorMessage`·`onClose`·`onResize`·`onSearch`는 지정하지 않는다.
- 렌더 시점: 검색 화면은 `open`이고 스크립트가 준비된 동안에만 렌더하고, 닫으면 unmount해 다음에 열 때 새로 시작한다. 그래서 닫힘 애니메이션 150ms 동안 프레임은 비어 보인다.
- 스크립트 요청 시점: 화면 mount 때가 아니라 처음 `open`이 true가 될 때다. 패키지 로더가 모듈 전역 Promise를 캐시하므로 요청은 한 번이고, 같은 컴포넌트 인스턴스는 한 번 준비된 뒤 다음 열림부터 로딩 없이 바로 검색 화면을 그린다.
- 실패 판정(비공개 hook): `open`이 true인 effect(의존성 `[open]`)에서 `loadPostcode().then(성공, 실패)`를 부르고, cleanup에서 지역 `isActive`를 false로 바꿔 닫힌 뒤·StrictMode 재실행 뒤 늦게 온 결과를 버린다. 최신 `onError`는 `useEffectEvent`로 읽는다. `isReady = open && isLoaded`. `then`에 두 handler를 줘 미처리 거부가 없다.
- `onClosed` 구현: 공용 `Popup`은 props 타입이 `HTMLAttributes<HTMLDialogElement>`라 dialog `onClose`를 받지 못하고 내부 ref도 주지 않는다. 그래서 wrapper `div`의 ref에서 `closest("dialog")`로 찾은 dialog에 mount effect(의존성 `[]`)로 `close` 리스너를 달고, 최신 `onClosed`는 `useEffectEvent`로 읽는다.
- 콜백 호출 위치: `onComplete`는 공급자 iframe의 완료 이벤트, `onError`는 Promise 처리, `onClose`는 클릭·키 이벤트, `onClosed`는 dialog `close` 이벤트에서 불린다. 렌더 중에는 부르지 않는다.
- `onComplete` 묶임: `KakaoPostcodeEmbed`는 초기화할 때의 `onComplete` prop을 공급자 생성자에 묶는다. 검색 화면이 뜬 뒤 소비처가 새 `onComplete`로 다시 렌더해도 선택 때는 초기화 때 렌더의 함수가 불린다. 최신값 보정은 하지 않았다.
- 실패 뒤 로딩 표시: 스크립트 로드 실패 뒤 소비처가 `open`을 false로 바꿀 때까지 프레임에는 로딩 표시가 남는다.
- 감지하지 못하는 실패: 스크립트는 받았지만 검색 화면(iframe `postcode.map.kakao.com`)이 뜨지 않는 경우(도메인 차단·WebView 제한), embed 초기화 중 예외(패키지가 `console.error` 뒤 프레임 안에 자체 문구 "현재 Kakao 우편번호 서비스를 이용할 수 없습니다. 잠시 후 다시 시도해주세요."를 그린다). 이때 `onError`가 오지 않는다.
- ESC: 포커스가 공급자 iframe 안이면 키 이벤트가 부모 문서로 오지 않아 ESC로 닫히지 않을 수 있다. 보이는 닫기 버튼과 배경 클릭으로 닫는다(브라우저 확인 전).

## 소비처 책임

- 열림 상태(`useState`)를 갖고 열기 버튼 handler에서 true로, `onComplete`·`onError`·`onClose`에서 false로 바꾼다. `onError`에서 닫지 않으면 로딩 표시가 계속 남는다.
- 팝업을 화면에 한 번 렌더한다. dialog는 top layer라 렌더 위치는 동작과 무관하다(결제 View는 `EcScreen` children 끝, form 밖). 화면이 로딩·조회 실패 상태여도 닫힌 채 렌더해도 된다.
- 팝업 밖 input으로 옮기는 포커스(선택 뒤 상세 주소, 실패 뒤 우편번호)는 `onComplete`·`onError` 안이 아니라 `onClosed`에서 한다. 열린 modal dialog 밖은 inert라 바로 `focus()`하면 실패하고, dialog를 닫을 때 브라우저가 열기 전 포커스("주소 검색" 버튼)로 되돌리기 때문이다. 대상은 `useRef`에 두고 이벤트 handler 안에서만 읽고 쓴다. 선택 없이 닫으면 대상을 두지 않고 브라우저 기본 복귀를 그대로 둔다.
- `onComplete`는 지난 렌더의 값에 의존하지 않게 상태 setter·ref·안정된 함수만 쓴다(위 "`onComplete` 묶임").
- `onError` 처리는 여러 번 불려도 결과가 같게 만든다(캐시된 실패).
- 감지하지 못하는 실패에 대비해 수동 입력 같은 대체 경로를 둔다(EC 결제는 우편번호·기본 주소 입력이 처음부터 편집 가능해 팝업을 닫고 바로 입력한다. 2026-12-10 `d9206b3`에서 "검색 창이 열리지 않나요?" + "직접 입력" 보조 버튼과 안내를 없앴다).
- 결과를 도메인 값으로 바꾸는 규칙(어느 주소를 쓸지, 참고항목 괄호)은 소비처 도메인에 둔다(EC는 `toEcShippingAddress`).
- 타입만 필요한 model·controller는 `import type`으로 가져온다. 값 import가 없으면 그 테스트에서 패키지가 로드되지 않는다.

## 사용 기준과 예시

- 외부 주소 검색 결과로 우편번호·주소를 채울 때 쓴다. 검색 화면은 공용 팝업 안에서 연다(새 창은 쓰지 않는다). 팝업 밖 화면에 직접 embed하거나 다른 열기 방식이 필요하면 계약 확장을 먼저 확인받는다.
- 사용처(컴포넌트 렌더): `{{PATH:user-ui:features.ec.ui.checkout.EcCheckoutPage}}`(유일).
- 타입 사용: `{{PATH:user-ui:features.ec.model.forms}}`(`toEcShippingAddress`), `{{PATH:user-ui:pages.ec.model.useEcCheckoutController}}`(`onAddressSelect`), `{{PATH:user-ui:pages.ec.model.useEcControllers-test}}`. 연결: `{{PATH:user-ui:pages.ec.ui.EcRoutes}}`(`onAddressSelect={controller.onAddressSelect}`).

```tsx
// View(EcCheckoutPage 발췌): 열림 상태·닫힌 뒤 포커스는 View가, 폼 반영은 controller(onAddressSelect)가 맡는다.
import { AddressSearchPopup, type AddressSearchResult } from "~/shared/ui/address-search";

const [isAddressSearchOpen, setIsAddressSearchOpen] = useState(false);
// 팝업이 실제로 닫힌 뒤 포커스할 입력 id. 열린 modal dialog 밖은 포커스할 수 없어 onClosed까지 미룬다.
const focusAfterAddressSearchRef = useRef<string | null>(null);

const handleAddressSearch = () => {
  setIsAddressSearchOpen(true);
};
const handleAddressComplete = (result: AddressSearchResult) => {
  onAddressSelect?.(result);
  focusAfterAddressSearchRef.current = "ec-checkout-address-detail";
  setIsAddressSearchOpen(false);
};
// 검색 서비스를 불러오지 못하면 안내 없이 팝업을 닫고, 닫힌 뒤 우편번호로 포커스해 바로 입력하게 한다. 여러 번 불려도 결과가 같다.
const handleAddressSearchError = () => {
  focusAfterAddressSearchRef.current = "ec-checkout-zip";
  setIsAddressSearchOpen(false);
};
// 선택 없이 닫으면 대상이 없어 브라우저가 "주소 검색" 버튼으로 되돌린 포커스를 그대로 둔다.
const handleAddressSearchClosed = () => {
  const targetId = focusAfterAddressSearchRef.current;
  focusAfterAddressSearchRef.current = null;
  if (targetId !== null) document.getElementById(targetId)?.focus();
};

// 화면 끝(form 밖)에 한 번 렌더한다.
<AddressSearchPopup
  open={isAddressSearchOpen}
  onClose={() => setIsAddressSearchOpen(false)}
  onComplete={handleAddressComplete}
  onError={handleAddressSearchError}
  onClosed={handleAddressSearchClosed}
/>;
```

```ts
// controller: 결과를 폼 값으로 옮기고 상세 주소를 비운다.
const onAddressSelect = (result: AddressSearchResult) => {
  const { zipCode, address } = toEcShippingAddress(result);
  setShippingValue("zipCode", zipCode);
  setShippingValue("address", address);
  setShippingValue("addressDetail", "");
};
```

## 수정 규칙

- 기능·페이지 코드는 `react-daum-postcode`를 직접 import하지 않고 이 어댑터를 쓴다. 폴더 안에서도 패키지 값 import는 `address-search-popup.tsx`(`KakaoPostcodeEmbed`)와 `use-address-search-popup.ts`(`loadPostcode`) 두 곳뿐이다. default export, deprecated `DaumPostcodeEmbed`·`useDaumPostcodePopup`, 새 창 hook `useKakaoPostcodePopup`은 쓰지 않는다.
- 공개 계약(이름·props·콜백 시점·`AddressSearchResult` 필드)을 바꾸면 위 사용처와 그 테스트, `DESIGN.md`("공유 기본 요소"의 외부 경계, "EC 구매자 화면용 공용 요소" 표의 주소 검색 행, 결제 화면 주소 입력 항목), 이 문서와 라이브러리 문서를 함께 고친다.
- 공급자 타입을 공개 타입에 드러내지 않는다.
- 제어형을 유지한다. 열림 상태를 어댑터에 두거나 콜백 뒤 스스로 닫지 않는다(공용 `Popup`·`ReasonPrompt`·`NoticePopup`과 같은 관례).
- embed 옵션은 `onComplete`·`style` 두 개다. 옵션을 더하거나 바꾸려면 사용자 확인을 받고 `address-search-popup.test.tsx`의 props 키 기대값(`["onComplete", "style"]`)을 함께 고친다. `className`이나 CSS만으로는 패키지 인라인 높이 400px을 덮지 못하므로 `style`의 크기를 지우지 않는다.
- embed는 `open && isReady`일 때만 렌더한다. 닫힌 동안 mount해 두지 않는다(공용 `Popup`은 닫혀도 children을 렌더하고, 패키지 embed는 mount 때 한 번만 초기화하며 선택 뒤 `null`을 렌더해 다시 쓸 수 없다).
- 실패 판정의 `isActive` guard는 effect 실행마다 새로 만든다. hook 범위로 올리면 실패 뒤 다시 열 때의 `onError`가 막히거나 닫힌 뒤 실패가 새어 나간다. effect 의존성은 `[open]`만 두고 최신 콜백은 `useEffectEvent`로 읽는다. React Compiler를 쓰므로 `useCallback`·`useMemo`를 더하지 않는다.
- `isReady`는 `open`과 함께 판정한다(닫힌 동안 준비 상태가 남지 않게).
- `onClosed`는 dialog `close` 이벤트 구독으로 만든다. 시간 지연(`setTimeout`)으로 바꾸지 않는다(애니메이션 시간·모션 감소 설정에 따라 깨진다). 공용 `Popup`이 dialog `onClose`를 넘기도록 바뀌면 그때 구독 방식을 바꿀 수 있다(공용 자산 수정은 별도 작업).
- 공용 `Popup`·`Loading`·`IconButton`·`close.icon`은 그대로 재사용한다. 이 어댑터를 위해 고치지 않는다.
- CSS는 뷰포트 미디어 쿼리·새 색을 쓰지 않는다. 높이는 `vh` 기본 뒤 `@supports (height: 100svh)`로 덮는다. 프레임 높이에서 빼는 값(8rem)은 머리 행 60px과 modal dialog 기본 최대 높이의 바깥 여백을 전제로 하므로 머리 행을 바꾸면 함께 맞춘다. 닫기 버튼 크기 선택자는 HeroUI 클래스 `.button` 기준이다.
- 참고항목 규칙은 공급자 공식 안내 sample6을 따른다. 패키지 README 예제 규칙(`address`·`addressType` 기준, 법정리·비공동주택 건물명 포함)으로 바꾸지 않는다.

## 함께 고칠 테스트

- `{{PATH:user-ui:shared.ui.address-search.use-address-search-popup-test}}`(jsdom 8건): 패키지 로더를 대체한다.

  ```ts
  const loadPostcode = vi.hoisted(() => vi.fn<(url?: string) => Promise<unknown>>());
  vi.mock("react-daum-postcode", () => ({ loadPostcode }));
  ```

  기본은 `beforeEach`의 `mockResolvedValue(undefined)`이고, 사례별로 직접 만든 지연 Promise를 `mockReturnValueOnce`로 넘겨 resolve·reject 시점을 정한다(`tsconfig` lib가 ES2023이라 `Promise.withResolvers` 대신). 하네스 컴포넌트(`createElement`, `createRoot`+`act`, 필요하면 `StrictMode`로 감쌈)에서 hook을 부른다. 사례: 닫힘 → 로더 미호출·`isReady` false / 열기 → 인자 없이 1회, resolve 뒤 `isReady` true, 닫으면 false / 거부 → `onError` 1회·미처리 거부 없음 / 닫힌 뒤 거부 → 0회 / 실패 뒤 닫았다 다시 열기 → 로더 2회·`onError` 2회 / 열린 채 새 `onError`로 재렌더 → 재호출 없음·최신 `onError`만 1회 / StrictMode → 1회 / `handlePostcodeComplete(도로명+참고항목)` → 변환 결과로 `onComplete` 1회.
- `{{PATH:user-ui:shared.ui.address-search.address-search-popup-test}}`(jsdom 6건): 패키지 embed와 비공개 hook을 대체한다.

  ```ts
  const postcode = vi.hoisted(() => {
    const handlePostcodeComplete = vi.fn<(address: Address) => void>();
    return {
      handlePostcodeComplete,
      KakaoPostcodeEmbed: vi.fn<(props: KakaoPostcodeEmbedProps) => null>(() => null),
      useAddressSearchPopup: vi.fn<typeof useAddressSearchPopup>(() => ({ isReady: false, handlePostcodeComplete })),
    };
  });
  vi.mock("react-daum-postcode", () => ({ KakaoPostcodeEmbed: postcode.KakaoPostcodeEmbed }));
  vi.mock("./use-address-search-popup", () => ({ useAddressSearchPopup: postcode.useAddressSearchPopup }));
  ```

  dialog stub은 `notice-popup.test.tsx` 관례(`HTMLElement.prototype.getAnimations` → `[]`, `showModal` → `open = true`)에 더해 `close`가 `open = false` 뒤 `dispatchEvent(new Event("close"))`를 보내게 해 `open` false → 공용 `Popup` 닫힘 → `onClosed` 흐름을 확인한다. 준비 상태는 `useAddressSearchPopup.mockImplementation(({ open }) => ({ isReady: open, … }))`로 흉내 낸다. 사례: dialog 열림·이름 "주소 검색"(`h2` id 연결) / 닫기 버튼 → `onClose`만 / 준비 전 로딩 표시·embed 없음·hook 인자 `{ open, onComplete, onError }` / 준비 뒤 embed 1회, `onComplete === handlePostcodeComplete`, `style` `width`·`height` `"100%"`, props 키 두 개 / 닫혀 있으면 로딩·embed 없음, 열었다 닫으면 embed를 다시 그리지 않음 / dialog가 닫히면 마지막 `onClosed` 1회, 열린 동안 0회.
- `{{PATH:user-ui:shared.ui.address-search.to-address-search-result-test}}`(node 8건): 도로명+법정동, 도로명+공동주택, 법정리·비공동주택 제외, 건물명만, 지번, `roadAddress`·`jibunAddress` 빈 값, `address`·`addressType` 무시. `Address`는 35개 필드가 모두 필수라 fixture에 전부 채운다.
- 소비 화면 테스트 `{{PATH:user-ui:features.ec.ui.checkout.EcCheckoutPage-test}}`(jsdom 7건)는 어댑터 모듈을 대체한다.

  ```ts
  const addressSearch = vi.hoisted(() => ({
    AddressSearchPopup: vi.fn<(props: AddressSearchPopupProps) => null>(() => null),
  }));
  vi.mock("~/shared/ui/address-search", () => ({ AddressSearchPopup: addressSearch.AddressSearchPopup }));
  ```

  `addressSearch.AddressSearchPopup.mock.lastCall?.[0]`로 마지막 렌더의 props를 읽고 `act` 안에서 `onComplete`·`onError`·`onClose`·`onClosed`를 직접 부른다(stub이라 dialog가 없으므로 포커스 확인은 `onClosed`를 불러야 한다). `restoreMocks: true`는 `vi.fn()` 호출 기록을 지우지 않으므로 `afterEach`에서 `mockReset()`한다.
- controller·폼 테스트(`{{PATH:user-ui:pages.ec.model.useEcControllers-test}}`)는 `import type`과 일반 객체 fixture만 쓴다(패키지 미로드).
- 어댑터를 바꾸면 위 다섯 파일과 `npm run lint`·`npm run test`·`npm run build`를 함께 실행한다. `react-daum-postcode`를 처음 받는 checkout에서는 `npm install`이 먼저 필요하다.
- jsdom은 외부 스크립트·iframe·dialog의 inert·포커스 복귀·`close` 이벤트 시점을 실행하지 않는다. 실제 검색 화면 표시와 선택, 닫힌 뒤 포커스, 375×667·480px 폭의 가로 스크롤·이중 세로 스크롤, 모바일 키보드 가림, iframe 안 ESC, 닫힘 150ms 빈 프레임, 스크립트·iframe 도메인 차단 때 동작은 브라우저에서 확인한다. `e25d6b1` 병합 때까지 이 확인은 하지 않았다.
