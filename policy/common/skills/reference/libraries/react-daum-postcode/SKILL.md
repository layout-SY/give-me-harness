---
name: reference-ui-library-react-daum-postcode
description: user-ui에서 카카오 우편번호 서비스 React 래퍼 react-daum-postcode(4.x)의 KakaoPostcodeEmbed와 loadPostcode를 공용 어댑터 src/shared/ui/address-search(AddressSearchPopup)로 감싸 공용 Popup 안에 주소 검색 화면을 띄우고 결과·실패를 받을 때 확인할 버전·export·embed props와 기본값·초기화 시점·로더 캐시·완료 데이터·감지 범위 계약.
---

# react-daum-postcode

이 문서의 구현 근거는 user-ui 절에 한정한다. admin-ui `sy-main`(`ec73a2d`, 2026-12-10)에는 `react-daum-postcode`가 선언되어 있지 않다.

## user-ui

### 목적과 확인 범위

EC 구매자 결제 화면에서 우편번호·기본 주소를 외부 주소 검색 결과로 채운다. 스크립트 로더와 전역 타입을 직접 다루지 않으려고 패키지를 쓰고, 새 창 대신 패키지 embed(`KakaoPostcodeEmbed`)를 공용 `Popup` 안에 넣어 화면 안 팝업으로 연다(모바일·앱 WebView에서 새 창 동작이 불확실해 사용자가 정했다). 스크립트 준비·실패 판정은 같은 패키지의 `loadPostcode`로 한다.

2026-12-10 사용자 프로젝트 `sy-main` `e25d6b1`(`a8bb1fc` 병합)을 확인했다. 선언은 `react-daum-postcode ^4.0.0`이고 package-lock.json과 설치본은 **4.0.0**이다(MIT, peer `react >=16.8.0`, 런타임 의존성 없음, `sideEffects` 선언 없음). 설치본 `lib/index.d.ts`·`lib/index.esm.js`(ESM 3,655 bytes)에서 export, embed 기본값·초기화·실패 처리, 로더 캐시를 확인했다. `KakaoPostcodeEmbed.d.ts`·`loadPostcode.d.ts`의 props·`Address` 필드와 공식 가이드(`https://postcode.map.kakao.com/guide`, sample6·oncomplete 반환 인자 표)는 소비자 세션이 확인한 내용이다. 브라우저 실행 확인은 하지 않았다.

- 어댑터: `{{PATH:user-ui:shared.ui.address-search.dir}}`. 공개 import는 `~/shared/ui/address-search`(`AddressSearchPopup`, type `AddressSearchPopupProps`·`AddressSearchResult`)다. 패키지 값 import는 `address-search-popup.tsx`(`KakaoPostcodeEmbed`)와 `use-address-search-popup.ts`(`loadPostcode`)에만 있고, `src`에서 패키지를 언급하는 파일은 이 폴더뿐이다. 컴포넌트 계약·소비처 책임·테스트 mock은 user-ui의 컴포넌트 참고 문서 `component-address-search`에 있다.
- 사용처: `{{PATH:user-ui:features.ec.ui.checkout.EcCheckoutPage}}`(유일).
- 사용하는 API: named `KakaoPostcodeEmbed`, named `loadPostcode`, 타입 `Address`(테스트는 `KakaoPostcodeEmbedProps`도).
- 제외: default export, deprecated `DaumPostcodeEmbed`·`useDaumPostcodePopup`·`Daum*` 타입, 새 창 hook `useKakaoPostcodePopup`. 새 창 방식은 작업 중 embed로 바뀌며 지워져 `sy-main`에 들어간 적이 없다. 다시 쓰려면 브라우저 팝업 차단(공급자가 `alert`만 띄우고 콜백이 없다)과 WebView 제약을 다시 검토하고 사용자 확인을 받는다.

### 공급자 API(4.0.0)

- export: named `KakaoPostcodeEmbed`(default export와 같은 값), `useKakaoPostcodePopup`, `loadPostcode`, 타입 `Address`·`Search`·`State`·`KakaoPostcodeEmbedProps`·`KakaoPostcodePopupParams`. `DaumPostcodeEmbed`·`useDaumPostcodePopup`·`DaumPostcodeEmbedProps`·`DaumPostcodePopupParams`는 deprecated 별칭이다. 3.x 이름(`Daum*`)을 그대로 쓰지 않는다.

