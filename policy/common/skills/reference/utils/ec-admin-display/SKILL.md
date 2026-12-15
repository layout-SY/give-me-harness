---
name: util-ec-admin-display
description: admin-ui의 관리자 EC 표시 매핑 모듈 ec-admin-display(src/features/ec-admin/model). 응답 코드를 라벨·StatusBadge 색으로 바꾸는 `ecAdmin*Status`, 필터 선택지 `ecAdminOptions`, 페이지 크기 선택지, 카테고리 알약 색, 미지원 안내 문구를 쓰거나 라벨 맵을 고칠 때 사용. user-ui에는 없다.
---

# 관리자 EC 표시 매핑 `ec-admin-display`(admin-ui)

2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다. **admin-ui 전용**이다. user-ui에는 이 파일과 관리자 EC 화면이 없으므로 같은 자산이 있다고 가정하지 않는다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 경로와 공개 import

- 파일: `{{PATH:admin-ui:features.ec-admin.model.ec-admin-display}}`. slice index 없이 파일을 직접 import한다.
- 의존: `EC_ADMIN_PAGE_SIZES`(`{{PATH:admin-ui:entities.ec-admin.api.ec-admin-common-dto}}`, 공용 `LIST_PAGE_SIZES`와 같은 10·20·50), `StatusBadgeColor`(`{{PATH:common:shared.ui.status.status-badge}}`), `CategoryBadgeColor`(`{{PATH:common:shared.ui.category.category-badge}}`) 타입.

```ts
import { EC_ADMIN_ITEM_REVIEW_STATUS_LABELS, ecAdminItemSaleStatus, ecAdminOptions } from "~/features/ec-admin/model/ec-admin-display";
```

## 사용처

- 관리자 EC page 8개(`{{PATH:admin-ui:pages.ec-admin-all-glob}}`)의 `lib/*.model.ts`(응답 → 화면 값 mapper)와 `hook/*controller*.ts`(필터 선택지·페이지 크기)가 쓴다.
- 미지원 안내 문구(`EC_ADMIN_UNSUPPORTED_FEATURE_MESSAGE`)만 쓰는 곳: 문의 상세 page의 [직접 처리] 안내, 매출 상세 page, 사이드바 매핑 표 `{{PATH:admin-ui:widgets.side-navigation.model.menu-route-map}}`(`EC_ADMIN_SALES`의 `notice`)와 정적 fallback 메뉴 `{{PATH:admin-ui:widgets.side-navigation.model._navigation9}}`.
- View(`*-view.tsx`·`*-columns.tsx`)는 이 파일을 import하지 않는다. controller가 준 `{ code, label, tone }`만 그린다.
- 확인 명령: `git grep -l "ec-admin/model/ec-admin-display" -- src`. 확인 기준 결과는 20개 파일이다(page 18, 사이드바 2).

## 계약

### 함수·공통 상수

| 이름 | 계약 |
| --- | --- |
| `ecAdminOptions(labels)` | 라벨 맵 → `{ key, label }[]`(맵의 key 순서). "전체"는 선택지에 넣지 않고 선택값 `null`로 표현한다 |
| `EC_ADMIN_PAGE_SIZE_OPTIONS` | `EC_ADMIN_PAGE_SIZES` → `{ key: "10", label: "10개씩 보기" }` 형태 3개 |
| `EC_ADMIN_UNSUPPORTED_FEATURE_MESSAGE` | `"아직 지원하지 않는 기능입니다."`. 관리자 EC의 미지원 안내 팝업·사이드바 안내 문구 |
| `EC_ADMIN_CATEGORY_BADGE_COLORS` | `["purple", "blue", "green", "gray"]`(`CategoryBadgeColor` 4색) |
| `ecAdminCategoryBadgeColor(key)` | 카테고리 key → `CategoryBadgeColor`. 같은 key는 항상 같은 색. `category-N` 형식은 N 기준 순환(1 purple, 2 blue, 3 green, 4 gray, 5 purple…), 그 밖은 문자열 해시(31 곱셈, 부호 없는 32비트) 기준 순환. 판매자 상세 판매 카테고리 알약이 쓰며 key로 카테고리 ID 문자열(`String(id)`)을 넘기므로 해시 규칙을 탄다. 색은 의미가 없는 임시 순환이다 |
| `ecAdminReviewPublishStatus(isPublished)` | boolean → `{ code: "PUBLISHED" \| "UNPUBLISHED", label, tone }`(공개됨 positive, 비공개 neutral). 코드는 화면 표시용이고 API는 `isPublished`를 쓴다 |
| `EC_ADMIN_REVIEW_RATING_OPTIONS` | 5~1점 선택지(`{ key: "5", label: "5점" }` …) |

### 상태 매핑(`*_LABELS` + `ecAdmin*Status(code)`)

