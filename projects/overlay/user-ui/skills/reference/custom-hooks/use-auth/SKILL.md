---
name: hook-use-auth
description: {{PROJECT_NAME}}의 인증 세션(src/features/auth의 authSession)과 인증 hook(useSignInMutation·useAuthTokenPresence·useAppLogout) 사용 및 수정 가이드. access-token·refresh-token·public-id의 저장·갱신·URL 동기화, 로그인 여부 구독, 로그아웃을 다룰 때 사용.
---

# 인증 세션 `authSession`과 인증 hook

2026-12-15 user-ui `sy-main` `bedf450`에서 확인했다(refresh token 교체 `f9a154e`, `92ec6be`에서 병합). 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

같은 이름의 admin-ui 문서와는 저장 키·세션 함수·hook이 모두 다르다(user-ui에는 `useAuth` hook과 인증 store가 없다). admin-ui 문서를 이 프로젝트에 적용하지 않는다.

## 대상

- `{{PATH:user-ui:features.auth.model.authSession}}`: 세션 저장·갱신·URL 동기화의 단일 모듈
- `{{PATH:user-ui:features.auth.hook.useSignInMutation}}`: 로그인 mutation
- `{{PATH:user-ui:features.auth.hook.useAuthTokenPresence}}`: 토큰 보유 여부 구독
- `{{PATH:user-ui:features.auth.hook.useAppLogout}}`: 공통 상단 바 로그아웃 controller
- `{{PATH:user-ui:features.auth.model.logoutTasks}}`(로그아웃 전 정리 작업), `{{PATH:user-ui:features.auth.model.appDeepLink}}`(`oasisapp://login`·`oasisapp://logout`)
- `{{PATH:common:shared.config.constants}}`의 `ACCESS_TOKEN_STORAGE_KEY`(`"access-token"`)

`{{PATH:common:features.auth.dir}}`에 `index.ts`가 없다. 모듈 파일을 직접 import한다(`~/features/auth/model/authSession`, `~/features/auth/hook/useAppLogout` 등).

## `authSession` 계약

| 이름 | 계약 |
| --- | --- |
| `REFRESH_TOKEN_STORAGE_KEY`(`"refresh-token"`), `PUBLIC_ID_STORAGE_KEY`(`"public-id"`), `ACCESS_TOKEN_EXPIRES_AT_STORAGE_KEY`(`"access-token-expires-at"`) | `localStorage` 키. `access-token`·`refresh-token`·`public-id`는 URL 쿼리 키와 이름이 같다 |
| `persistAuthSession(tokens: PersistableAuthTokens): void` | 새 세션 저장(`access-token`과 JWT `exp`로 만든 만료 시각, `refresh-token`, `public-id`). `publicId`가 없으면 기존 `public-id`를 지운다. revision을 발행한다 |
| `clearAuthSession(): void` | 네 키 삭제, 갱신 타이머 취소, revision 발행 |
| `getStoredAccessToken()`, `getStoredRefreshToken()`, `getStoredPublicId()` | 앞뒤 공백을 지운 저장값, 없거나 비면 `undefined` |
| `hasAuthTokenPresence(): boolean` | `access-token` 또는 `refresh-token`이 있으면 `true`. 만료 여부는 보지 않는다 |
| `getAuthSessionSnapshot(now)` | 만료 전 `access-token`이 있으면 `authenticated`, 아니면 `unauthenticated` |
| `bootstrapAuthTokensFromLocation()` | 첫 로드에서 URL 세 키를 저장소에 반영한다(URL은 바꾸지 않는다). `access-token` 없이 `refresh-token`만 오면 저장 토큰이 하나도 없을 때만 저장한다 |
| `applyAccessTokenFromSearch(search): boolean` | URL 세 키를 세트로 적용하고 저장 세션이 바뀌면 `true`. 저장 `access-token`이 있으면 URL 값을 모두 무시하고, 한 번 보거나 무시한 URL 토큰은 다시 적용하지 않는다. 만료된 URL `access-token`은 `refresh-token`이 함께 올 때만 저장한다 |
| `readAccessTokenFromSearch(search)` | URL의 `access-token` 값 |
| `withStoredAuthSessionParameters(search)`, `removeAuthSessionParameters(search)` | 이동할 위치의 쿼리에 세션 세 키를 저장값으로 맞추거나 모두 뺀다. 바뀔 것이 없으면 입력 문자열을 그대로 돌려준다 |
| `getAuthSessionRevisionSnapshot()`, `subscribeAuthSessionRevision(listener)` | 세션 변경 구독(`useSyncExternalStore`용). 저장·삭제·갱신마다 revision이 오른다 |
| `scheduleAuthSessionRefresh()` | 만료 30초 전 갱신을 예약한다. `refresh-token`만 있거나 `access-token`이 만료면 즉시 갱신, 만료 시각을 모르면 예약하지 않는다 |
| `startAuthSessionRefresh(): Promise<void>` | 첫 로드용. 즉시 갱신이 필요하면 갱신을 기다린 뒤(최대 5초) resolve하고, 아니면 예약만 한다 |

