---
name: config-withdraw-routes
description: {{PROJECT_NAME}}의 회원 탈퇴 화면 경로 상수 withdrawRoutes. 라우트 등록·테스트·전체 메뉴에서 회원 탈퇴 주소를 쓸 때 사용.
---

# 회원 탈퇴 경로 상수 `withdrawRoutes`

2026-12-04 `sy-main` `0e32277`(회원탈퇴 페이지 `01f555c` 병합 뒤)에서 확인했다. 2026-12-15 `sy-main` `bedf450`에서 탈퇴 뒤 앱 복귀 주소(`df13b70`, 병합 `7c2d43d`)를 다시 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 경로와 공개 import

- 파일: `{{PATH:user-ui:shared.config.withdrawRoutes}}`
- import: `import { withdrawRoutes } from "~/shared/config/withdrawRoutes";`

## 계약

```ts
export const withdrawRoutes = {
  main: "/withdraw",
} as const;
```

- 값은 문자열 리터럴 타입이다(`as const`). 경로 파라미터·쿼리·생성 함수는 없다.
- 메타버스 앱이 주소로 직접 연다. 테스트용 전체 메뉴("회원 탈퇴" 그룹) 외에는 앱 안 메뉴·링크 진입점이 없다.
- 형태는 같은 폴더의 `{{PATH:user-ui:shared.config.citizenCardRoutes}}`(파라미터 없는 객체 상수) 관행을 따른다.

## 등록 위치와 동작

- `{{PATH:user-ui:app.routing}}`의 `withdrawScreenRoutes`로 `AuthRouteBoundary`의 `children`에 등록한다. 순서는 공통 셸(`UserAppShell`, 첫 자식) → ACP 웹뷰 → 아산시민증 → 회원 탈퇴다.
  - 인증 경계 안: 탈퇴 API(`DELETE /me`)에 Bearer 토큰이 필요하다. 미로그인·토큰 오류로 진입하지 못하면 기존 `/login` 흐름을 탄다.
  - 공통 셸 밖: 화면이 자체 제목("회원 탈퇴")을 쓰므로 공통 상단 바(로그아웃·전체 메뉴)가 없다. 뒤로 가기·닫기 버튼도 없다.
- 연결 route: `{{PATH:user-ui:pages.withdraw.dir}}`의 `WithdrawRoute`(인자 없는 `useWithdrawController()` → `WithdrawView`의 `isWithdrawing`·`onWithdraw`).
- 탈퇴에 성공하면 controller가 저장 세션과 query 캐시를 지운 뒤 결과 팝업을 띄우므로, 팝업 뒤 배경은 인증 경계에 의해 `/login`으로 바뀐다. 결과 팝업을 확인하면 성공은 `oasisapp://login?withdraw=true`, 실패는 쿼리 없는 `oasisapp://login`으로 이동한다. 성공 주소는 controller가 `APP_LOGIN_DEEP_LINK`에 `withdraw=true`를 붙여 만든다.

## 사용 기준

- 회원 탈퇴 주소가 필요한 source(라우트 등록, 전체 메뉴, 링크)는 문자열을 직접 쓰지 않고 이 상수를 쓴다.
- 라우트 테스트(`{{PATH:user-ui:app.routing-test}}`)는 주소가 바뀌지 않았는지 지키기 위해 경로 문자열을 직접 쓰고 상수 값과 대조한다.
- 테스트용 전체 메뉴(`{{PATH:user-ui:app.layout.appMenu}}`의 `APP_MENU_GROUPS`, 그룹 id `withdraw` "회원 탈퇴", 항목 id `withdraw` "회원 탈퇴")도 이 상수로 경로를 연결한다. 그룹 위치는 "아산시민증" 뒤·"약관·정책" 앞이다.

```ts
import { WithdrawRoute } from "~/pages/withdraw";
import { withdrawRoutes } from "~/shared/config/withdrawRoutes";

const withdrawScreenRoutes = [{ path: withdrawRoutes.main, Component: WithdrawRoute }] satisfies RouteObject[];
```

## 수정 규칙

- 경로 값을 바꾸면 메타버스 앱이 여는 주소가 바뀐다. 앱 측 주소와 함께 바꿔야 하므로 사용자 확인 없이 바꾸지 않는다.
- 셸 안으로 옮기거나 인증 경계 밖으로 빼는 변경은 라우팅 계약 변경이다. `DESIGN.md`의 "공통 상단 바"·"회원탈퇴 화면"·"라우팅" 항목과 `routing.ts`·`appMenu.ts`의 주석도 함께 갱신한다.
- API endpoint 상수(`{{PATH:user-ui:features.withdraw.api.withdraw-api}}`의 `WITHDRAW_ME_ENDPOINT`, 값 `/me`)는 화면 주소와 별개다. 서로 import해 묶지 않는다.

## 함께 고칠 테스트

- `{{PATH:user-ui:app.routing-test}}`: 경계 첫 자식 셸 + 셸 형제 목록(ACP 웹뷰, 아산시민증, 회원 탈퇴) 단언, 탈퇴 경로 매칭(`[AuthRouteBoundary, WithdrawRoute]`), 셸 제외 화면 목록, 상수 값 대조
- `{{PATH:user-ui:app.layout.appMenu-test}}`: 그룹 id·label 순서, 31개 경로 목록, 셸 밖 예외 그룹(`SHELL_EXCLUDED_GROUP_IDS`), 회원 탈퇴 메뉴 경로의 등록 위치
