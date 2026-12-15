---
name: util-author-name
description: user-ui에서 서버 응답의 작성자·보낸 사람·예약자 이름이 없을 때(null·빈 값·공백) 화면에 "미식별 작성자"를 보이는 공용 문구 상수와 판정 함수. 작성자 이름을 화면 모델로 옮기는 변환을 새로 쓰거나 고칠 때 사용. admin-ui에는 없다.
---

# 작성자 이름 표시(user-ui)

2026-12-14 user-ui `sy-main` `7189328`(작성자 계약 정리 `author-contract` 병합)에서 확인했다. 같은 날 `bedf450`(응답 빈 값 처리 `api-null-safety` 병합)에서 계약이 그대로인 것과 늘어난 사용처 3곳을 다시 확인했다. **user-ui 전용**이다. admin-ui에는 이 파일이 없으므로 같은 자산이 있다고 가정하지 않는다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

결정 근거는 user-ui 작업 `author-contract`의 계획 D1·D7·D9·D10·D13·D14다. 바탕 자산은 투표 댓글 지역 helper였고 이 자산으로 대체했다(아래 "대체한 자산").

## 경로와 공개 import

- 파일: `{{PATH:user-ui:shared.lib.utils.author-name-util}}`
- 테스트: `{{PATH:user-ui:shared.lib.utils.author-name-util-test}}`(대상 옆)

```ts
import { UNIDENTIFIED_AUTHOR_NAME, hasAuthorName, toAuthorDisplayName } from "~/shared/lib/utils/author-name.util";
```

## 계약

| export | 타입 | 동작 |
| --- | --- | --- |
| `UNIDENTIFIED_AUTHOR_NAME` | `"미식별 작성자"`(`const` 문자열 상수, 추론 타입은 리터럴) | 이름 없는 작성자의 화면 문구다. 이 문구의 리터럴은 src(테스트 제외)에서 이 파일에만 있다 |
| `toAuthorDisplayName(name)` | `(name: string \| null) => string` | `hasAuthorName(name)`이 `false`면 `UNIDENTIFIED_AUTHOR_NAME`을 돌려준다. 아니면 `name`을 원문 그대로 돌려준다(앞뒤 공백을 다듬지 않는다) |
| `hasAuthorName(name)` | `(name: string \| null) => boolean` | `name`이 `null`이거나 `trim()` 뒤 빈 값이면 `false`, 아니면 `true`다. 화면 문자열이 아니라 판정만 필요한 곳(공용 UI `AuthorBadge`)이 쓴다(D13) |

- `hasAuthorName`은 타입 술어(`name is string`)가 아니다. 공백만 있는 문자열에도 `false`를 돌려주므로 술어로 두면 else 쪽이 `null`로 잘못 좁혀진다. 판정 뒤 `name`을 `string`으로 써야 하면 `toAuthorDisplayName`을 쓰거나 호출부에서 `name !== null`을 함께 확인한다.
- `undefined`는 받지 않는다. 응답 키가 빠지는 것은 계약 위반이라 schema에서 실패한다(D7). 선택 속성의 값을 넘길 때는 호출부에서 `?? null`로 바꾼다.
- 기본값·옵션·대체 문구 인자는 없다. 작성자·회의 채팅 보낸 사람·회의 예약자 모두 같은 문구를 쓴다(D14). 필드별로 다른 문구가 필요해지면 이 계약을 바꾸는 별도 결정이 필요하다.
- 부수 효과가 없는 순수 함수다. 다른 모듈을 import하지 않는다.

## 사용 기준

- 서버 응답의 작성자 이름을 화면 문자열로 바꿀 때 **DTO→화면 모델 변환**(parser, presentation, page container의 변환식)에서 부른다. View 컴포넌트 안에서는 부르지 않는다. 예외는 API 변환을 거치지 않는 공용 UI `AuthorBadge`다.
- DTO schema는 Swagger 형태를 유지한다. 이름 필드는 `z.string().nullable()`로 받고 schema 단계에서 문구로 바꾸지 않는다.
- 응답에 작성자 필드가 아예 없는 화면(투표·토론 목록·상세, D10)은 `UNIDENTIFIED_AUTHOR_NAME`을 바로 넣는다.
- 이 판정을 변환마다 다시 쓰지 않는다(`name?.trim() ? name : "미식별 작성자"` 같은 식 금지). 판정만 필요하면 `hasAuthorName`을 쓴다.
- 다른 결정이 있는 이름 필드에는 쓰지 않는다. 예: 해커톤 신청 대표자 `nickname`은 null이면 `"-"`다(`{{PATH:user-ui:features.hackathon.model.hackathonApply-types}}` 7행).

