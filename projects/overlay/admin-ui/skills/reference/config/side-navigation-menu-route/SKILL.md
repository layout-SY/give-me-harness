---
name: config-side-navigation-menu-route
description: {{PROJECT_NAME}} 사이드바 widget(src/widgets/side-navigation)의 메뉴 key → 화면 경로 매핑(MENU_ROUTES)과 경로 판정(셸 본문 가드·사이드바 활성 메뉴) 사용 및 수정 가이드. 서버 메뉴 key를 화면에 연결하거나, 가드·활성 판정 함수를 호출·수정하거나, 메뉴 화면의 경로를 바꿀 때 사용.
---

# 사이드바 메뉴 경로 매핑과 판정

2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

서버 내 메뉴 응답(`GET /me/menus`)은 메뉴 key만 내려 준다. 화면 경로는 클라이언트의 매핑 표가 정하고, 사이드바 메뉴·셸 본문 가드·메뉴 관리 화면이 같은 표와 같은 경로 판정 규칙을 쓴다.

## 대상과 공개 import

widget(`{{PATH:admin-ui:widgets.side-navigation.dir}}`)에는 `index.ts`가 없다. 호출부는 파일 경로로 직접 import한다(`~/widgets/side-navigation/...`).

| 파일 | 이 문서 범위의 export | widget 밖 사용처 |
| --- | --- | --- |
| `{{PATH:admin-ui:widgets.side-navigation.model.menu-route-map}}` | `MenuRoute`, `MENU_ROUTES`, `LIVE_SHELL_MENU_GROUPS`, `EXCLUDED_MENU_GROUP_KEYS`, `DEV_ONLY_MENU_KEYS`, `isMappedMenuKey`, `isHiddenDevOnlyMenuKey`, `IS_LIVE_NAVIGATION`, `SHOW_DEV_ONLY_MENUS`, `DevOnlyMenuOptions`, `MyMenuShell`, `MyMenuScope` | 없음 |
| `{{PATH:admin-ui:widgets.side-navigation.model.menu-key}}` | `MENU_KEYS`, `MENU_GROUP_KEYS`, `MenuKey`, `MenuGroupKey` | 없음 |
| `{{PATH:admin-ui:widgets.side-navigation.lib.build-my-menu-navigation}}` | `resolveMenuKeyForPath`, `resolveActiveMenuHref`, `resolveMenuRouteAccess`, `MenuRouteAccess`, `resolveMyMenuSource`, `MyMenuSource`, `buildMyMenuNavigationItems`, `findFirstAllowedMenuPath`, `MyMenuNavigationOptions` | 없음 |
| `{{PATH:admin-ui:widgets.side-navigation.model.use-menu-route-access}}` | `useMenuRouteAccess` | 셸 본문 가드 `{{PATH:admin-ui:app.router.menu-route-guard}}` |
| `{{PATH:admin-ui:widgets.side-navigation.ui.my-menu-navigation}}` | `MyMenuNavigation`(default, `useMyMenuNavigation` + `Navigation`) | 관리자 셸 6개(홈·cp·vo·manage·event·hackathon, `{{PATH:admin-ui:app.router.dir}}`의 `*-shell.tsx`) |
| `{{PATH:admin-ui:widgets.side-navigation.ui.navigation}}` | `Navigation`(default). 활성 메뉴를 `resolveActiveMenuHref`로 정한다 | 판매자 셸 `{{PATH:admin-ui:app.router.ec-seller-shell}}` |
| `{{PATH:admin-ui:widgets.side-navigation.lib.build-navigation-items}}` | `buildStaticFallbackNavigationItems`, `buildEcSellerNavigationItems` | 판매자 셸 |
| `{{PATH:admin-ui:widgets.side-navigation.lib.build-shell-menu-groups}}` | `buildShellMenuGroups` 등 | 메뉴 관리 controller `{{PATH:admin-ui:pages.menu-management.hook.use-menu-management-controller}}` |
| 같은 폴더 `model`의 `_navigation*.ts` | 정적 fallback 메뉴 데이터(항목마다 `menuKey`) | `build-navigation-items.ts` |