`ecAdmin*Status(code)`는 `{ code, label, tone }`을 돌려준다. `tone`은 `StatusBadgeColor`이고 tone 표에 없는 코드는 `neutral`이다.

| 라벨 맵 | 변환 함수 | 코드 → 라벨(tone) |
| --- | --- | --- |
| `EC_ADMIN_SELLER_STATUS_LABELS` | `ecAdminSellerStatus` | PENDING 승인 대기(warning), APPROVED 승인 완료(positive), REJECTED 반려(danger) |
| `EC_ADMIN_CATEGORY_STATUS_LABELS` | `ecAdminCategoryStatus` | ACTIVE 활성(positive), INACTIVE 비활성(neutral) |
| `EC_ADMIN_ITEM_REVIEW_STATUS_LABELS` | `ecAdminItemReviewStatus` | PENDING 승인 대기(warning), APPROVED 승인 완료(positive), REJECTED 반려(danger). 입점 검수와 같은 용어 |
| `EC_ADMIN_ITEM_SALE_STATUS_LABELS` | `ecAdminItemSaleStatus` | ON_SALE 판매중(positive), STOPPED 판매 중지(warning), SOLD_OUT 품절(neutral) |
| `EC_ADMIN_ORDER_PAYMENT_STATUS_LABELS` | `ecAdminOrderPaymentStatus` | PAID 결제 완료(positive), CANCELED 결제 취소(danger) |
| `EC_ADMIN_ORDER_DELIVERY_STATUS_LABELS` | `ecAdminOrderDeliveryStatus` | ORDERED 주문 접수(neutral), PREPARING 배송 준비중(warning), SHIPPING 배송 중(info), DELIVERED 배송 완료(positive), CANCELED 취소(danger) |
| `EC_ADMIN_SELLER_OPERATION_STATUS_LABELS` | `ecAdminSellerOperationStatus` | ACTIVE 활성(positive), WARNED 경고(warning), DORMANT 휴면(neutral). 매출 상위 판매자 표 |
| `EC_ADMIN_SALES_STATUS_LABELS` | `ecAdminSalesStatus` | PAID 결제완료(positive), SHIPPING 배송중(info), CONFIRMED 구매확정(positive), REFUNDED 환불완료(danger), PARTIAL_REFUNDED 부분 환불(warning) |
| `EC_ADMIN_INQUIRY_STATUS_LABELS` | `ecAdminInquiryStatus` | WAITING 답변 대기(warning), IN_PROGRESS 처리 중(info), ANSWERED 답변 완료(positive), RESOLVED 처리 완료(neutral) |
| `EC_ADMIN_REVIEW_REPORT_STATUS_LABELS` | `ecAdminReviewReportStatus` | NORMAL 정상(positive), REPORTED 신고됨(danger) |

### 라벨만 있는 맵

- `EC_ADMIN_ORDER_PAYMENT_METHOD_LABELS`: `{ CARD: "카드" }`. 값이 `null`이면 화면이 "-"로 그린다.
- `EC_ADMIN_INQUIRY_TYPE_LABELS`(PRODUCT 상품·DELIVERY 배송·EXCHANGE_RETURN 교환/반품·PAYMENT 결제·OTHER 기타), `EC_ADMIN_INQUIRY_SEARCH_BY_LABELS`(TITLE 제목·CUSTOMER_NAME 고객명·INQUIRY_NUMBER 문의번호, 미선택이면 셋 모두), `EC_ADMIN_REVIEW_PUBLISH_STATUS_LABELS`.

### 라벨 맵 key와 DTO enum

확인 기준에서 `EC_ADMIN_REVIEW_PUBLISH_STATUS_LABELS`를 뺀 모든 라벨 맵의 key는 `{{PATH:admin-ui:entities.ec-admin.api.dir}}`의 같은 영역 `*.dto.ts` enum schema(`ecAdmin*Schema`)의 값과 같고 순서도 같다. 실서버 Swagger에 연결된 영역은 입점 검수·아이템·주문·대시보드·카테고리·문의·리뷰다. 매출(`EC_ADMIN_SALES_*`, 매출 상위 판매자 `EC_ADMIN_SELLER_OPERATION_*`)만 임시 endpoint 계약이다(`{{PATH:admin-ui:entities.ec-admin.api.ec-admin-api}}` 머리 주석).

## 사용 기준