```ts
import { UNIDENTIFIED_AUTHOR_NAME, toAuthorDisplayName } from "~/shared/lib/utils/author-name.util";

// 응답에 이름 필드가 있는 변환(예: 제안 목록, item은 GetProposalListItemDto)
const author = toAuthorDisplayName(item.author?.nickname ?? null);

// 응답에 작성자 필드가 없는 화면(예: 투표 상세)
const voteDetailAuthor = UNIDENTIFIED_AUTHOR_NAME;
```

## 사용처

| 도메인 | 파일 | 대상 필드 |
| --- | --- | --- |
| 시민참여 투표 댓글 | `{{PATH:user-ui:features.citizen-participation.api.http.citizenParticipation-parser}}`(`parseVoteCommentList`), `{{PATH:user-ui:features.citizen-participation.hook.useCitizenParticipationMutations}}`(투표 댓글 수정 `onSuccess`) | `authorName`(목록 parse, 수정 응답 캐시 반영). `toAuthorDisplayName` |
| 시민참여 토론 댓글 | `{{PATH:user-ui:features.citizen-participation.api.discussion.discussion-parser}}`(`parseDiscussionCommentList`) | `authorName`. `toAuthorDisplayName`. 등록 응답(`parseDiscussionComment`)은 null 그대로 둔다 |
| 공지 댓글 | `{{PATH:user-ui:pages.manage.model.noticePresentation}}`(`toNoticeCommentItem`) | `authorName` → `author`. `toAuthorDisplayName` |
| 시민참여 제안 | `{{PATH:user-ui:pages.citizen-participation.model.presentation}}`(`toProposalListItem`, `toProposalDetail`. 신고 대상 `toProposalReportTarget`은 상세 값을 따른다) | `author.nickname`(`author` null 포함). `toAuthorDisplayName(…author?.nickname ?? null)` |
| 시민참여 투표·토론 | `{{PATH:user-ui:pages.citizen-participation.model.presentation}}`(`toVoteListView`, `toDiscussionListItem`, `toVoteDetail`, `toDiscussionDetail`) | 응답에 작성자 필드가 없음(D10). 상세·토론 목록은 `UNIDENTIFIED_AUTHOR_NAME`, 투표 목록 공통 변환은 `toAuthorDisplayName(author ?? null)`(MSW 전용 content 변환의 이름도 같은 판정). 토론 상세 미수신 placeholder(`useDiscussionDetailController.ts`)는 빈 값 그대로(D16) |
| 회의 채팅 | `{{PATH:user-ui:pages.meeting-reservation.ui.MeetingEntryRoute}}`(page container의 `chatMessages` 변환식) | `senderName`(DTO `meetingMessageSchema`는 `z.string().nullable()`, 목록 GET·POST 응답 공통) → `RoomChatMessage.senderName`. `toAuthorDisplayName`(같은 문구, D14) |
| 회의 예약 | `{{PATH:user-ui:features.meeting-reservation.api.meetingReservationRead-parser}}`(`parseMeetingReservationList`, `parseMeetingReservationDetail`) | `reserverName`(DTO `reservationFields`는 `z.string().nullable()`, 목록·상세·예약 신청 응답 공통. 예약 신청 parse는 이 필드를 읽지 않는다). `toAuthorDisplayName`(같은 문구, D14) |
| 회의실 본인 | `{{PATH:user-ui:features.meeting.hook.useMeetingEntry}}`(`viewerName`) | `/entry`의 `nickname`. 응답을 받기 전에는 빈 값이다. `toAuthorDisplayName`(`api-null-safety`) |
| 회의실 참여자 | `{{PATH:user-ui:pages.meeting-reservation.ui.MeetingEntryRoute}}`(참여자 변환) | `/participants[]`의 `nickname`. 참여자 정보를 받기 전에는 `참가자 {번호}`다. `toAuthorDisplayName`(`api-null-safety`) |
| 초대한 사람 | `{{PATH:user-ui:features.meeting-reservation.api.meetingReservationRead-parser}}`(상세) | `inviteeNames` 안의 이름. 목록이 null이면 초대한 사람이 없는 예약과 같다. `toAuthorDisplayName`(`api-null-safety`) |
| 공용 UI | `{{PATH:common:shared.ui.author.author-badge}}`(`AuthorBadge`, user-ui) | `author.name`. 1번 분기 `!author \|\| !hasAuthorName(author.name)`, 1번(이름 없음)·3번(id 음수) 분기의 문구 `UNIDENTIFIED_AUTHOR_NAME`. 2번 분기 "미존재 계정"은 이 자산과 무관하게 그대로(D13). 분기 계약은 user-ui `reference/components`의 author 문서(`component-author-badge`)를 본다 |