- 확인 명령: `git grep -n "~/widgets/side-navigation" -- src`에서 widget 자신의 import를 뺀 줄. 확인 기준에서 셸 7개(관리자 6 + 판매자 1), 가드 1개, 메뉴 관리 controller 1개 파일이다.
- 가드(`MenuRouteGuard`)는 관리자 셸 5개(cp·vo·manage·event·hackathon)의 본문에 있다. 관리자 홈(`/`) 셸은 `scope="home"` 사이드바만 두고 가드가 없다. 판매자 셸은 내 메뉴·가드 없이 정적 판매자 메뉴를 쓴다.
- 서버 항목 이름 덮어쓰기(`menu-label-override.ts`, 회원 조회·회원 통계)는 사이드바·셸별 메뉴 그룹의 이름만 바꾸고 경로 판정과는 관계없다.

## 계약

### `MenuRoute`·`MENU_ROUTES`

```ts
export type MenuRoute = {
  /** 이 key가 속하는 서버 메뉴 그룹 */
  readonly group: MenuGroupKey;
  /** 화면 경로. 상세·등록 화면은 이 경로의 하위 경로로 보고 같은 key로 판정한다. */
  readonly path: string;
  /** 화면 없이 안내만 띄울 문구. 사이드바는 이동 대신 이 문구를 띄운다. */
  readonly notice?: string;
};

export const MENU_ROUTES: Readonly<Record<MenuKey, MenuRoute>>;
```

- 서버 메뉴 key → 화면 경로·그룹의 정본이다. 확인 기준에서 key는 56개이고 `notice`가 있는 key는 매출 관리(`EC_ADMIN_SALES`, `/ec-admin/sales`) 하나다. 다시 셀 때는 `menu-route-map.ts`의 `[MENU_KEYS.` 줄 수를 센다.
- `path`는 query 없는 경로다. 메뉴 주소(사이드바 링크, `findFirstAllowedMenuPath`, 메뉴 관리 셸별 메뉴 그룹의 `path`)는 `route.path` 그대로다. 단 셸별 메뉴 그룹은 `notice` 항목의 `path`를 `null`로 둔다.
- 두 key가 같은 `path`를 쓰지 않는다. 한 화면을 메뉴 둘로 나누려면 경로를 나눈다. 선례: 해커톤 `HACKATHON_IDEA` `/hackathon/ideas`, `HACKATHON_DEV_RESULT` `/hackathon/dev-results`(IDEA 상세 `/hackathon/ideas/:hackathonId/:ideaId`는 IDEA key).
- 서버가 아직 내려 주지 않는 key(`ADMIN_MAINTENANCE`, `CITIZEN_REPORT`, `USAGE_TICKET`)도 표에 있다. 응답에 없는 동안 사이드바에 없고 URL도 막힌다.

### 판정 함수

| 함수 | 인자 | 반환 | 규칙 |
| --- | --- | --- | --- |
| `resolveMenuKeyForPath` | `(pathname: string)` | `MenuKey \| null` | `MENU_ROUTES` 경로 중 최장 일치 key. 매핑 없는 경로는 `null` |
| `resolveActiveMenuHref` | `(pathname: string, hrefs: readonly string[])` | `string \| null` | 사이드바 메뉴 주소 목록 중 최장 일치 주소 하나. 가드와 같은 규칙 |
| `resolveMenuRouteAccess` | `(source: MyMenuSource, pathname: string, options?: DevOnlyMenuOptions)` | `MenuRouteAccess` | 아래 "판정 규칙" |
| `useMenuRouteAccess` | `(pathname: string)` | `MenuRouteAccess` | 내 메뉴 query로 `MyMenuSource`를 만들어 `resolveMenuRouteAccess`에 넘긴다 |

