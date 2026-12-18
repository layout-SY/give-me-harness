---
name: util-required-fields
description: user-ui에서 zod object schema의 최상위 필드마다 필수 여부를 파생하는 공용 util `getRequiredFields`와 schema 모듈의 필수 맵(`*_REQUIRED`) 관례. 폼 라벨의 필수 `*`·`aria-required` 값을 연결하거나, 폼·요청 schema의 필수/선택 규칙을 바꿀 때 사용. admin-ui에는 없다.
---

# 필수 필드 파생(user-ui)

2026-12-17 user-ui `sy-main` `7c29ee6`(DTO 필수/선택 반영 `dto-required-fields` 병합)에서 확인했다. **user-ui 전용**이다. admin-ui에는 이 파일이 없으므로 같은 자산이 있다고 가정하지 않는다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

결정 근거는 user-ui 작업 `dto-required-fields`의 결정이다. 필수 규칙의 출처는 zod schema 하나이고, 폼은 schema에서 파생한 값을 공용 컴포넌트의 `required`와 입력의 `aria-required`로 넘긴다. 다른 값에 따라 필수가 되는 조건부 필수도 schema의 refine에서 판정한다.

## 경로와 공개 import

- 파일: `{{PATH:user-ui:shared.lib.validation.required-fields}}`
- 진입점: `{{PATH:user-ui:shared.lib.validation.index}}`(barrel. 이 함수만 다시 export한다)
- 테스트: `{{PATH:user-ui:shared.lib.validation.required-fields-test}}`(대상 옆)

```ts
import { getRequiredFields } from "~/shared/lib/validation";
```

## 계약

| export | 시그니처 | 동작 |
| --- | --- | --- |
| `getRequiredFields(schema, values?)` | `<S extends z.ZodObject<z.ZodRawShape, z.core.$ZodObjectConfig>>(schema: S, values?: { readonly [K in keyof z.input<S>]?: unknown }) => Readonly<Record<keyof z.input<S>, boolean>>` | schema `shape`의 최상위 key마다 `true`(필수)·`false`(선택)를 돌려준다 |

- 받는 schema: `z.object`, `z.strictObject`, 그리고 그 결과에 `.refine()`·`.superRefine()`·`.extend()`·`.omit()`을 단 object. union·배열 루트는 타입 오류다.
- 정적 판정(항상): field schema가 빈 값 후보 `undefined`·`null`·`""`·`[]`(파일 안 상수 `EMPTY_VALUE_CANDIDATES`)를 **모두** 거부하면 필수, 하나라도 통과시키면 선택이다.
  - 필수: `min(1)`, `trim().min(1)`, 빈 문자열을 거부하는 `refine`·`regex`, enum, literal, number, boolean, `nullable().pipe(non-null)`, `literal("").or(enum).refine(값 !== "")`, `min(1)` 배열.
  - 선택: `.optional()`·`.nullable()`·`.nullish()`, 최소 길이 없는 `z.string()`·`trim().max()`, 최소 길이 없는 배열, `transform`만 있는 string.
- 조건부 판정(`values`를 넘길 때만): 정적으로 선택인 key를 `values`에서 빈 값 후보로 바꿔 object 전체를 `safeParse`한다. 모든 후보에서 `issue.path[0]`이 그 key인 issue가 나오면 필수다.
  - object 수준 `refine`·`superRefine`이 `path: [key]`를 지정해야 판정된다. path가 없으면 선택이다.
  - zod 4는 shape에 형식 오류(`invalid_type`처럼 계속할 수 없는 issue)가 있으면 object refine을 실행하지 않는다. 그때는 선택이다(예: 신고 사유가 `null`이면 상세 사유는 선택). 다른 필드의 `min`·`max`·`regex` 같은 check issue는 refine 실행을 막지 않는다.
- 중첩 object·배열 항목은 재귀하지 않는다. 점 경로는 지원하지 않는다. 항목 규칙은 하위 object schema(예: 설문 응답 항목 `surveyAnswerSchema`)를 따로 넘긴다.
- zod 공개 API(`shape`, `safeParse`, `z.safeParse`)만 쓴다. `_zod.def` 같은 내부 구조는 읽지 않는다.
- 여러 key를 한 라벨로 묶는 화면은 호출부가 OR로 합친다(예: EC 주소 묶음 `EC_SHIPPING_FORM_REQUIRED.zipCode || EC_SHIPPING_FORM_REQUIRED.address`).

### 판정 기준 밖 사례(테스트로 고정)

