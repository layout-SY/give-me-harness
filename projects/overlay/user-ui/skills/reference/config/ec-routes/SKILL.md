---
name: config-ec-routes
description: {{PROJECT_NAME}}의 EC 구매자 화면 경로 상수와 주소 생성 함수 ecRoutes. 라우트 등록, 화면 이동, 1:1 문의 주소를 만들 때 사용.
---

# EC 구매자 경로 상수 `ecRoutes`

2026-12-14 `sy-main` `bedf450`(EC 1:1 문의 상품 지정 `07b5345` 병합 뒤)에서 확인했다. 사용 전 현재 worktree의 파일과 계약을 다시 확인한다.

## 경로와 공개 import

- 파일: `{{PATH:user-ui:shared.config.ecRoutes}}`
- import: `import { ecRoutes } from "~/shared/config/ecRoutes";`

## 계약

| 이름 | 값 |
| --- | --- |
| `main` | `/ec` |
| `productDetailPattern` / `productDetail(productId)` | `/ec/products/:productId` / `/ec/products/5` |
| `cart` | `/ec/cart` |
| `checkout` | `/ec/checkout` |
| `orders` | `/ec/orders` |
| `orderDetailPattern` / `orderDetail(orderId)` | `/ec/orders/:orderId` / `/ec/orders/3` |
| `orderCompletePattern` / `orderComplete(orderId)` | `/ec/orders/:orderId/complete` / `/ec/orders/3/complete` |
| `support` | `/ec/support` |
| `inquiries` | `/ec/support/inquiries` |
| `inquiryDetailPattern` / `inquiryDetail(inquiryId)` | `/ec/support/inquiries/:inquiryId` / `/ec/support/inquiries/7` |
| `inquiryCreate` | `/ec/support/inquiry/new` |
| `inquiryCreateFor({ productId, orderId? })` | `/ec/support/inquiry/new?productId=5&orderId=3`. `orderId`가 없거나 `undefined`면 query에서 뺀다 |
| `inquirySelect` | `/ec/support/inquiry/select` |
| `inquirySelectOrder(orderId)` | `/ec/support/inquiry/select?orderId=3` |

- `as const` 객체다. 번호 인자는 모두 `number`이며 함수는 값을 검사하지 않는다.
- `*Pattern`은 라우트 등록에만 쓰고, 이동할 때는 같은 이름의 함수를 쓴다.

## 사용 기준

- 1:1 문의 작성은 문의할 상품이 필요하다. 상품을 알면 `inquiryCreateFor`로, 모르면 `inquirySelect`로 이동한다. `inquiryCreate`는 라우트 등록과 테스트용 전체 메뉴가 쓴다. 이 주소를 상품 없이 열면 `inquirySelect`로 교체 이동한다.
- 주문에서 시작한 문의만 `orderId`를 넘긴다. 작성 화면은 `orderId`가 있으면 주문 상세에서, 없으면 상품 상세에서 상품 정보를 조회한다.
- 문의 대상은 `location.state`가 아니라 query로 넘긴다. 로그인 뒤 돌아올 때 `location.state`는 남지 않고 주소만 남기 때문이다(`{{PATH:user-ui:features.auth.model.authReturnLocation}}`).

```tsx
// 상품 상세
navigate(ecRoutes.inquiryCreateFor({ productId }));
// 주문 상세
navigate(ecRoutes.inquiryCreateFor({ productId, orderId }));
// 고객센터, 문의 내역
navigate(ecRoutes.inquirySelect);
```

query를 읽는 쪽은 `{{PATH:user-ui:pages.ec.ui.EcRoutes}}`다.

| 화면 | 주소 값 | 동작 |
| --- | --- | --- |
| 작성 | `productId`가 없거나 잘못됨 | `inquirySelect`로 교체 이동 |
| 작성 | `orderId`가 있는데 잘못됨 | `inquirySelect`로 교체 이동. 주문 번호만 빼고 진행하지 않는다 |
| 선택 | `orderId`가 없거나 잘못됨 | 주문 목록 |
| 선택 | `orderId`의 상품이 1개 | `inquiryCreateFor`로 교체 이동 |
| 선택 | `orderId`의 상품이 여러 개 | 상품 목록 |

## 등록 위치

- `{{PATH:user-ui:app.routing}}`의 `ecBuyerRoutes`. 인증 경계와 공통 셸 안의 마지막 묶음이다.
- `orderCompletePattern`은 `orderDetailPattern`보다 먼저 둔다.
- 하단 탭은 `{{PATH:user-ui:pages.ec.model.useEcTabNavigation}}`, 테스트용 전체 메뉴는 `{{PATH:user-ui:app.layout.appMenu}}`가 이 상수를 쓴다.

## 수정 규칙

- 이 파일은 `shared`에 있으므로 feature의 타입을 import하지 않는다. 인자 타입은 파일 안에 적는다.
- query가 있는 주소는 `URLSearchParams`나 번호 인자로 만든다. 화면에서 문자열을 이어 붙이지 않는다.
- 작성 화면의 React key는 `productId`와 `orderId`로만 만든다. 토큰이 갱신되면 query와 `location.key`가 바뀌므로 이 값을 key로 쓰면 쓰던 내용이 지워진다.
- 화면을 추가하면 이 객체, `ecBuyerRoutes`, `{{PATH:user-ui:pages.ec.index}}`를 함께 고친다. 라우팅 규칙이 바뀌면 `DESIGN.md` 5절 "라우팅"도 고친다.

## 함께 고칠 테스트

- `{{PATH:user-ui:app.routing-test}}`: `ecRoutePaths`. 순서까지 비교한다.
- `{{PATH:user-ui:pages.ec.ui.EcInquiryRoutes-test}}`: 문의 주소 값, 교체 이동, 문의 버튼의 이동 주소
- `{{PATH:user-ui:app.layout.appMenu-test}}`: 전체 메뉴에 넣거나 뺄 때