- `MyMenuSource`는 `loading`(응답 없이 조회 중) · `fallback`(응답 없이 요청·parse 실패) · `ready`(응답 있음, 재조회 실패에도 이전 응답 유지)다. `MenuRouteAccess`는 `loading`·`allowed`·`denied`다.
- 어느 함수도 URL query(`location.search`)를 받지 않는다. 메뉴 판정은 경로만 본다.
- `options.showDevOnlyMenus`의 기본값은 빌드 상수 `SHOW_DEV_ONLY_MENUS`(`VITE_ENVIRONMENT=dev`일 때만 참)다. 테스트는 값을 항상 명시한다.

### 판정 규칙

1. 경로 일치는 `pathname === path` 또는 `pathname.startsWith(path + "/")`다. 접두만 같은 경로(`/manage/users-extra`)는 일치하지 않는다.
2. 여러 경로가 일치하면 가장 긴 경로를 고른다. 상세·등록 경로(`/manage/users/42`, `/hackathon/ideas/3/9`)는 상위 목록 key다. 상세 화면을 목록과 같은 권한으로 막으려면 상세 경로를 목록 경로의 하위에 둔다.
3. `/` 홈은 항상 허용한다.
4. 숨김 빌드(`showDevOnlyMenus` 거짓)에서 dev 전용 key(`DEV_ONLY_MENU_KEYS`: 아이템 카테고리 관리·미사용 파일 정리) 경로는 조회 상태와 관계없이 거부한다.
5. 내 메뉴 조회 중이면 `loading`, 응답 없이 실패(`fallback`)면 허용한다.
6. 매핑되지 않은 경로는 허용한다(이전 주소 이동·셸 인덱스 등).
7. 매핑된 key가 응답(`MARKET` 그룹 제외) 어디에든 있으면 허용, 없으면 거부한다. SUPER_ADMIN 예외는 없고 자동 이동도 없다. 거부 화면의 이동 버튼은 홈(`/`)이다.
8. 사이드바 활성 메뉴(`Navigation`)는 `resolveActiveMenuHref(location.pathname, hrefs)`로 정하며 1·2와 같은 규칙이다.

1·2는 widget 내부 `matchRouteCandidate(pathname, candidates)`(export 안 함) 하나가 가드(`MENU_ROUTES` 후보)와 사이드바 활성(메뉴 주소 후보)에 함께 쓴다. 같은 길이로 둘 이상 일치하면 후보 순서상 첫 항목이다(경로가 고유하므로 실제로는 생기지 않는다).

## 사용 예시

새 서버 메뉴 key를 화면에 연결:

```ts
// menu-key.ts
export const MENU_KEYS = { /* … */ NEW_SCREEN: "NEW_SCREEN" } as const;

// menu-route-map.ts — 경로는 query 없이, 상세는 이 경로의 하위로 둔다.
[MENU_KEYS.NEW_SCREEN]: { group: MENU_GROUP_KEYS.OPERATION, path: "/manage/operations/new-screen" },

// _navigation*.ts(정적 fallback) — 같은 key·같은 경로
{ label: "새 화면", path: "/manage/operations/new-screen", menuKey: MENU_KEYS.NEW_SCREEN },
```

셸 본문 가드(`MenuRouteGuard`):

```tsx
const { pathname } = useLocation();
const access = useMenuRouteAccess(pathname);
if (access.status === "allowed") return <Outlet />;
if (access.status === "loading") return <MenuAccessFallback status="loading" />;
return <MenuAccessFallback status="denied" onMoveHome={() => void navigate(ADMIN_HOME_PATH)} />;
```

판정 함수 직접 호출(테스트 등):

```ts
resolveMenuKeyForPath("/hackathon/ideas/3/9"); // "HACKATHON_IDEA"
resolveActiveMenuHref("/hackathon/ideas/3/9", ["/hackathon/ideas", "/hackathon/dev-results"]); // "/hackathon/ideas"
resolveMenuRouteAccess(source, "/manage/items/category", { showDevOnlyMenus: false }); // { status: "denied" }
```

## 수정할 때 지킬 규칙

