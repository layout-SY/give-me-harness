---
name: util-response-schema-parse
description: admin-ui의 API 응답 zod schema 검증 helper. 응답 parser 안에서 schema.parse 대신 parseResponseSchema(schema, data)를 써서 개발 모드·테스트에서는 엄격하게 검증하고 운영 빌드에서는 실패해도 받은 값을 그대로 넘긴다. admin-ui 응답 parser를 새로 쓰거나 고칠 때 사용. user-ui에는 없다.
---

# 응답 schema 검증 helper(admin-ui)

2026-12-10 admin-ui `sy-main` `34e0190`(응답 검증 완화 `b5d3b82`, 병합 `6972abc`)에서 확인했다. **admin-ui 전용**이다. user-ui에는 이 helper와 예외가 없으므로 user-ui 응답 parser는 [전송 계약](../../../recipe/api-authoring/references/transport-contracts.md)의 기본 규칙을 따른다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

이 helper는 전송 계약 "Query 캐시나 UI 모델에 들어가기 전 정확히 한 검증 경계"의 admin-ui 예외(전송 계약의 "응답 검증의 환경 예외")를 구현한다. 사용자 요청("zod 검사는 개발 버전에서만")에 따른 결정이다.

## 대상

- 구현: `{{PATH:admin-ui:shared.api.common.api-result.response-schema-parse}}`
- 공개 export: `{{PATH:common:shared.api.common.api-result-barrel}}`(barrel)
- 테스트: `{{PATH:admin-ui:tests.response-schema-parse-test}}`(8건), `{{PATH:admin-ui:tests.api-result-parse-test}}`

## 공개 import

```ts
import { parseApiResult, parseResponseSchema } from "~/shared/api/common/api-result";
```

- 엔티티 코드는 barrel에서만 가져온다. `api-result/response-schema.parse` 파일을 직접 import하지 않는다.
- 공개 계약은 `parseResponseSchema`와 `createResponseSchemaParser` 두 개다. 옵션·반환 타입(`ResponseSchemaParserOptions`, `ResponseSchemaParser`)은 구현 파일에서만 export하고 barrel에는 내보내지 않는다.

## 인자·반환값·동작 계약

| 함수 | 시그니처 | 동작 |
| --- | --- | --- |
| `createResponseSchemaParser` | `({ strict: boolean }) => <TSchema extends z.ZodType>(schema: TSchema, data: unknown) => z.output<TSchema>` | 모드를 주입받아 검증 함수를 돌려준다. `strict`는 필수다 |
| `parseResponseSchema` | `<TSchema extends z.ZodType>(schema: TSchema, data: unknown) => z.output<TSchema>` | 기본 인스턴스. `createResponseSchemaParser({ strict: import.meta.env?.DEV !== false })` |

- 엄격 모드(`strict: true`): `schema.parse(data)`와 같다. 실패하면 그 ZodError를 그대로 throw한다. 감싸는 `parseApiResult`·`parseApiResponse`가 ZodError에 요청 method·경로를 연결하고 `toApiFailure`가 `client-contract`/`zod`로 분류한다.
- 완화 모드(`strict: false`): `schema.safeParse(data)`가 성공하면 변환 결과를, 실패하면 **받은 `data`를 그대로**(같은 참조) 돌려준다. throw하지 않고 console·진단 기록도 하지 않는다. 실패 건에서는 schema의 변환(ID 숫자↔문자열, `null`→`undefined` 등)이 빠진 원본이 parser 매핑으로 넘어간다.
- 기본 인스턴스의 모드:

  | 실행 환경 | `import.meta.env?.DEV` | 모드 |
  | --- | --- | --- |
  | 로컬 `npm run dev`, Vite SSR 테스트 서버(기본 `NODE_ENV`) | `true` | 엄격 |
  | tsx로 읽는 node 테스트(`import.meta.env` 없음) | `undefined` | 엄격 |
  | `vite build` 결과물(dev·production 배포 모두) | `false`(빌드 때 상수로 치환) | 완화 |

