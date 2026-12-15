---
name: util-api-page-response
description: admin-ui의 공용 목록 응답 envelope schema(PageResponseDto·createPageResponseSchema·createUnpagedListResponseSchema·pageResponseSchema). 목록 API 응답 DTO·parser를 만들거나 items/total/page/size 계약을 다룰 때 사용. user-ui에는 없다.
---

# 목록 응답 envelope(admin-ui)

2026-12-14 admin-ui `sy-main` `30bb23a`(목록 API 응답 전수 정리 `list-api-count-audit` 병합)에서 확인했다. **admin-ui 전용**이다. user-ui는 `ServerResponse`·`ApiResult` 정규화 경로를 쓰므로 같은 자산이 있다고 가정하지 않는다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

이 문서는 [전송 계약](../../../recipe/api-authoring/references/transport-contracts.md) "공통 응답 DTO 재사용" 표의 admin-ui `items/total/page/size` 행이 가리키는 자산의 사용 계약이다. 응답 검증 자체는 [응답 schema 검증](../response-schema-parse/SKILL.md)의 `parseResponseSchema`가 맡는다.

## 경로와 공개 import

- 구현: `{{PATH:admin-ui:shared.api.common.response-dto}}`(barrel 없음, 파일을 직접 import한다)

```ts
import { createPageResponseSchema, createUnpagedListResponseSchema, pageResponseSchema, type ApiResponseDto, type PageResponseDto } from "~/shared/api/common/response.dto";
```

## 계약

| export | 내용 |
| --- | --- |
| `ApiResponseDto<TData>` | 서버 공통 envelope `{ code, message, data }`. ApiClient가 해제하므로 `client.get<T>`의 `T`에는 `data` 안쪽 타입만 쓴다 |
| `PageResponseDto<TItem>` | 목록 payload `{ items: readonly TItem[], total, page, size }`(모두 `readonly`) |
| `createPageResponseSchema(itemSchema)` | 서버 페이지 목록 schema |
| `createUnpagedListResponseSchema(itemSchema)` | 페이지를 나누지 않는 전체 목록 schema. `createPageResponseSchema(itemSchema).extend({ size: 0 이상 정수 })` |
| `pageResponseSchema` | 항목 schema가 없는 기존 API의 페이지 메타만 검증하고 부가 필드를 보존한다(`createPageResponseSchema(z.unknown()).loose()`) |

| 필드 | `createPageResponseSchema` | `createUnpagedListResponseSchema` |
| --- | --- | --- |
| `items` | 배열, 항목마다 `itemSchema` | 같음 |
| `total` | 정수 0 이상 | 같음 |
| `page` | 정수 1 이상 | 같음 |
| `size` | 정수 **1 이상** | 정수 **0 이상**(빈 목록 `size: 0`) |
| 누락·`null`·`undefined` | 네 필드 모두 거부 | 같음 |
| 배열 최상위(`[...]`) | 거부 | 거부 |
| 부가 필드 | 버린다(strip). 도메인 schema가 `.extend`로 더한다 | 같음 |
| 출력 타입 | `PageResponseDto<z.output<TItemSchema>>`에 대입 가능 | 같음 |

- 두 factory 모두 `total`과 `page`·`size`의 관계(`size === total` 등)는 검증하지 않는다. 명세 설명이 없는 목록이 있어 추정으로 검증하지 않는다.
- `createUnpagedListResponseSchema`는 기존 factory를 감싼 것이다. 기존 factory의 `size` 양수 검증을 지키려고 원본은 고치지 않았다. 원본을 0 이상으로 완화하면 페이지 목록 49곳의 검증이 약해진다.

## 사용 기준

| 서버 목록 | 쓸 factory | 근거 |
| --- | --- | --- |
| `page`·`size` 요청 변수를 받는 서버 페이지 목록 | `createPageResponseSchema` | 요청 `size`가 양수라 응답도 양수다 |
| 요청 변수 없이 전체를 주고 빈 결과에서 `size: 0`을 주는 목록(명세 빈 예시 `{ items: [], total: 0, page: 1, size: 0 }`) | `createUnpagedListResponseSchema` | 예: `/maps/user-counts`, `/meeting/sessions`, 판매자 대시보드 `notices` |
| 항목 schema가 없는 기존 DAO API | `pageResponseSchema` | 메타만 검증, 부가 필드 보존 |

- 도메인마다 envelope schema를 복제하거나 `.extend({ size })`를 따로 붙이지 않는다(전송 계약 "복제하지 않는다").
- 응답 검증은 parser 한 곳에서 `parseResponseSchema(schema, data)`로 한다. 개발 모드는 strict(실패 시 ZodError), 운영 빌드는 실패 시 원본을 그대로 넘긴다.
- 명세가 분명하지 않으면 어느 factory인지 추정하지 않고 사용자에게 확인한다.

parser의 반환 형태는 화면이 개수를 쓰는지로 정한다.

| 목록 | parser 반환 | 공개 타입 |
| --- | --- | --- |
| 개수를 쓰지 않는 목록 | envelope을 검증한 뒤 `.items`만 돌려준다 | 배열 그대로. 운영 빌드에서 parse가 실패하면 원본의 `items`를 돌려준다(원본이 배열이면 `undefined`). 기존 "계약 불일치 시 원본 전달"과 같은 범주다 |
| 개수를 쓰는 목록 | envelope을 그대로 돌려준다. controller가 `total`을 개수 필드(`itemCount` 등)로 낸다 | `PageResponseDto<항목 DTO>`로 명시한다(`null` 허용이면 `\| null`) |
| `null`이 올 수 있는 목록 | `const page = parseResponseSchema(schema.nullable(), data === undefined ? null : data); return page === null ? null : page.items;` | 배열 `\| null` |
| 응답 schema 안의 목록 필드 | 필드 schema를 factory로 감싸고 응답 타입은 `z.infer`로 둔다(envelope 타입이 된다). 화면 mapper 인자는 `["필드"]["items"]`로 좁힌다 | 추론 |