- 정적 fallback 메뉴(`_navigation*.ts`)의 화면 항목은 `menuKey`가 있고 `path`·안내·그룹이 `MENU_ROUTES[menuKey]`와 같아야 한다. 정적 메뉴 key 집합과 `MENU_ROUTES` key 집합, `MENU_KEYS` 상수를 함께 고친다.
- `notice`가 없는 `MENU_ROUTES` 경로는 모두 `{{PATH:admin-ui:app.router.routes}}`에 화면 route가 있어야 한다. 화면 경로를 바꾸면 route, page의 경로 builder, 정적 메뉴, 매핑 표를 함께 바꾼다. widget은 page를 import하지 못하므로(FSD) 경로 문자열이 page의 builder와 따로 있고 테스트가 일치를 확인한다. 소비자 저장소 docs 폴더의 관리자 라우트 표(`admin-routes.md`)도 함께 고친다.
- 사이드바 활성 판정과 가드 판정은 같은 규칙(`matchRouteCandidate`)을 쓴다. 한쪽만 바꾸지 않는다.
- 메뉴 판정에 URL query를 다시 들이지 않는다. 화면 유형을 query로 나누면 행사·필터 변경 같은 다른 query 갱신에 판정이 흔들린다. 유형은 경로로 나눈다.
- 판정 함수 인자를 바꾸면 `.mjs` 테스트는 타입 검사를 받지 않으므로 모든 호출의 인자 수를 직접 확인한다. 특히 `resolveMenuRouteAccess`의 셋째 인자는 `options`다.
- 새 서버 그룹은 라이브 셸 배정 표(`LIVE_SHELL_MENU_GROUPS`)에 넣어야 라이브 셸 사이드바에 보인다. `MARKET`은 판매자 센터 메뉴라 상수·매핑·셸 배정에 두지 않는다.
- 서버 메뉴 key·그룹·권한은 서버가 정한다. 클라이언트에서 key를 만들거나 바꾸지 않는다.

## 없어진 계약

메뉴 판정에서 query를 뺄 때 지웠다. 다시 만들지 않는다.

| 없어진 것 | 대체 |
| --- | --- |
| `MenuRouteQuery` 타입, `MenuRoute.query` 필드와 `isDefault` | 없음. 화면을 나누려면 경로를 나눈다 |
| `toMenuRouteHref(route)` | `route.path` |
| `resolveMenuKeyForPath(pathname, search)` | `resolveMenuKeyForPath(pathname)` |
| `resolveActiveMenuHref(pathname, search, hrefs)` | `resolveActiveMenuHref(pathname, hrefs)` |
| `resolveMenuRouteAccess(source, pathname, search, options?)` | `resolveMenuRouteAccess(source, pathname, options?)` |
| `useMenuRouteAccess(pathname, search)` | `useMenuRouteAccess(pathname)` |
| 해커톤 제출물 `/hackathon/submissions?type=IDEA\|DEV_RESULT` | `/hackathon/ideas`, `/hackathon/dev-results` |

## 함께 고칠 테스트

- `{{PATH:admin-ui:tests.menu-route-map-test}}`: key 상수와 매핑 표 key 일치, 그룹, `notice` 없는 경로의 route 존재, 경로 고유·query 없음, 라이브 셸 배정, 정적 fallback ↔ 매핑 표 일치, dev 전용 key
- `{{PATH:admin-ui:tests.menu-route-guard-test}}`: `resolveMenuKeyForPath`·`resolveActiveMenuHref`·`resolveMenuRouteAccess`, 가드 컨테이너(`useMenuRouteAccess` 인자), 셸별 사이드바·가드 배치
- `{{PATH:admin-ui:tests.menu-shell-groups-test}}`: 메뉴 관리 셸별 메뉴 그룹 항목 `path`
- `{{PATH:admin-ui:tests.side-navigation-my-menus-test}}`: 내 메뉴 사이드바 항목 `path`, `findFirstAllowedMenuPath`
- 화면 영역별 route·메뉴 테스트(예: `{{PATH:admin-ui:tests.hackathon-route-menu-test}}`, `{{PATH:admin-ui:tests.usage-route-menu-test}}`): 정적 메뉴 항목과 셸별 메뉴 그룹 기대값, 영역별 판정 호출. 목록은 `git grep -l "side-navigation" -- tests`로 다시 찾는다(확인 기준 17개 파일).