- helper는 요청 정보를 다루지 않는다. 항상 `parseApiResult(parser)`가 감싸는 parser 안에서 호출한다.

## 사용 기준

- 쓰는 곳: API **응답** body를 검증하는 parser(`*.parser.ts`, dto의 `parseXxx`, query·mutation options의 inline parser, 직접 axios 경로의 응답 검증).
- 응답 parser를 새로 쓰거나 고칠 때 `schema.parse(data)`를 직접 쓰지 않는다. ESLint 규칙은 없고 이 문서·전송 계약·리뷰 점검표와 아래 정적 점검으로 막는다.
- 쓰지 않는 곳(모든 환경에서 엄격 또는 기존 동작 유지):

  | 분류 | 위치 | 이유 |
  | --- | --- | --- |
  | 로그인 응답 | `{{PATH:admin-ui:entities.auth.api.auth-dto}}`의 `parseSignInPayload`(`signInEnvelopeSchema.parse`) | `code: "SUCCESS"` 확인과 운영 `accountType` 필수를 schema가 맡는다. 완화하면 성공이 아닌 envelope나 계정 구분 없는 토큰이 로그인 성공으로 처리될 수 있다 |
  | 업무 실패 data `safeParse` | `{{PATH:admin-ui:entities.ec-seller.api.ec-seller-dto}}`, `{{PATH:admin-ui:entities.hackathon.api.hackathon-parser}}`, `{{PATH:admin-ui:entities.event.api.roulette-coupon.roulette-coupon-parser}}` | 400 `CustomException.data`의 field·행 오류 목록을 읽고 실패하면 빈 값을 쓴다. 지금도 throw하지 않는다. helper로 바꾸면 엄격 모드에서 throw가 생긴다 |
  | 요청 query·payload·경로 ID·라우트 ID `.parse`, query `enabled` 판정 `safeParse` | entities의 `*.api.ts`·`*.dto.ts` 요청 변환, `*-query-options.ts`, `query-keys.ts`, `use-*-query.ts` | 요청 쪽이다. 완화하면 잘못된 요청이 서버로 간다 |
  | 폼·URL query·route state·localStorage·선택 key·날짜 판정 | pages·widgets·features 계층, `kst-date.util.ts`, `date-picker.value.ts` | 응답 검증이 아니다 |
  | 내부 실패 객체 판정 | `api-failure.ts`의 `isApiFailure` | 응답 검증이 아니다 |
  | MSW handler | mocks | mock의 요청 parse |

- 같은 schema가 요청과 응답에 함께 쓰이면 helper로 바꾸지 않고 두 schema로 나눌지 먼저 확인한다(`34e0190`에는 해당 사례가 없다).
- 이름만으로 판단하지 않는다. 이름에 `Response`가 없는 응답 schema가 있다(EC 응답 schema, 예: `ecAdminDashboardSchema`). parse의 입력이 API 응답 body인지로 정한다.

## 사용처

- `34e0190` 기준 entities 32 slice, 58개 파일, 호출 178곳이다. slice `api/`의 parser·dao `*.api.ts`·EC metadata dto와 slice `model/`의 EC query·mutation options에 있다. pages·widgets·features·app과 helper 정의 밖의 shared에는 호출이 없고, 모든 import가 barrel 경로다.
- `parseApiResult` 밖의 경로(엄격 모드 ZodError에 요청 정보가 연결되지 않는다):
  - menus: `menus.parser.ts`의 `parseMenuList`·`parseMyMenuList`를 `menus.api.ts`가 직접 호출한다.
  - dao 7개 파일 10곳: 결과를 버리는 검증 전용 문장이다. 직접 axios 경로 7곳과 `ApiResult` `.then` 경로(dao discussion api) 3곳.
- 응답 변환이 있는 schema(숫자 ID → 문자열: video·items·event·users, 문자열 ID → 숫자: news, mutation `null` → `undefined`: npcs·tutorials)는 완화 모드 실패 건에서 변환이 빠진다.

## 사용 예시