- 확인 명령: `git grep -l "author-name.util" -- src`. 확인 기준 결과는 20개 파일(사용처 9, 테스트 11)이다. `7189328`의 19개에서 `useMeetingEntry.ts`가 늘었다. 구현 파일 자신은 이 문자열을 담지 않아 잡히지 않는다.

## 수정할 때 지킬 규칙

- 문구나 판정을 바꾸면 위 사용처의 화면이 모두 함께 바뀐다. 바꾸기 전에 사용처와 아래 테스트를 확인한다.
- 이름 원문을 다듬지 않는다. 판정에만 `trim()`을 쓴다.
- features·pages·UI를 import하지 않는다. 의존 방향은 항상 사용처 → 이 파일이다.

## 함께 고칠 테스트

- `{{PATH:user-ui:shared.lib.utils.author-name-util-test}}`: 문구 값 고정 1건, null·빈 값·공백·줄바꿈 탭 → `false`·문구 4건, 이름·앞뒤 공백 있는 이름 → `true`·원문 2건
- 댓글·공지 사용처 테스트: `{{PATH:user-ui:features.citizen-participation.api.discussion.discussion-api-test}}`(목록 null·빈 값·공백·이름, 등록 응답 null), `{{PATH:user-ui:features.citizen-participation.api.notice.notice-api-test}}`(목록·등록·수정 응답 null parse), `{{PATH:user-ui:pages.manage.model.noticePresentation-test}}`(화면 `author`), `{{PATH:user-ui:features.citizen-participation.mocks.handlers-test}}`(토론 1 댓글 10 fixture)
- 제안·투표·토론 사용처 테스트: `{{PATH:user-ui:pages.citizen-participation.model.presentation-test}}`(제안 nickname null·빈 값·공백·이름의 목록·상세·신고 대상, 탈퇴 제안, 진행 중 투표 목록, 투표·토론 상세, 토론 목록), `{{PATH:user-ui:features.citizen-participation.model.citizenParticipation-test}}`(nickname null·빈 값 parse), `{{PATH:user-ui:pages.citizen-participation.model.useDiscussionDetailController-test}}`(상세 전 빈 값 D16, 상세 뒤 문구), `{{PATH:user-ui:features.citizen-participation.mocks.voteComments-handlers-test}}`(투표 1 댓글 26 fixture)
- 시민참여 회귀 확인: `{{PATH:user-ui:features.citizen-participation.api.http.voteComments-api-test}}`, `{{PATH:user-ui:features.citizen-participation.hook.useVoteCommentMutations-test}}`, `{{PATH:user-ui:features.citizen-participation.hook.useCitizenParticipationMutations-test}}`, `{{PATH:user-ui:pages.citizen-participation.ui.CitizenResultRoutes-test}}`·`CitizenCommentRoutes.test.tsx`·`CitizenDataRoutes.test.tsx`
- 회의 채팅·예약 사용처 테스트: `{{PATH:user-ui:features.meeting.api.rooms.meetingRoom-api-test}}`(채팅 목록·POST 응답 `senderName` null parse), `{{PATH:user-ui:pages.meeting-reservation.ui.MeetingEntryRoute-test}}`(채팅 탭의 보낸 사람 null·공백 → 문구, 이름 → 원문), `{{PATH:user-ui:features.meeting-reservation.api.meetingReservation-api-test}}`(목록 `reserverName` null·빈 값·공백·이름, 상세 null), `{{PATH:user-ui:features.meeting-reservation.api.meetingReservation-parser-test}}`(예약 신청 응답 null parse), `{{PATH:user-ui:features.meeting-reservation.mocks.reservationRead-test}}`(초대 목록 7건, 예약 19 fixture의 문구)
- 회의 회귀 확인: `{{PATH:user-ui:pages.meeting-reservation.ui.MeetingReservationRoutes-test}}`, `{{PATH:user-ui:features.meeting-reservation.ui.MeetingReservationDetailPage-test}}`, `{{PATH:user-ui:features.meeting.ui.room.MeetingRoomView-test}}`, `{{PATH:user-ui:features.meeting.hook.useMeetingEntry-test}}`
- 공용 UI: `{{PATH:user-ui:shared.ui.author.author-badge-test}}`(단언은 `UNIDENTIFIED_AUTHOR_NAME` import)

## 대체한 자산

- `{{PATH:user-ui:features.citizen-participation.api.http.citizenParticipation-parser}}`의 export 함수 `toVoteCommentAuthorName`과 지역 상수 `UNIDENTIFIED_VOTE_COMMENT_AUTHOR`를 지우고 이 자산의 `toAuthorDisplayName`으로 바꿨다. 판단식과 문구는 같다. 확인 기준에서 옛 이름의 참조는 `src`에 없다.