| schema | 결과 | 이유 |
| --- | --- | --- |
| `z.string().min(1).default("")` | 선택 | `undefined`일 때 안쪽 검증 없이 기본값을 돌려준다 |
| `z.string().min(1).catch("")` | 선택 | 모든 후보를 통과시킨다 |
| `z.preprocess((v) => v ?? "", z.string().min(1))` | 필수 | 빈 값으로 바꾼 뒤 `min(1)`이 거부한다 |

- 빈 값을 허용하지만 업무상 필수인 schema(최소 길이 없는 `z.string()`)는 선택으로 판정된다. 맵 테스트가 서버 계약(DTO)의 필수/선택과 대조해 잡는다.
- async refine이 있는 schema는 `safeParse`가 예외를 던진다. 확인 기준의 대상 schema에는 없다.

## 사용 기준

- **schema 모듈이 맵을 상수로 export**한다. 이름은 `<폼·요청>_REQUIRED`이고 위치는 다음과 같다.
  - 폼 schema가 있는 화면: 그 폼 모듈(`features/<slice>/model/forms/*.ts`, EC는 `{{PATH:user-ui:features.ec.model.forms}}`)
  - 폼 schema가 없는 화면: 요청 schema가 있는 api dto 모듈(`features/<slice>/api/**/*.dto.ts`)
- 맵은 모듈을 불러올 때 한 번 계산한다. 조건부 판정은 hook에서 값이 바뀔 때 계산한다. React Compiler 환경이라 `useMemo`를 더하지 않는다.
- View는 같은 slice의 model·api에서 맵을 가져오고 이 util을 직접 부르지 않는다. 다른 feature의 맵은 page가 가져와 View prop으로 넘긴다(features 사이 import 금지).
- View 연결: `required={MAP.key}`처럼 boolean을 그대로 넘기고, `aria-required`는 `{...(MAP.key ? { "aria-required": true } : {})}`로 true일 때만 붙인다. JSX에 `required`·`aria-required` 리터럴을 남기지 않는다. 필수 `*` 표시는 user-ui 공용 컴포넌트 `FieldGroup`·`SectionBlock`의 `required`, 또는 `RequiredMark`(이 프로젝트 컴포넌트 카탈로그의 `component-required-mark`)가 그린다.
- 맵 상수는 `.ts` 모듈에 둔다. `.tsx` 컴포넌트 파일에서 상수를 export하면 react-refresh 경고가 난다.

```ts
// 폼 모듈(정적 판정)
export const PROPOSAL_FORM_REQUIRED = getRequiredFields(proposalFormSchema);

// hook(조건부 판정): 고르기 전 사유 null도 넘길 수 있다.
const isReportDetailRequired = getRequiredFields(commentReportRequestSchema, { category: reportReason, detail: reportDetail }).detail;
```

다음 용도에는 쓰지 않는다.

| 용도 | 쓰는 것 |
| --- | --- |
| 제출 검증(오류 메시지) | schema `safeParse`·zodResolver |
| 요청 body 변환 | 각 폼 모듈의 `to*Request` mapper |

## 사용처

| 도메인 | 파일 | 맵 |
| --- | --- | --- |
| 시민참여 제안 | `{{PATH:user-ui:features.citizen-participation.model.forms.proposalForm}}` | `PROPOSAL_FORM_REQUIRED` |
| 문의 | `{{PATH:user-ui:features.inquiry.model.forms.inquiryForm}}` | `INQUIRY_FORM_REQUIRED` |
| EC | `{{PATH:user-ui:features.ec.model.forms}}` | `EC_INQUIRY_FORM_REQUIRED`, `EC_SHIPPING_FORM_REQUIRED` |
| 해커톤 | `{{PATH:user-ui:features.hackathon.model.forms.dir}}`의 `hackathonApplyForm.ts`, `hackathonSubmitForm.ts` | `HACKATHON_APPLY_FORM_REQUIRED`, `HACKATHON_SUBMIT_FORM_REQUIRED` |
| 회의 예약 | `{{PATH:user-ui:features.meeting-reservation.model.forms.meetingReservationForm}}` | `MEETING_RESERVATION_FORM_REQUIRED`(schema는 비공개) |
| 인증 | `{{PATH:user-ui:features.auth.api.auth-dto}}` | `LOGIN_REQUEST_REQUIRED`, `SIGN_UP_REQUEST_REQUIRED` |
| 시민참여 신고 | `{{PATH:user-ui:features.citizen-participation.api.report.report-dto}}` | `COMMENT_REPORT_REQUEST_REQUIRED`(정적. 상세 사유는 아래 hook의 조건부 판정) |
| 시민참여 설문 | `{{PATH:user-ui:features.citizen-participation.api.survey.survey-dto}}` | `SURVEY_ANSWER_REQUIRED` |
| 회의 입장 | `{{PATH:user-ui:features.meeting.api.rooms.meetingRoom-dto}}` | `MEETING_CODE_REQUEST_REQUIRED` |
| 시민참여 신고(조건부) | `{{PATH:user-ui:features.citizen-participation.hook.useCitizenReport}}` | 맵 없음. `getRequiredFields(commentReportRequestSchema, { category, detail }).detail`을 반환값 `isReportDetailRequired`로 노출한다 |