#### `KakaoPostcodeEmbed`

- class 컴포넌트다. props(`KakaoPostcodeEmbedProps`)는 공급자 생성자 옵션(`minWidth`, `animation`, `focusInput`, `theme`, `useSuggest` 등)과 `autoClose`, `onComplete?(address: Address)`, `onResize?`, `onClose?(state: 'FORCE_CLOSE' | 'COMPLETE_CLOSE')`, `onSearch?`, `className?`, `style?`, `defaultQuery?`, `errorMessage?`, `scriptUrl?`이다. **`onError` prop은 없다.**
- `defaultProps`: `scriptUrl` = `https://t1.kakaocdn.net/mapjsapi/bundle/postcode/prod/postcode.v2.js`, `autoClose: true`, `errorMessage` = "현재 Kakao 우편번호 서비스를 이용할 수 없습니다. 잠시 후 다시 시도해주세요." 문단.
- 렌더: 래퍼 `div`(`ref`, `className`, 인라인 `style` = `{ width: "100%", height: 400, ...props.style }`). 실패 상태면 래퍼 안에 `errorMessage`를 그린다. `autoClose`가 true이고 선택이 끝났으면 `null`을 렌더해 iframe을 없앤다.
- 초기화: `componentDidMount`에서 인스턴스 필드 `mounted`가 false일 때만 `loadPostcode(scriptUrl).then(initiate).catch(onError)`를 부른다. `initiate`는 `new Postcode({ ...선언되지 않은 나머지 props, oncomplete, onsearch, onresize, onclose, width: "100%", height: "100%" }).embed(wrap, { q: defaultQuery, autoClose })`다. props는 이때 한 번 읽으므로 이후 바뀐 props(`onComplete` 포함)는 공급자에 반영되지 않는다.
- 실패: 내부 `onError`가 `console.error` 뒤 `hasError` 상태로 `errorMessage`를 그린다. 로드 실패·모듈 없음·`initiate` 예외가 모두 여기로 오고 밖으로 알리는 callback은 없다.
- 재사용: 같은 인스턴스는 다시 초기화하지 않고 `componentWillUnmount`도 없다. 다시 검색하려면 unmount 뒤 새로 mount한다.
- StrictMode(패키지 코드 기준): 개발 모드의 mount→unmount→mount 재실행은 같은 인스턴스에서 일어나 `mounted` 필드로 초기화가 한 번이고, 로더 캐시로 스크립트 요청도 한 번이다. 브라우저에서 확인하지는 않았다.

#### `loadPostcode`

- `loadPostcode(url?: string): Promise<PostcodeConstructor>`. 기본 `url`은 위 스크립트 주소다. deprecated가 아니다.
- 모듈 전역 Promise 하나를 캐시한다. 처음 호출 때 `<script id="kakao_postcode_script">`를 `document.body`에 붙이고, `onload`에서 `window.kakao.Postcode`(없으면 `window.daum.Postcode`)로 resolve한다. 모듈이 없으면 `Error("Script is loaded successfully, but cannot find Postcode module. …")`, `onerror`면 script `error` 이벤트(`Event`, `Error`가 아님)로 reject한다.
- 캐시된 Promise는 실패도 그대로 남는다. 한 번 실패하면 새로고침 전까지 다시 요청하지 않고 이후 호출도 바로 거부된다. 두 번째 이후 호출의 `url`은 무시된다. embed와 새 창 hook도 같은 로더를 쓴다.

### 완료 데이터

`Address`의 35개 필드는 모두 필수 문자열이며 값이 없으면 `""`다. 주로 쓰는 필드:

| 필드 | 의미 |
| --- | --- |
| `zonecode` | 5자리 국가기초구역번호(새 우편번호) |
| `userSelectedType` | 사용자가 고른 유형 `'R'`(도로명)·`'J'`(지번) |
| `roadAddress` | 도로명 주소. 지번을 고르고 연관 도로명 "선택 안함"이면 `""` |
| `jibunAddress` | 지번 주소. 도로명을 고르고 연관 지번 "선택 안함"이면 `""` |
| `bname` | 법정동·법정리 이름 |
| `buildingName` | 건물명 |
| `apartment` | 공동주택 여부 `'Y'`·`'N'` |
| `address`·`addressType` | 검색 결과 첫 줄의 주소·유형(사용자 선택과 다를 수 있다) |
| `autoRoadAddress`·`autoJibunAddress` | "선택 안함" 때 첫 매핑 추정값(가이드가 사용자 노출을 권하지 않음) |