```ts
// 함수형 parser(npcs)
export const parseNpcList = (value: unknown): NpcListResponseDto => parseResponseSchema(npcListResponseSchema, value);

// 문장 + 매핑(cp-notice)
const parsed = parseResponseSchema(cpNoticeListResponseSchema, response);

// nullable·inline zod 체인: 식 전체가 첫 인자다(items)
export const parseItemDetail = (data: unknown): ItemDetailResponseDto | null => parseResponseSchema(itemDetailResponseSchema.nullable(), toNullableData(data));
export const parseItemTextResponse = (data: unknown): string | null => parseResponseSchema(z.string().nullable(), toNullableData(data));

// query options의 inline parser(ec-admin)
queryFn: ({ signal }) => ecAdminApi.dashboard(signal).then(parseApiResult((data) => parseResponseSchema(ecAdminDashboardSchema, data))),

// 결과를 버리는 검증 문장은 문장 형태를 유지한다(dao)
parseResponseSchema(pageResponseSchema, data);
if (result.success) parseResponseSchema(pageResponseSchema, result.data);
```

- import는 barrel 한 줄이다. 같은 모듈의 타입 import가 있으면 합친다: `import { parseResponseSchema, type ApiResult } from "~/shared/api/common/api-result";`

## 수정할 때 지킬 규칙

- 기본 인스턴스 판정식은 `import.meta.env?.DEV !== false`를 유지한다.
  - optional chaining을 빼면 barrel을 읽는 tsx 테스트가 `TypeError`로 깨진다(tsx는 `import.meta.env`를 정의하지 않는다).
  - `?? false`로 바꾸면 tsx 실행이 완화돼 ZodError를 기대하는 기존 테스트가 깨진다.
  - `VITE_ENVIRONMENT`로 바꾸지 않는다. dev 배포도 production 빌드라 완화 대상이다.
- 엄격 모드는 `schema.parse` 결과·예외를 바꾸지 않는다(감싸거나 새 오류로 바꾸지 않는다). 바꾸면 `parseApiResult`의 ZodError 판정과 실패 분류가 어긋난다.
- 완화 모드의 출력 타입 단언(`data as z.output<TSchema>`)은 helper 안 한 곳에만 둔다. 호출부에서 단언을 더하지 않는다.
- 운영 기록(console·진단)을 더하려면 사용자 결정이 필요하다(현재 결정: 기록하지 않음).
- 예외 범위를 넓히거나 줄이면 전송 계약의 "응답 검증의 환경 예외"와 이 문서를 함께 고친다.

## 위험과 되돌리기

- 운영에서 검증되지 않은 응답이 Query 캐시와 화면 모델에 들어간다. 실패 건에서는 schema 변환이 빠져 문자열/숫자 ID 불일치로 선택·비교·라우팅이 어긋나거나 화면이 잘못된 타입을 받아 렌더 예외가 날 수 있다. 매핑 중 예외는 그 조회만 오류(`client-contract`/`request-setup`, 오류 창 없음)가 된다.
- 실패는 지금도 오류인 응답에서만 생긴다. 검증에 성공한 응답의 결과는 모든 환경에서 같다.
- 운영 기록이 없어 dev·production 배포 환경에서는 계약 불일치를 알아채기 어렵다. 로컬 `npm run dev`와 테스트에서만 오류로 드러난다.
- 되돌리기(모두 코드 변경이며 Git 작업은 사용자 승인):
  1. 운영에서도 엄격: 기본 인스턴스를 `createResponseSchemaParser({ strict: true })`로 바꾸고 helper 테스트의 운영 연결 기대값, 이 문서, 전송 계약 예외 절을 고친다. 호출부는 그대로 두어도 `schema.parse`와 같다.
  2. 특정 응답만 엄격: 그 parser를 `S.parse(v)`로 되돌리고 위 "쓰지 않는 곳"과 아래 정적 점검 1번의 제외 패턴에 더한다.
  3. 전체 제거: 호출부 58개 파일을 `S.parse(v)`로 되돌리고 helper·barrel export·테스트를 지운다. 중앙의 이 문서, 경로 등록부 항목, 전송 계약 예외 절도 함께 지운다(등록 경로가 사라지면 중앙 audit가 실패한다).

