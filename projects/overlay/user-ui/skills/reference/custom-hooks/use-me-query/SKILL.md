---
name: hook-use-me-query
description: {{PROJECT_NAME}}의 로그인 사용자 조회(GET /me) query hook useMeQuery와 응답 계약 meSchema·MeDto. 다른 도메인에서 사용자 실명(name)·닉네임(nickname)을 읽거나 /me 응답 schema를 고칠 때 사용.
---

# `useMeQuery`와 `/me` 응답 계약(`meSchema`·`MeDto`)

2026-12-15 user-ui `sy-main` `bedf450`에서 확인했다(`name` 추가 `21814b1`, 명세 정리 `14ec314`, `nickname` null 허용 `b0b1986`). 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

코드는 시민참여 feature 안에 있고 공용 위치로 옮기지 않았다. 다른 도메인(아산시민증)이 feature 공개 경계의 `useMeQuery`로 함께 쓰므로 공용 자산으로 문서화한다.

## 경로와 공개 경계

| 항목 | 경로 | 공개 경계 |
| --- | --- | --- |
| query hook `useMeQuery` | `{{PATH:user-ui:features.citizen-participation.hook.useCitizenParticipationQueries}}` | `import { useMeQuery } from "~/features/citizen-participation";` |
| schema·타입 `meSchema`, `MeDto` | `{{PATH:user-ui:features.citizen-participation.api.me.me-dto}}` | 도메인 내부(feature index로 공개하지 않는다) |
| transport `meApi(client).getMe(signal?)` | `{{PATH:user-ui:features.citizen-participation.api.me.me-api}}` | 도메인 내부 |
| parser `parseMe` | `{{PATH:user-ui:features.citizen-participation.api.http.citizenParticipation-parser}}` | 도메인 내부 |
| query key `citizenParticipationKeys.me()` | `{{PATH:user-ui:features.citizen-participation.model.queryKeys}}` | 도메인 내부 |
| MSW handler `http.get("*/me")` | `{{PATH:user-ui:features.citizen-participation.mocks.handlers}}` | 도메인 mock |

다른 도메인은 `useMeQuery`만 feature 공개 경계로 import한다. schema·parser·transport·query key를 직접 import하지 않는다.

## 계약

```ts
// GET /me — UserMeResponse.
export const meSchema = z.object({
  publicId: z.uuid(),
  nickname: z.string().nullable(),
  createdAt: z.iso.datetime(),
  name: z.string().nullish(),
});
export type MeDto = z.infer<typeof meSchema>;
// => { publicId: string; nickname: string | null; createdAt: string; name?: string | null | undefined }

export const useMeQuery = () =>
  useQuery({
    queryKey: citizenParticipationKeys.me(),
    queryFn: ({ signal }) => meClient.getMe(signal).then(unwrapApiResult).then(parseMe),
  });
```

- `useMeQuery`는 인자·옵션이 없다. 반환은 TanStack Query 결과이고 `data`는 `MeDto`다. query key는 `citizenParticipationKeys.me()` 하나라서 쓰는 도메인이 모두 같은 캐시를 공유한다.
- `GET /me`는 인증이 필요하다(`customConfig`, `authRequired: true`). 응답 envelope을 시민참여 feature의 `unwrapApiResult`로 벗긴 뒤 `parseMe`(`meSchema.parse`)로 검증한다. 검증 실패는 query 오류다.
- `nickname`: 키는 필수이고 값은 문자열 또는 `null`이다. 닉네임은 가입이 아니라 캐릭터를 만들 때 저장되므로 캐릭터가 없는 계정은 `null`일 수 있다. 키가 없으면 parse 오류다. 빈 문자열도 통과한다.
- `name`: API 명세의 `UserMeResponse.name`(실명)이다. 키 없음·`null`·문자열을 모두 통과하고 문자열이 아닌 값(예: 숫자)은 parse 오류다. 빈 문자열·공백도 schema는 통과시키므로 표시 여부는 소비자가 정한다.
- `nickname`과 `name`은 의미가 다르다(닉네임 대 실명). 서로 대체하지 않는다.
- `meApi`에는 `getMe`, `getMeActivity`, `getMeActivitySummary`만 있다. 내 활동 두 API는 `/me/citizen/activities` 계열로 이 문서의 대상이 아니다.
- 회원 탈퇴의 `DELETE /me`(`{{PATH:user-ui:features.withdraw.api.withdraw-api}}`의 `WITHDRAW_ME_ENDPOINT`)는 같은 경로의 다른 API다. 이 schema·hook과 묶지 않는다.
- MSW 기본 응답은 `nickname: "아산시민"`, `name: "홍길동"`이다. 두 값을 다르게 두어 두 필드를 혼동하면 테스트가 잡게 한다.

## 사용처

확인 시점의 화면 사용처는 아산시민증 하나다. 시민참여 안에서는 export만 하고 쓰지 않는다. 다시 셀 때: `git grep -n "useMeQuery" -- src`.

| 도메인 | 경로 | 쓰는 필드와 처리 |
| --- | --- | --- |
| 아산시민증 | `{{PATH:user-ui:features.citizen-card.hook.useCitizenCardController}}` | `name`만 쓴다. 앞뒤 공백을 지우고 비면 `null`(이름 자리 비움). `nickname`이 `null`이어도 화면은 `success`다. 받은 data가 있으면 재조회가 실패해도 `success`를 유지한다 |

```ts
import { useMeQuery } from "~/features/citizen-participation";

const { status, data } = useMeQuery();
const holderName = data?.name?.trim() || null;
```

## 수정 규칙

- `name`의 `nullish` 허용을 필수로 좁히지 않는다. null 필드를 생략하는지 명세만으로 정하지 못했으므로 서버 동작을 확인하고 사용자 결정을 받은 뒤에만 바꾼다.
- `nickname`을 다시 `z.string()`으로 좁히지 않는다. 캐릭터가 없는 계정의 `/me`가 parse 오류가 된다.
- 필드를 더하거나 이름을 바꾸면 위 사용처와 MSW fixture를 함께 확인한다. 명세에 없는 필드를 fixture로 확정하지 않는다.
- `/me` 코드를 시민참여 밖의 공용 위치로 옮기는 것은 별도 결정이다. 옮기면 이 문서의 경로·공개 import를 모두 갱신한다.
- 서버 오류 알림은 전역 `ApiErrorDialogBridge`가 맡는다. 소비자가 같은 오류를 다시 띄우지 않는다.

## 함께 고칠 테스트

- `{{PATH:user-ui:features.citizen-participation.api.http.citizenParticipation-api-test}}`: `/me` 요청 경로, 명세 필드가 없는 응답 거부, `name` 있음·`null`·없음·숫자, `nickname` `null` 허용과 키 없음 거부
- `{{PATH:user-ui:features.citizen-participation.mocks.handlers-test}}`: `*/me` 기본 응답(`name` 포함)
- `{{PATH:user-ui:features.citizen-card.hook.useCitizenCardController-test}}`: `name` 매핑(있음·공백·없음·null), `nickname` `null`, 실패, data 보유 중 재조회 실패