참고항목 조합(공식 가이드 sample6): `userSelectedType === 'R'`일 때만, `bname`이 동·로·가로 끝나면(`/[동로가]$/`, 법정리 제외) 넣고, `buildingName`이 있고 `apartment === 'Y'`면 `", "`로 잇는다. 표시할 때 ` (참고항목)`으로 붙인다. 패키지 README 예제는 `address`·`addressType` 기준이며 법정리·비공동주택 건물명도 넣으므로 공식 규칙과 다르다. 어댑터의 `toAddressSearchResult`는 sample6 규칙을 따른다.

### 어댑터의 패키지 사용

```ts
// use-address-search-popup.ts
const [isLoaded, setIsLoaded] = useState(false);
const notifyError = useEffectEvent(() => onError());
useEffect(() => {
  if (!open) return;
  let isActive = true; // 닫힌 뒤(StrictMode 재실행 포함) 늦게 온 결과는 버린다
  loadPostcode().then(
    () => {
      if (isActive) setIsLoaded(true);
    },
    () => {
      if (isActive) notifyError();
    },
  );
  return () => {
    isActive = false;
  };
}, [open]);
return {
  isReady: open && isLoaded,
  handlePostcodeComplete: (address) => onComplete(toAddressSearchResult(address)),
};
```

```tsx
// address-search-popup.tsx(발췌)
const EMBED_STYLE: CSSProperties = { width: "100%", height: "100%" };

<div className="address-search-popup__frame">
  {open && (isReady ? <KakaoPostcodeEmbed onComplete={handlePostcodeComplete} style={EMBED_STYLE} /> : <Loading />)}
</div>;
```

- `loadPostcode()`는 인자 없이(패키지 기본 스크립트 주소) `open`이 true가 될 때마다 부른다. 거부 이유(`Error` 또는 `Event`)는 쓰지 않는다. 어댑터에 스크립트 주소 상수가 없다.
- embed는 스크립트가 준비된 뒤 mount하므로 embed 자신의 `loadPostcode` 호출은 캐시된 성공을 받는다. 넘기는 props는 `onComplete`·`style` 두 개이고 나머지는 패키지·공급자 기본값이다.
- 닫으면 embed를 unmount하고 다음에 열 때 새 인스턴스로 시작한다. 선택 뒤 `autoClose`로 embed가 `null`이 되고, 소비처가 `onComplete`에서 팝업을 닫는다.
- provider·전역 설정·패키지 CSS는 없다. 어댑터 CSS는 컴포넌트가 import한다.

### 잘못 쓰기 쉬운 점

- 기능 코드에서 `react-daum-postcode`를 직접 import하지 않는다(`DESIGN.md` "공유 기본 요소"의 외부 경계). default export·`DaumPostcodeEmbed`를 쓰지 않는다.
- `className`이나 바깥 CSS만으로는 래퍼 인라인 높이 400px을 덮지 못한다. 크기는 `style`로 준다.
- embed에는 `onError` prop이 없다. 실패를 알아야 하면 `loadPostcode`를 먼저 기다린다. `errorMessage`는 표시용이고 실패 알림이 아니다.
- embed를 닫힌 팝업 안에 mount해 두지 않는다(공용 `Popup`은 닫혀도 children을 렌더한다). 한 번 초기화·선택 뒤 `null`이 되어 다시 쓸 수 없고, 스크립트도 화면 진입 때 요청된다.
- embed가 뜬 뒤 바꾼 props는 반영되지 않는다. `onComplete`가 최신 렌더 값에 의존하지 않게 한다.
- `loadPostcode` 실패는 새로고침 전까지 남는다. "다시 시도"로 다시 불러올 수 없다.
- `address`·`addressType`으로 주소를 만들지 않는다(`userSelectedType` 기준, sample6).

### 제약과 검증

