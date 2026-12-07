---
name: hook-use-auth
description: {{PROJECT_NAME}}의 인증 기능 슬라이스(src/features/auth) 사용 및 수정 가이드. 로그인·로그아웃, 세션 경계 함수(auth-session), 인증 store, 로그인 영역 이동 판정(auth-redirect), route guard 세션 상태를 다룰 때 사용.
---

# useAuth와 인증 세션

2026-11-23 `sy-main` `572dbaa`(세션 만료 로그인 영역 수정 `df70434` 병합 뒤)에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 대상

- `{{PATH:admin-ui:features.auth.use-auth}}` — 로그인·로그아웃 hook
- `{{PATH:admin-ui:features.auth.model.auth-session}}` — 세션 경계 함수(인증 상태 변경의 단일 진입점)
- `{{PATH:admin-ui:features.auth.model.auth-store}}` — 인증 store(`useAuthStore`)
- `{{PATH:admin-ui:features.auth.model.auth-redirect}}` — 로그인 영역·이동 경로 판정
- `{{PATH:admin-ui:features.auth.use-auth-route-session}}` — route guard용 세션 상태 hook
- `{{PATH:admin-ui:entities.auth.api.dir}}`(`authApi.signIn`, `AccountType`·`accountTypeSchema`), `{{PATH:admin-ui:entities.users.model.user-store}}`
- `{{PATH:common:shared.lib.utils.token-util}}`(`getJwtTokenStatus`), `{{PATH:common:shared.config.constants}}`(저장 키 3개)

`{{PATH:common:shared.lib.hooks.dir}}`가 아니라 **`{{PATH:common:features.auth.dir}}` 아래에 있다.** `app`(router·provider·bootstrap)과 `{{PATH:admin-ui:widgets.app-header.dir}}`, `{{PATH:admin-ui:pages.sign-in.dir}}`이 함께 쓴다.

## 계약

### `useAuth()`

```ts
const { getAuthentication, rmAuthentication } = useAuth();
```

| 함수 | 동작 |
| --- | --- |
| `getAuthentication(loginId, password, area: AuthArea): Promise<SignInResult>` | 로그인. 응답 `accountType`(운영 밖에서 없으면 로그인 화면 영역으로 본다)이 `area`와 같으면 `commitSignInSession`으로 access token과 계정 구분을 저장하고 `{ status: "signed-in" }`. 다른 영역이면 `clearAuthSession` 후 `{ status: "wrong-area", accountType }`. 취소·더 최근 요청이 있으면 `{ status: "canceled" }` |
| `rmAuthentication()` | 로그아웃. `clearAuthSession()`(로컬 정리만, 서버 로그아웃 호출 없음) |

- 실패는 `onError`에서 다시 throw한다. 로그인 화면(`use-sign-in-controller`)이 잡아 표시한다.
- 로그인 요청은 `unauthorizedBehavior: "error"`라 로그인 화면의 401이 재인증 알림을 만들지 않는다.
- refresh 토큰 재발급 hook은 없다. `captureAuthRefresh`·`commitAuthRefresh`(`auth-session.ts`)만 남아 있고 앱 호출처는 없다. `commitAuthRefresh`가 내부에서 부르는 `commitAuthSession`은 같은 사용자의 재발급 저장 경로로, 저장된 계정 구분을 유지하고 세션 경계 listener를 부르지 않는다.

### 세션 경계 함수(`auth-session.ts`)

| 함수 | 쓰는 곳 | 동작 |
| --- | --- | --- |
| `bootstrapAuthSession(options?)` | `{{PATH:admin-ui:app.index}}` | URL `access-token`·`refresh-token`을 저장소로 옮기고(계정 구분은 지운다) 동기화한다 |
| `synchronizeAuthSession(storage?)` | bootstrap, `useAuthRouteSession` effect | access token 만료면 `expireAuthSession`, 토큰 없으면 비로그인 동기화(revision 유지), 토큰은 있는데 계정 구분이 없으면 `clearAuthSession` |
| `commitSignInSession({ accessToken, accountType }, storage?)` | `use-auth` | access token·계정 구분 저장, refresh 토큰 제거, user `null`, listener 호출, 로그인 상태(revision +1, 만료 계정 구분 `null`) |
| `clearAuthSession(storage?)` | 로그아웃, 다른 영역 계정 로그인, 계정 구분 누락 | 토큰·계정 구분·user 제거, listener 호출, 비로그인(revision +1, 만료 계정 구분 `null`) |
| `expireAuthSession(storage?)` | 동기화 만료 분기, `ApiErrorDialogBridge`의 401 재인증 확인 | `clearAuthSession`과 같은 정리 + 마지막 계정 구분을 store `expiredAccountType`에 기록. 값은 정리 전 저장값 → store `accountType` → 기존 `expiredAccountType` 순 |
| `subscribeAuthSessionReset(listener)` | `App.tsx` | 사용자가 바뀌는 경계(로그인·로그아웃·URL token 교체·만료 정리)에서 호출. 이전 사용자의 `/me`·`/me/menus` cache 제거에 쓴다. 같은 사용자의 재발급·동기화에서는 부르지 않는다 |
| `readStoredAccountType`, `readAuthTokens`, `isAccessTokenExpired`, `getAuthSessionState` | guard·테스트 | 읽기 전용 |

