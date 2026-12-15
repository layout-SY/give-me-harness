---
name: config-citizen-card-routes
description: {{PROJECT_NAME}}의 아산시민증 전체 화면 경로 상수 citizenCardRoutes. 라우트 등록·테스트·전체 메뉴에서 아산시민증 주소를 쓸 때 사용.
---

# 아산시민증 경로 상수 `citizenCardRoutes`

2026-12-15 user-ui `sy-main` `bedf450`에서 확인했다(아산시민증 화면 `21814b1`은 `c65b643`에서 병합). 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 경로와 공개 import

- 파일: `{{PATH:user-ui:shared.config.citizenCardRoutes}}`
- import: `import { citizenCardRoutes } from "~/shared/config/citizenCardRoutes";`

## 계약

```ts
export const citizenCardRoutes = {
  main: "/citizen-card",
} as const;
```

- 값은 문자열 리터럴 타입이다(`as const`). 경로 파라미터·쿼리·생성 함수는 없다.
- 테스트용 전체 메뉴("아산시민증" 그룹) 외에는 앱 안 메뉴·링크 진입점이 없다. 화면에 뒤로 가기·닫기 버튼이 없어 메뉴로 연 뒤에는 브라우저 뒤로 가기로만 돌아간다.
- 형태는 같은 폴더의 `{{PATH:user-ui:shared.config.acpRoutes}}`·`{{PATH:user-ui:shared.config.policyRoutes}}`(파라미터 없는 객체 상수) 관행을 따른다.

## 등록 위치와 동작

- `{{PATH:user-ui:app.routing}}`의 `citizenCardScreenRoutes`로 `AuthRouteBoundary`의 `children`에 등록한다. 순서는 공통 셸(`UserAppShell`, 첫 자식) → ACP 웹뷰 → 아산시민증 → 회원 탈퇴다. 배열 이름은 상수와 겹치지 않게 `citizenCardScreenRoutes`다.
  - 인증 경계 안: 로그인 사용자의 `GET /me` 응답 `name`을 보여 준다. 미로그인·토큰 오류는 기존 `/login` 흐름을 탄다.
  - 공통 셸 밖: 상단 바 없이 배경 이미지로 화면 전체를 쓴다.
- 연결 route: `{{PATH:user-ui:pages.citizen-card.dir}}`의 `CitizenCardRoute`. 인자 없는 `useCitizenCardController()`의 `screen`을 `CitizenCardView`에 넘긴다(둘 다 `~/features/citizen-card`에서 import).
- 이름은 시민참여 feature의 `useMeQuery`(`~/features/citizen-participation`)로 읽는다. controller는 `name`의 앞뒤 공백을 지우고 비면 `null`(이름 자리 비움)로 두며 `nickname`은 쓰지 않는다. 받은 data가 있으면 재조회가 실패해도 `success`를 유지한다.

```ts
import { CitizenCardRoute } from "~/pages/citizen-card";
import { citizenCardRoutes } from "~/shared/config/citizenCardRoutes";

const citizenCardScreenRoutes = [{ path: citizenCardRoutes.main, Component: CitizenCardRoute }] satisfies RouteObject[];

// children: [{ Component: UserAppShell, children: [...] }, ...acpWebViewRoutes, ...citizenCardScreenRoutes, ...withdrawScreenRoutes]
```

## 사용 기준

- 아산시민증 주소가 필요한 source(라우트 등록, 전체 메뉴, 링크)는 문자열을 직접 쓰지 않고 이 상수를 쓴다.
- 라우트 테스트(`{{PATH:user-ui:app.routing-test}}`)는 주소가 바뀌지 않았는지 지키기 위해 경로 문자열 `"/citizen-card"`를 직접 쓰고 상수 값과 대조한다.
- 테스트용 전체 메뉴(`{{PATH:user-ui:app.layout.appMenu}}`의 `APP_MENU_GROUPS`, 그룹 id `citizen-card` "아산시민증", 항목 id `citizen-card` "아산시민증")도 이 상수로 경로를 연결한다. 그룹 위치는 "ACP 웹뷰" 뒤·"회원 탈퇴" 앞이다.

## 수정 규칙

- 경로 값을 바꾸면 화면 주소가 바뀐다. 사용자 확인 없이 바꾸지 않는다.
- 셸 안으로 옮기거나 인증 경계 밖으로 빼는 변경은 라우팅 계약 변경이다. `DESIGN.md`의 "공통 상단 바"(셸 밖 목록·메뉴 문구)·"아산시민증 전체 화면"·"라우팅" 항목과 `routing.ts`·`appMenu.ts`의 주석도 함께 갱신한다.
- `/me` API endpoint와는 별개다. 화면 주소와 API 경로를 서로 import해 묶지 않는다.

## 함께 고칠 테스트

- `{{PATH:user-ui:app.routing-test}}`: 경계 첫 자식 셸 + 셸 형제 목록(ACP 웹뷰, 아산시민증, 회원 탈퇴) 단언, 시민증 경로 매칭(`[AuthRouteBoundary, CitizenCardRoute]`, params `{}`), 셸 제외 화면 목록, 상수 값 대조
- `{{PATH:user-ui:app.layout.appMenu-test}}`: 그룹 id·label 순서, 전체 메뉴 경로 목록(순서까지 비교), 셸 밖 예외 그룹(`SHELL_EXCLUDED_GROUP_IDS`), 아산시민증 메뉴 경로의 등록 위치(`[AuthRouteBoundary]`)
- route 렌더 테스트는 없다(`{{PATH:user-ui:pages.citizen-card.dir}}`에 테스트 파일이 없다). 다시 볼 때: `git ls-tree -r --name-only HEAD -- {{PATH:user-ui:pages.citizen-card.dir}}`.