- 앱 코드의 호출처가 없는 export: `getAuthSessionSnapshot`, `readAccessTokenFromSearch`, `getStoredPublicId`(테스트만 쓴다).

### 갱신 동작

- `POST /auth/refresh`의 refresh token은 1회용이다. 갱신에 성공하면 `access-token`·만료 시각과 함께 **응답의 새 `refresh-token`으로 교체 저장**한다. `public-id`는 응답에 없어 그대로 둔다. 저장 뒤 revision을 발행하고 다음 갱신을 예약한다.
- revision 발행으로 `{{PATH:user-ui:app.providers.accessTokenHistory}}`가 현재 URL의 세션 키도 새 값으로 맞춘다.
- 갱신 도중 세션이 바뀌면(revision 또는 저장 `refresh-token`이 시작 때와 다르면) 응답을 버리고 아무것도 저장하지 않는다.
- 같은 탭에서 같은 revision·토큰의 중복 갱신은 진행 중인 요청 하나로 합친다. 갱신을 시작한 뒤 30초 안에는 다시 갱신하지 않는다.
- 실패: 401은 재인증 흐름(`unauthorizedBehavior: "reauthenticate"`)으로 넘기고 세션은 재인증 처리 쪽이 지운다. 그 밖의 서버 오류·계약 오류·전송 오류·취소는 세션을 지우고 오류 팝업을 띄운다.
- 다른 탭·3D 클라이언트가 옛 토큰으로 갱신하는 경우의 보호는 없다. 명세상 이미 쓴 refresh token을 다시 보내면 그 계정의 refresh token이 모두 폐기되어 재로그인이 필요해질 수 있다(사용자 확정, 보호 로직은 별도 작업).

## 인증 hook

| hook | 계약 | 사용처 |
| --- | --- | --- |
| `useSignInMutation({ onAuthenticated })` | `POST /auth/login` mutation(`meta`: modal 표시, 401은 재인증이 아니라 오류). 성공하면 `persistAuthSession` → `scheduleAuthSessionRefresh` → `onAuthenticated(tokens)` | `{{PATH:user-ui:features.auth.testing.LoginTestPage}}` |
| `useAuthTokenPresence(): boolean` | `useSyncExternalStore(subscribeAuthSessionRevision, hasAuthTokenPresence)`. 서버 snapshot은 `false` | 시민참여 상세 route·controller. 다시 셀 때: `git grep -l "useAuthTokenPresence" -- src` |
| `useAppLogout(): { logout, isLoggingOut }` | `logout()`은 확인 팝업 → 등록된 로그아웃 작업 실행(최대 5초) → `POST /auth/logout`(최대 5초) → 결과와 무관하게 `clearAuthSession`·query 캐시 삭제 → `oasisapp://logout` 이동. 진행 중 재호출은 무시한다 | `{{PATH:user-ui:app.layout.UserAppShell}}` |

- 로그아웃 API는 저장 refresh token이 없으면 부르지 않는다. 저장 access token으로 보낸 요청이 401이면 세션에 저장하지 않고 갱신을 한 번 받아 `refreshed.refreshToken`으로 한 번 더 부른다. API 실패는 팝업 없이 무시한다.
- 확인 뒤부터 세션 삭제까지 `setLogoutInProgress(true)`라서, 그 사이 온 재인증 이벤트는 `{{PATH:user-ui:app.providers.ApiErrorDialogBridge}}`가 세션을 지우지 않고 팝업 없이 넘긴다.
- 화면이 로그아웃 전에 마칠 작업(예: 통화 중 중도퇴실)은 `registerLogoutTask(task)`로 등록하고 해제 함수로 정리한다(회의 입장 route가 쓴다).

## 세션 모듈의 사용처