- 맵을 화면에 연결한 View(util을 직접 부르지 않고 위 맵만 import한다)
  - EC: `EcCheckoutPage.tsx`(배송지), `EcInquiryWritePage.tsx`(문의 유형은 `SectionBlock` `required`)
  - 시민참여: `ProposalWritePage.tsx`, `ReportPopup.tsx`(사유만. 상세 사유는 hook 값을 prop `detailRequired`로 받는다), `SurveyDetailPage.tsx`(→ `SurveyLikertScale` prop `required`)
  - 문의: `InquiryWritePage.tsx`
  - 인증: `LoginPage.tsx`, `SignUpPage.tsx`
  - 해커톤: `HackathonApplyPage.tsx`(IDEA 제목·URL), `HackathonSubmitPage.tsx`(제목·URL)
  - 회의 예약: `MeetingReservePage.tsx`(`ReservationField` 6곳. 이용유형·테마는 → `SegmentedChoice` prop `required`)
  - 다른 feature의 맵을 쓰는 page: `{{PATH:user-ui:pages.meeting-reservation.ui.MeetingEntryRoute}}`가 `MEETING_CODE_REQUEST_REQUIRED.entryCode`를 가져와 `{{PATH:user-ui:features.meeting-reservation.ui.dir}}`의 `entry/RoomCodeEntryPage.tsx` prop `isCodeRequired`로 넘긴다(features 사이 import 없음).
- 확인 명령(View 연결): `git grep -l "_REQUIRED\." -- src`. 확인 기준 결과는 위 View·page 12개 파일이다. 맵 모듈은 맵을 정의만 하고 테스트는 맵을 import하지 않아 잡히지 않는다.
- 확인 명령(util 사용): `git grep -l "~/shared/lib/validation" -- src`. 확인 기준 결과는 12개 파일(맵 모듈 10, hook 1, 테스트 1)이다. util 자신과 barrel은 이 문자열을 담지 않아 잡히지 않는다.

## 수정할 때 지킬 규칙

- 빈 값 후보나 판정 기준을 바꾸면 위 맵이 모두 함께 바뀐다. 바꾸기 전에 사용처와 아래 테스트를 확인한다.
- zod를 올릴 때 조건부 판정(object refine 실행 조건)을 util 테스트로 다시 확인한다.
- 화면에서 필수 여부를 따로 적지 않는다. 필수/선택을 바꿀 때는 schema를 고치고 맵 테스트의 기대값을 서버 계약과 함께 고친다.
- 범용 옵션(점 경로, 재귀, 후보 변경 인자)을 더하지 않는다. 필요해지면 사용처와 계약을 먼저 확인받는다.
- features·pages·UI를 import하지 않는다. 의존 방향은 항상 사용처 → 이 파일이다.

## 함께 고칠 테스트

- util: `{{PATH:user-ui:shared.lib.validation.required-fields-test}}`(정적·조건부 판정과 위 판정 기준 밖 사례)
- 맵(서버 계약의 필수/선택과 대조): 시민참여 `proposalForm.test.ts`·`survey.api.test.ts`, 문의 `inquiryForm.test.ts`, EC `ec.api.test.ts`("EC 폼 검증"), 해커톤 `hackathonApplyForm.test.ts`(제출 폼 포함), 회의 예약 `meetingReservationForm.test.ts`, 인증 `auth.api.test.ts`, 회의 입장 `meetingRoom.api.test.ts`, 신고 `{{PATH:user-ui:features.citizen-participation.mocks.handlers-test}}`(조건부 포함)
- 조건부 판정 hook: 시민참여 `useCitizenReport.test.tsx`(사유별 `isReportDetailRequired`)