- 관리자 EC 응답의 상태 코드를 화면 값으로 바꿀 때는 mapper(`lib/*.model.ts`)에서 `ecAdmin*Status(code)`를 부른다. View에서 코드로 색을 다시 정하지 않는다.
- 필터 선택지는 controller에서 `ecAdminOptions(LABELS)`로 만든다. 페이지 크기 선택지는 `EC_ADMIN_PAGE_SIZE_OPTIONS`를 쓴다.
- 값이 의미가 없는 경우는 매핑하지 않고 `null`을 준다. View는 "-"로 그린다. 예: 검수 승인 전 아이템의 판매 상태.
- 카테고리는 enum이 아니다. 응답의 카테고리 이름을 그대로 표시하고, 필터 선택지는 관리자 Swagger `GET /admin/ec/metadata` 응답으로 만든다. 고정 카테고리 라벨 맵을 다시 두지 않는다.
- 판매자 센터(`ec-seller`) 코드는 이 파일을 import하지 않는다. 판매자 쪽은 `{{PATH:admin-ui:features.ec-seller.model.ec-display}}`를 쓴다.

아이템 mapper(`{{PATH:admin-ui:pages.ec-admin-item.lib.ec-admin-item-model}}`)와 controller의 사용 예다.

```ts
// mapper: 검수 승인 전에는 판매 상태를 매핑하지 않는다
const toSaleStatus = (dto: Pick<EcAdminItemRowDto, "reviewStatus" | "saleStatus">) =>
  dto.reviewStatus === "APPROVED" ? ecAdminItemSaleStatus(dto.saleStatus) : null;

// controller의 필터 선택지
const REVIEW_STATUS_OPTIONS = ecAdminOptions(EC_ADMIN_ITEM_REVIEW_STATUS_LABELS);
```

```tsx
// View: controller가 준 값을 그대로 그린다
<StatusBadge status={status.code} label={status.label} color={status.tone} variant="compact" />
```

## 수정할 때 지킬 규칙

- 라벨 맵 key는 entity DTO enum schema와 같아야 한다. 코드를 더하거나 뺄 때는 해당 `*.dto.ts` enum과 함께 고친다. 매출 영역을 실서버에 연결할 때 매출 두 맵도 Swagger enum으로 교체한다.
- 라벨·tone은 사용자 확정 값이다(예: 품절 `neutral`). 임의로 바꾸지 않는다.
- tone은 `StatusBadgeColor`에 있는 값만 쓴다. 새 색이나 class를 만들지 않는다.
- 사용처가 없어진 맵·함수는 지우고, 지운 이름을 아래 "없어진 이름" 표와 테스트의 부재 단언에 더한다.
- 판매자 센터 코드에서 import하지 않는다.

## 없어진 이름

아래 이름은 관리자 EC를 Swagger 계약에 맞추며 지웠고, 테스트가 남아 있지 않음을 단언한다. 다시 만들지 않는다.

| 없어진 이름 | 대체 |
| --- | --- |
| `EC_ADMIN_SELLER_CATEGORY_LABELS`, `ecAdminSellerCategoryColor` | 카테고리 이름은 응답 값, 선택지는 `GET /admin/ec/metadata`, 알약 색은 `ecAdminCategoryBadgeColor` |
| `EC_ADMIN_REJECT_REASON_LABELS` | 없음(옛 거절 사유 선택지) |
| `EC_ADMIN_ITEM_STATUS_LABELS`, `ecAdminItemStatus` | 검수 상태 `EC_ADMIN_ITEM_REVIEW_STATUS_LABELS`·`ecAdminItemReviewStatus`와 판매 상태 `EC_ADMIN_ITEM_SALE_STATUS_LABELS`·`ecAdminItemSaleStatus`로 나뉘었다 |
| `EC_ADMIN_ITEM_GENDER_LABELS`, `EC_ADMIN_ITEM_CURRENCY_LABELS`, `EC_ADMIN_ITEM_CURRENCY_UNITS`, `EC_ADMIN_ITEM_SALE_ENV_LABELS`, `formatEcAdminItemPrice` | 대응 필드가 Swagger에 없다. 금액은 원 단위 숫자로 받아 View가 `~/widgets/ec`의 `formatWon`으로 표시한다 |
| `EC_ADMIN_ORDER_CANCEL_REASON_LABELS`, `EC_ADMIN_ORDER_REFUND_METHOD_LABELS` | 없음(주문 취소·환불 API 없음) |

## 함께 고칠 테스트

- `{{PATH:admin-ui:tests.ec-admin-controllers-test}}`: 라벨·tone 기대값, 아이템 검수·판매 상태와 주문 배송 상태 맵 key와 DTO enum(`.options`)의 일치, 위 "없어진 이름"의 부재, 카테고리 알약 색 순환, View 표시(품절 뱃지 `data-color="neutral"`).
- `{{PATH:admin-ui:tests.ec-boundary-test}}`: 관리자·판매자 영역 사이 import 금지.
- View·mapper 쪽 사용 규칙은 admin-ui `reference/components`의 관리자 EC 공용 widget 문서(`component-widgets-ec-admin`)를 함께 본다.