| 위치 | 쓰는 것 |
| --- | --- |
| `{{PATH:user-ui:main}}` | `bootstrapAuthTokensFromLocation()` 뒤 mock 시작 → `startAuthSessionRefresh` → 렌더 |
| `{{PATH:user-ui:app.providers.accessTokenHistory}}` | 모든 앱 내 이동에서 `applyAccessTokenFromSearch`(바뀌면 `scheduleAuthSessionRefresh`), `withStoredAuthSessionParameters`로 다음 위치에 세션 키 전파, revision 구독으로 현재 URL 동기화 |
| `{{PATH:user-ui:app.providers.AuthRouteBoundary}}` | revision 구독과 `hasAuthTokenPresence`로 보호 화면·`/login` 이동 판정 |
| `{{PATH:user-ui:app.providers.ApiErrorDialogBridge}}` | 재인증 이벤트에서 `clearAuthSession`, 복귀 위치에서 `removeAuthSessionParameters` |
| `{{PATH:user-ui:features.withdraw.hook.useWithdrawController}}` | 탈퇴 성공 뒤 `clearAuthSession` |
| 인증 hook 3개 | 위 표. feature 안이라 상대 경로(`../model/authSession`)로 import하므로 사용처를 셀 때 `git grep -n "model/authSession" -- src`로 찾는다 |

```ts
import { getStoredRefreshToken, persistAuthSession, scheduleAuthSessionRefresh } from "~/features/auth/model/authSession";

persistAuthSession({ accessToken, refreshToken, publicId });
scheduleAuthSessionRefresh();
// refresh token은 쓰기 직전에 읽는다
const refreshToken = getStoredRefreshToken();
```

## 사용 기준

- 세션 저장·삭제는 `authSession`의 함수만 한다. 화면·hook에서 `localStorage` 키를 직접 쓰거나 지우지 않는다.
- 저장된 refresh token 값을 변수에 오래 보관하지 않는다. 갱신 뒤에는 옛 값이 무효이므로 쓰기 직전에 `getStoredRefreshToken()`으로 읽는다.
- 세션에 저장하지 않고 `authClient.postAuthRefresh`를 직접 부르는 코드는 응답의 `refreshToken`을 이어서 써야 한다(`useAppLogout`의 로그아웃 재시도 선례).
- 로그인 여부를 렌더에 쓰면 `useAuthTokenPresence`로 구독한다. 한 번 읽고 끝나는 판정만 `hasAuthTokenPresence()`를 직접 부른다.
- 로그아웃은 `useAppLogout`을 쓴다. 세션만 지우고 딥링크로 이동하는 흐름을 새로 만들지 않는다.

## 수정 규칙

- 갱신 성공 처리의 순서를 유지한다: 현재 갱신인지 확인 → `access-token` 저장 → `refresh-token` 저장 → revision 발행 → 다음 갱신 예약.
- 갱신 경로에서 `persistAuthSession`을 부르지 않는다(`publicId`가 없어 `public-id`를 지운다).
- 갱신 응답 폐기 검사(revision·저장 `refresh-token` 비교)와 중복 갱신 합치기를 제거하지 않는다.
- `localStorage` 키 이름을 바꾸면 URL 쿼리 키와 앱 딥링크(`{{PATH:user-ui:features.auth.model.appDeepLink}}`) 계약이 함께 바뀐다. 앱과 맞춰야 하므로 사용자 확인 없이 바꾸지 않는다.
- 세션·갱신·딥링크 동작이 바뀌면 `docs/external-browser-deep-link-auth.md`의 "현재 상태" 절을 함께 고친다.

## 함께 고칠 테스트

- `{{PATH:user-ui:features.auth.model.authSession-test}}`: 저장·삭제, URL 적용·전파, 갱신 교체 저장·응답 폐기·중복 합치기, 실패 분기
- `{{PATH:user-ui:features.auth.hook.useAppLogout-test}}`: 확인·취소, 로그아웃 API와 401 뒤 갱신 1회 재시도, 5초 제한, 로그아웃 작업, 진행 중 재인증 이벤트
- 세션 값을 기대하는 `{{PATH:user-ui:app.providers.accessTokenHistory-test}}`, `{{PATH:user-ui:app.providers.dir}}`의 `AuthRouteBoundary*.test.tsx`, `{{PATH:user-ui:app.providers.ApiErrorDialogBridge-test}}`, `{{PATH:user-ui:app.layout.UserAppShell-test}}`
- hook을 바꾸면 같은 폴더의 `useSignInMutation.test.tsx`·`useAuthTokenPresence.test.tsx`도 함께 실행한다.
