---
name: config-acp-routes
description: {{PROJECT_NAME}}의 ACP 웹뷰(스마트폴·이노베이션) 경로 상수 acpRoutes. 라우트 등록·테스트·링크에서 ACP 웹뷰 주소를 쓸 때 사용.
---

# ACP 웹뷰 경로 상수 `acpRoutes`

2026-11-20 `sy-main` `04161d9`(ACP 웹뷰 `21fe57c` 병합 뒤, 라우트 주석 수정 포함)에서 확인했다. 2026-12-14 `sy-main` `bedf450`(실제 API 연결 `20b9c97` 병합 뒤)에서 다시 확인했다. 상수의 코드와 공개 계약은 그대로이고, 조회 API 경로가 화면 주소와 달라져 그 설명만 고쳤다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 경로와 공개 import

- 파일: `{{PATH:user-ui:shared.config.acpRoutes}}`
- import: `import { acpRoutes } from "~/shared/config/acpRoutes";`

## 계약

```ts
export const acpRoutes = {
  smartPole: "/acp/smart-pole",
  innovation: "/acp/innovation",
} as const;
```

- 값은 문자열 리터럴 타입이다(`as const`). 경로 파라미터·쿼리·생성 함수는 없다.
- 두 경로는 메타버스 앱이 주소로 직접 연다. 테스트용 전체 메뉴("ACP 웹뷰" 그룹) 외에는 앱 안 메뉴·링크 진입점이 없다.
- 형태는 같은 폴더의 `{{PATH:user-ui:shared.config.policyRoutes}}`(파라미터 없는 객체 상수) 관행을 따른다.

## 등록 위치와 동작

- `{{PATH:user-ui:app.routing}}`에서 `AuthRouteBoundary`의 `children`에 공통 셸(`UserAppShell`, 첫 자식) 뒤 형제로 등록한다.
  - 인증 경계 안: 조회 API(`GET /smart-pole`, `GET /innovation`)에 Bearer 토큰이 필요하다. 미로그인·토큰 오류는 기존 `/login` 흐름을 탄다.
  - 공통 셸 밖: 화면이 자체 제목을 쓰므로 공통 상단 바가 없다. 하단 바와 종료 버튼도 없다(웹뷰 종료는 Unity 앱 쪽에서 처리한다).
- 연결 route: `{{PATH:user-ui:pages.acp.dir}}`의 `SmartPoleRoute`, `InnovationRoute`(인자 없는 controller → View).

## 사용 기준

- ACP 웹뷰 주소가 필요한 source(라우트 등록, 링크)는 문자열을 직접 쓰지 않고 이 상수를 쓴다.
- 라우트 테스트(`{{PATH:user-ui:app.routing-test}}`)는 주소가 바뀌지 않았는지 지키기 위해 경로 문자열을 직접 쓰고 상수 값과 대조한다.
- ACP 화면을 추가하면 이 객체에 키를 더하고 `routing.ts`의 `acpWebViewRoutes`에 함께 등록한다.
- 테스트용 전체 메뉴(`{{PATH:user-ui:app.layout.appMenu}}`의 `APP_MENU_GROUPS`, 그룹 id `acp` "ACP 웹뷰")도 이 상수로 경로를 연결한다. ACP 화면을 추가하면 메뉴 항목과 `{{PATH:user-ui:app.layout.appMenu-test}}`의 경로 목록도 함께 고친다.

```ts
import { acpRoutes } from "~/shared/config/acpRoutes";
import { InnovationRoute, SmartPoleRoute } from "~/pages/acp";

const acpWebViewRoutes = [
  { path: acpRoutes.smartPole, Component: SmartPoleRoute },
  { path: acpRoutes.innovation, Component: InnovationRoute },
] satisfies RouteObject[];
```

## 수정 규칙

- 경로 값을 바꾸면 메타버스 앱이 여는 주소가 바뀐다. 앱 측 주소와 함께 바꿔야 하므로 사용자 확인 없이 바꾸지 않는다.
- 셸 안으로 옮기거나 인증 경계 밖으로 빼는 변경은 라우팅 계약 변경이다. `DESIGN.md` 4·5절과 로컬 `docs/routing.md`도 함께 갱신한다.
- API endpoint 상수(`{{PATH:user-ui:features.acp.api.acp-api}}`의 `ACP_SMART_POLE_ENDPOINT`·`ACP_INNOVATION_ENDPOINT`)는 화면 주소와 값이 다르다. `/acp/smart-pole` 화면은 `GET /smart-pole`을, `/acp/innovation` 화면은 `GET /innovation`을 조회한다. 화면 주소와 API 경로를 서로 import해 묶지 않는다.

## 함께 고칠 테스트

- `{{PATH:user-ui:app.routing-test}}`: 경계 첫 자식 셸 + 셸 형제 웹뷰 경로 단언, ACP 경로 매칭(`[AuthRouteBoundary, Route]`), 셸 제외 화면 목록, 상수 값 대조
- `{{PATH:user-ui:pages.acp.ui.AcpRoutes-test}}`: route 렌더와 조회 경로. mock 주소 `*/smart-pole`은 `/acp/smart-pole`에도 맞아서, 실제 요청 경로를 문자열 `"/smart-pole"`·`"/innovation"`과 비교한다. `acpRoutes`는 쓰지 않는다.