- 공개 타입을 `z.infer`로 두던 목록은 schema가 envelope이 되면 타입도 envelope이 된다. 배열을 유지하려면 `{{PATH:admin-ui:entities.menus.api.menus-dto}}`처럼 배열 타입을 명시한다.
- envelope을 돌려주게 바꾼 entity의 다른 소비자는 `items`를 읽게 함께 고친다.
- API factory 제네릭은 `client.get<PageResponseDto<항목 DTO>>`처럼 `data` 안쪽 타입을 쓴다. `client.get<unknown>`을 쓰던 factory는 그대로 둔다.
- MSW handler는 `ApiResponseDto<PageResponseDto<T>>` 형태로 `{ items, total, page, size }`를 준다.

```ts
// DTO: 개수를 쓰지 않는 전체 목록(맵별 인원)
export const mapUserCountListResponseSchema = createUnpagedListResponseSchema(mapUserCountItemResponseSchema);
export type MapUserCountListResponseDto = readonly MapUserCountItemResponseDto[];

// parser: items만 돌려준다
export const parseMapUserCountList = (response: unknown): MapUserCountListResponseDto =>
  parseResponseSchema(mapUserCountListResponseSchema, response).items;
```

## 사용처

확인 기준(`30bb23a`)의 사용처다. 다시 셀 때는 아래 명령을 쓴다.

- `createUnpagedListResponseSchema`: `git grep -n "createUnpagedListResponseSchema(" -- src` 18줄(15개 파일, 모두 entity).
  - 개수를 쓰지 않는 목록(`.items` 반환): 빌보드, 문의 유형, 맵별 인원, 메뉴(`/menus`, `/me/menus`), 점검, 권한 카탈로그, 출석·룰렛 보상(`null`이면 `null`), VO 세션 참여자, 입점 신청 카테고리(query options의 inline parse), 판매자 대시보드 `notices`(늘 빈 목록, 화면 mapper는 `items`만 받는다)
  - 개수를 쓰는 목록(envelope 반환): 관리자 권한(`/roles`), 아이템 카테고리(`null` 허용), NPC(`/admin/npcs`, `/admin/npcs/all` 공용 parser. NPC 목록 controller의 `totalCount`는 `total ?? 0`), 튜토리얼, VO 현재 이용 현황(`/meeting/sessions`), 판매자 대시보드 `recentOrders`(`total`은 내려준 건수, 최대 5)
- `createPageResponseSchema`: `git grep -n "createPageResponseSchema(" -- src`에서 `response.dto.ts`를 뺀 49곳.
- `pageResponseSchema`: `{{PATH:admin-ui:entities.dao.api.dir}}` 아래 DAO 7개 파일.
- 개수를 쓰는 목록의 표 순번은 응답 `total`을 `Table`의 `itemCount`로 넘겨 매긴다. 방향은 admin-ui `reference/components`의 table 문서(`component-table`) 순번 규칙을 따른다.

## 수정할 때 지킬 규칙

- `createPageResponseSchema`의 `size` 양수 검증을 바꾸지 않는다. 페이지 목록 49곳과 `{{PATH:admin-ui:tests.common-response-contract-test}}`의 `size: 0` 거부 단언이 함께 바뀐다.
- `createUnpagedListResponseSchema`는 `createPageResponseSchema`를 감싸는 관계를 유지한다. 원본 필드 규칙을 바꾸면 두 factory가 함께 바뀐다.
- 두 factory 모두 `total`과 `size`의 관계를 검증하지 않는다. 검증을 더하려면 명세 근거와 사용자 확인이 필요하다.
- 부가 필드(`count`, `isPinnedCount` 등)는 도메인 schema에서 `.extend`로 더한다. 공용 factory에 넣지 않는다.

## 함께 고칠 테스트

- 공용 factory: `{{PATH:admin-ui:tests.common-response-contract-test}}`. `createPageResponseSchema`(메타 보존, `size: 0`·`page: 0` 거부), 페이지 목록 schema의 공통 필드 거부, `createUnpagedListResponseSchema`(빈 목록 `size: 0` 통과, 범위 밖·누락·`null`·배열 최상위 거부, 기존 factory의 `size: 0` 거부 유지)
- 도메인 parser: 각 도메인의 `*-contract.test.mjs`가 envelope 입력의 반환 형태(`items` 또는 envelope), 배열 입력·envelope 필드 누락·범위 밖 값 거부를 단언한다.
- query·controller: 각 도메인의 query·controller 테스트가 cache 형태(배열 또는 envelope)와 개수 필드(`itemCount` = 응답 `total`, 응답 전 `undefined`. NPC `totalCount`는 응답 전 0)를 단언한다.
- `{{PATH:admin-ui:tests.fixtures.me-menus-response-sample}}`(실제 `GET /me/menus` 응답 기록, `data`가 배열)은 고치지 않았다. 이 fixture를 쓰는 테스트는 parser를 거치지 않는다.