### `useAuthStore`(`auth.store.ts`)

| 필드·action | 의미 |
| --- | --- |
| `isAuthenticated`, `accountType` | 로그인 여부와 계정 구분(`SELLER`·`ADMIN`, 비로그인이면 `null`) |
| `expiredAccountType` | 세션 만료로 정리된 직후의 마지막 계정 구분. 처음 방문·로그아웃·계정 구분 누락 정리 뒤에는 `null`. 같은 탭 메모리 값(새로고침·다른 탭에 남지 않음) |
| `revision` | 세션 경계마다 +1. 늦은 응답·동기화 경합 판정에 쓴다 |
| `synchronizeAuthPresence`, `advanceAuthPresence`, `expireAuthPresence` | `auth-session.ts`만 호출한다. `advanceAuthPresence`는 만료 계정 구분을 지우고, `expireAuthPresence(type)`는 비로그인·값 기록·revision +1을 한 번의 `set`으로 한다. `synchronizeAuthPresence`는 만료 계정 구분을 건드리지 않는다 |

### 이동 판정(`auth-redirect.ts`)

- `resolveAuthArea(pathname)`: `/ec`, `/ec/*`, `/seller-login`은 `seller`, 나머지(`/ec-admin/*` 포함)는 `admin`.
- `getLoginPathForPath(pathname, expiredAccountType = null)`: 비로그인 이동 경로. `/`는 `expiredAccountType`이 있으면 그 계정 영역의 로그인, 없으면 `/seller-login`(L-4). 그 밖은 경로 영역의 로그인.
- `getSignOutPath(accountType, pathname)`: 로그아웃 이동. 정리 **전** 계정 구분 기준, 없으면 `getLoginPathForPath(pathname)`.
- `getPostSignInPath(state, area)`: `state.from`이 같은 영역이면 복원, 아니면 영역 첫 화면(관리자 `/`, 판매자 `/ec/dashboard`). 로그인 경로·외부 주소는 복원하지 않는다.

### `useAuthRouteSession()`

```ts
type AuthRouteSession =
  | { readonly isAuthenticated: false; readonly accountType: null; readonly expiredAccountType: AccountType | null }
  | { readonly isAuthenticated: true; readonly accountType: AccountType };
```

- 렌더에서 access token 만료를 확인하면 effect의 정리보다 먼저 비로그인으로 판정하고, `expiredAccountType`에 정리 전 계정 구분(store `accountType` → 저장값 → store `expiredAccountType`)을 담는다. effect가 `synchronizeAuthSession`으로 실제 정리를 한다.
- 사용처: `PrivateRoute`(`getLoginPathForPath(location.pathname, session.expiredAccountType)`), `LoginRoute`·`EcApplyShell`(로그인 변형만 사용).

## 사용 예시

```tsx
// route guard
const session = useAuthRouteSession();
if (!session.isAuthenticated) {
  return <Navigate to={getLoginPathForPath(location.pathname, session.expiredAccountType)} replace state={{ from: location }} />;
}

// 로그아웃(`widgets/app-header/ui/header.tsx`): 정리 전 계정 구분으로 경로를 먼저 정한다
const signOutPath = getSignOutPath(accountType, location.pathname);
rmAuthentication();
navigate(signOutPath);
```

## 사용 기준

- 인증 상태 변경은 `auth-session.ts`의 세션 경계 함수만 한다. 화면·widget에서 localStorage 키나 store action을 직접 부르지 않는다.
- 세션 만료(토큰 만료·401 재인증)는 `expireAuthSession`, 그 밖의 정리(로그아웃·영역 불일치·계정 구분 누락)는 `clearAuthSession`을 쓴다.
- 인증 여부·계정 구분 조회는 `useAuthStore`를 구독하고, route guard는 `useAuthRouteSession`을 쓴다.

## 수정 규칙

- 저장 키는 `constants.ts`가 단일 출처다(`admin-access-token`, `admin-refresh-token`, `admin-account-type`).
- 새 세션 경계를 더하면 `notifyAuthSessionReset` 호출과 revision 증가를 함께 유지한다(이전 사용자 cache 제거).
- `expiredAccountType`은 `/` 판정에만 쓴다. 다른 경로는 경로 영역 규칙을 유지한다(L-4).
- `refresh` 응답의 stale 검사(`commitAuthRefresh`의 revision·refresh token 비교)를 제거하지 않는다.
- `getAuthentication`의 throw 계약을 바꾸면 로그인 화면 오류 처리가 함께 깨진다.

## 함께 고칠 테스트

- `{{PATH:admin-ui:tests.auth-session-test}}` — 세션 경계, 만료 계정 구분 기록·초기화, listener 호출
- `{{PATH:admin-ui:tests.auth-route-guard-test}}` — 영역·이동 판정, `PrivateRoute`·`LoginRoute`, 만료(E1·E2·E3) + `/`
- `{{PATH:admin-ui:tests.auth-login-flow-test}}` — 로그인 흐름
- `{{PATH:admin-ui:tests.dialog-result-test}}` — 401 재인증 알림 확인 callback