## 함께 고칠 테스트와 테스트 방법

- `{{PATH:admin-ui:tests.response-schema-parse-test}}`(8건): 엄격·완화 주입, `parseApiResult` 통합(요청 연결·`client-contract`/`zod`, 완화 시 reject 없음), tsx 기본 인스턴스(엄격), 운영 연결(`NODE_ENV=production`으로 만든 Vite 서버의 기본 인스턴스가 완화).
  - 운영 연결은 서버를 만드는 동안만 `process.env.NODE_ENV="production"`으로 두고 `finally`에서 복원한다. `createServer({ mode: "production" })`만으로는 `DEV`가 바뀌지 않는다.
  - 한 테스트 파일에서 Vite 서버는 하나만 연다(둘을 함께 열면 종료 때 SIGSEGV가 간헐적으로 난다).
- `{{PATH:admin-ui:tests.api-result-parse-test}}`: `parseApiResult`·`parseApiResponse`의 요청 연결 계약.
- ZodError·`client-contract`를 기대하는 기존 도메인 계약 테스트는 개발·tsx 실행에서 엄격이므로 수정 없이 통과해야 한다.
- 실행:
  - helper 계약: `node --test --test-concurrency=1` 뒤에 위 두 테스트 파일을 넘긴다.
  - 바꾼 slice의 계약: 테스트 폴더에서 `entities/<slice>` 문자열로 찾은 파일. dao는 테스트의 경로 문자열이 `dao/api/...`라 이 검색에 걸리지 않으므로 `{{PATH:admin-ui:tests.logic-api-contract-test}}`를 함께 실행한다.
  - 전체: `npm test`. Vite SSR 테스트 파일이 종료 단계에서 SIGBUS·SIGSEGV로 파일 단위 실패할 때가 있다(환경). 그 파일을 단독으로 다시 실행해 판정한다.
  - 빌드: `npm run build` 뒤 `dist/assets`에서 `import.meta.env` 문자열이 나오지 않아야 한다(판정식이 상수로 접혔는지).
- 정적 점검(새 응답 parser가 helper를 우회하지 않았는지, 요청 schema가 helper로 바뀌지 않았는지. 저장소 루트에서 실행, `34e0190`에서 모두 0줄):

  ```sh
  # 1. 직접 응답 .parse: 0줄이어야 한다(로그인 signInEnvelopeSchema는 제외 패턴)
  grep -rnoE '[A-Za-z0-9_)]+\.parse\(' src/entities | grep -vE '(Query|Request|Id|Type|Action|Memo|Stage)Schema\.parse\(|signInEnvelopeSchema\.parse\(|Date\.parse\('
  # 2. 여러 줄 체인의 .parse: 0줄
  grep -rnE '^\s*\.parse\(' src/entities
  # 3. 요청 schema의 helper 오치환: 0줄
  grep -rnE 'parseResponseSchema\([A-Za-z0-9_]*(Query|Request|Id|Type|Action|Memo|Stage)Schema' src/entities
  ```

  - 이름 규칙에 기대는 보조 점검이다. 위 접미사로 끝나는 응답 schema나 접미사가 없는 요청 schema가 새로 생기면 걸러지지 않는다. 결과가 나오면 parse 입력이 응답 body인지 직접 확인한다.

## 중앙 등록

- 세션 초안: admin-ui `관리자-목록-파싱-보정`(작업 `api-parse-dev-only`, 2026-12-09)의 `unknown/shared-asset-skills/response-schema-parse/SKILL.md`와 `unknown/policy-exception-response-validation.md`.
- 2026-12-10 `sy-main` `34e0190`에서 helper 계약, 사용처 수, 제외 위치, 정적 점검 0줄을 다시 확인해 등록했다. `6972abc` 뒤 병합된 video 작업은 응답 parse를 더하지 않았다. 초안의 치환 묶음별 표와 줄 번호는 넣지 않았다.