- 환경: 4.0.0 `KakaoPostcodeEmbed`는 `defaultProps`·`createRef`를 쓰는 class 컴포넌트다(React 19는 class 컴포넌트의 `defaultProps`를 계속 지원). `KakaoPostcodeEmbed.d.ts`는 전역 `JSX`를 참조하지만 `skipLibCheck: true`라 선언 파일 오류는 넘어가고 JSX 사용부는 `tsc -b`에서 검사된다. 공식 가이드는 커스텀 브라우저·웹뷰 동작을 보장하지 않는다.
- 외부 도메인: `t1.kakaocdn.net`(스크립트), `postcode.map.kakao.com`(embed iframe 검색 화면), `t1.daumcdn.net`. CSP를 도입하면 `script-src`와 `frame-src`에 필요하다(`e25d6b1` 기준 CSP 없음).
- 감지 범위: `loadPostcode` 거부만 어댑터 `onError`로 알린다. 스크립트는 받았지만 iframe 화면이 뜨지 않는 경우(도메인 차단·WebView 제한)와 embed 초기화 예외는 감지하지 못한다. 소비처는 수동 입력 경로를 둔다(EC 결제는 우편번호·기본 주소 입력을 항상 직접 입력할 수 있어 팝업을 닫고 바로 입력한다. `d9206b3`에서 "직접 입력" 보조 버튼을 없앴다).
- ESC: 포커스가 공급자 iframe 안이면 키 이벤트가 부모 문서로 오지 않아 ESC로 닫히지 않을 수 있다. 보이는 닫기 버튼과 배경 클릭으로 닫는다.
- 크기: 공급자 최소 폭(`minWidth`) 기본값은 설치본 타입에 없어 확인하지 못했다. 375px 화면에서 embed 폭 327px(320px 화면 272px)의 가로 스크롤, 모바일 키보드의 검색창 가림, 닫힘 150ms 빈 프레임은 화면 확인 대상이다.
- 운영: 앱 WebView의 외부 iframe 표시, 외부 도메인 접근, 개인정보(검색어 외부 전송)·CSP 확인은 `e25d6b1` 병합 때까지 하지 않았다.
- 테스트: `{{PATH:user-ui:shared.ui.address-search.use-address-search-popup-test}}`는 `vi.mock("react-daum-postcode", () => ({ loadPostcode }))`로 로더를, `{{PATH:user-ui:shared.ui.address-search.address-search-popup-test}}`는 `KakaoPostcodeEmbed`를 props 기록 stub으로 대체한다. `{{PATH:user-ui:shared.ui.address-search.to-address-search-result-test}}`는 sample6 규칙을 검사한다. jsdom은 외부 스크립트·iframe을 실행하지 않으므로 실제 검색 화면 표시·선택·차단 동작은 브라우저에서 확인한다.
- 새 checkout이나 worktree에서는 `npm install`로 lockfile의 4.0.0을 받아야 lint·test·build가 통과한다.
- major 갱신 때 export 이름(`KakaoPostcodeEmbed`·`loadPostcode`), embed props·`defaultProps`(인라인 높이 400px, `autoClose`, `errorMessage`), `onError` prop 유무, 초기화 시점과 props 읽는 시점, 로더 캐시·거부 값, 기본 스크립트 주소, `Address` 필드를 다시 확인한다.

## 중앙 등록

- 세션 초안: user-ui `ec-address-search`(2026-12-07)의 `unknown/ui-library-skills/react-daum-postcode/SKILL.md`.
- 2026-12-10 `sy-main` `e25d6b1` 코드와 설치본 4.0.0에 대조해 등록했다. 초안의 작업 중 검증 기록(worktree 지문·건수)과 tarball·registry 조회 기록은 넣지 않았다. 새 창 hook 상세는 병합되지 않은 구현이라 제외 항목으로만 남겼다.
- 2026-12-14 `sy-main` `7189328`에서 user-ui 작업 `ec-address-direct-input`(`d9206b3`, 직접 입력 보조 버튼 제거)과 `modal-shape`(`2ef9973`, 공용 `Popup` 폭 `calc(min(var(--app-mobile-max), 100%) - 2 * var(--space-6))`)의 갱신 초안을 반영했다. 패키지 사용 방식·어댑터 계약·설치 버전(4.0.0)은 바뀌지 않았다.
