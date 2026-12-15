---
name: util-meeting-participant-status
description: user-ui 회의 참여 상태(MeetingParticipantStatus) 값의 정본·복제 상수와 화면 라벨 함수 meetingStatusLabel. 참여 상태 값을 비교·표시하거나 값을 더하고 뺄 때 함께 고칠 곳을 확인할 때 사용. admin-ui에는 없다.
---

# 회의 참여 상태(user-ui)

2026-12-15 user-ui `sy-main` `bedf450`에서 확인했다(명세 6종 정리 `95a9dfa`는 `92ec6be`에서 병합). **user-ui 전용**이다. admin-ui `sy-main` `30bb23a`에는 이 상수·라벨 함수가 없으므로 같은 자산이 있다고 가정하지 않는다. admin-ui 가상오피스 DTO의 참여 상태 schema(`voParticipantStatusSchema`)는 별개 계약이며 이 문서와 대조하지 않았다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

값은 두 feature에 있다. 예약 feature가 정본을 갖고, 회의실 feature가 같은 값을 복제해 라벨과 함께 쓴다.

## 경로와 공개 import

| 이름 | 경로 | 공개 import |
| --- | --- | --- |
| `MEETING_RESERVATION_MY_STATUS`(정본), `MeetingParticipantStatus`(타입) | `{{PATH:user-ui:features.meeting-reservation.model.reservation}}` | `~/features/meeting-reservation/model/reservation`(feature index 재수출 없음) |
| `MEETING_PARTICIPANT_STATUS`(복제), `MEETING_PARTICIPANT_STATUS_LABEL`, `meetingStatusLabel` | `{{PATH:user-ui:features.meeting.model.rooms.meetingRoom}}` | `meetingStatusLabel`·`MEETING_PARTICIPANT_STATUS`는 `~/features/meeting`(`{{PATH:user-ui:features.meeting.index}}`가 재수출). 라벨 표는 재수출하지 않는다 |

```ts
import { MEETING_PARTICIPANT_STATUS, meetingStatusLabel } from "~/features/meeting";
import type { MeetingParticipantStatus } from "~/features/meeting-reservation/model/reservation";
```

## 계약

| 이름 | 계약 |
| --- | --- |
| `MEETING_RESERVATION_MY_STATUS` | 참여 상태 값의 정본(`as const`). 명세 순서 `INVITED`, `WAITING`, `JOINED`, `LEFT`, `EXITED`, `ABSENT` 6종 |
| `MeetingParticipantStatus` | 정본에서 파생한 유니언 타입 |
| `MEETING_PARTICIPANT_STATUS` | 회의실 feature의 복제 상수(`as const`). 값은 정본과 같아야 한다. 타입으로 묶여 있지 않다 |
| `MEETING_PARTICIPANT_STATUS_LABEL` | `Readonly<Record<MeetingParticipantStatus, string>>`. 정본에 값을 더하거나 빼면 이 객체가 맞지 않아 build가 실패한다 |
| `meetingStatusLabel(status: string): string` | 아는 값은 라벨, 모르는 값은 원문을 그대로 돌려준다(`Object.hasOwn`으로 판정하므로 `"toString"` 같은 값도 원문) |

| 값 | 라벨 |
| --- | --- |
| `INVITED` | 입장 전 |
| `WAITING` | 대기 중 |
| `JOINED` | 회의 중 |
| `LEFT` | 임시 퇴장 |
| `EXITED` | 최종퇴실 |
| `ABSENT` | 불참 |

`WAITING`·`ABSENT` 문구는 사용자가 확정했다.

## 응답 검증과 동작

- 예약 상세·목록 응답의 `myStatus`(`{{PATH:user-ui:features.meeting-reservation.api.meetingReservationRead-dto}}`)는 `z.enum(MEETING_RESERVATION_MY_STATUS).nullish()`로 검증한다. 정본에 없는 값이 오면 응답 parse가 실패한다.
- 회의실 응답의 `participantStatus`(`{{PATH:user-ui:features.meeting.api.rooms.meetingRoom-dto}}`)는 `z.string()`이라 모르는 값도 통과한다. 화면은 `meetingStatusLabel`로 원문을 보여 준다.
- 입장 차단 분기(`{{PATH:user-ui:features.meeting.hook.useMeetingEntry}}`)는 `EXITED`만 본다. 명세가 `WAITING`·`ABSENT`의 입장 동작을 정하지 않아 분기를 두지 않았다.
- 라벨 표시는 `{{PATH:user-ui:pages.meeting-reservation.ui.MeetingEntryRoute}}`가 `meetingStatusLabel`로 한다.

## 사용 기준

- 상태 값을 문자열로 직접 쓰지 않고 상수를 쓴다. 회의실 쪽 코드는 `MEETING_PARTICIPANT_STATUS`, 예약 쪽 코드와 타입은 정본을 쓴다.
- 화면 표시는 `meetingStatusLabel`을 쓴다. 라벨 표를 직접 색인하지 않는다(모르는 값 대비).

```ts
const blocked = session.participantStatus === MEETING_PARTICIPANT_STATUS.EXITED;
const label = meetingStatusLabel(session.participantStatus);
```

## 수정 규칙

- 값을 더하거나 뺄 때는 정본, 복제 상수, 라벨 표를 한 변경에서 함께 고친다. 정본만 바꾸면 라벨 `Record` 타입 때문에 build가 깨지고, 복제 상수만 빠지면 `meetingRoom.test.ts`의 상수·라벨 일치 검증이 실패한다.
- 값의 근거는 API 명세의 참여 상태 enum이다. 명세에 없는 값을 넣지 않는다.
- 새 값의 라벨 문구는 사용자 확인을 받는다.
- 복제 상수를 정본 재수출로 합치는 것은 구조 변경이라 별도 결정이 필요하다.
- 같은 파일의 역할 상수(`MEETING_PARTICIPANT_ROLE`·`meetingRoleLabel`)도 같은 방식(라벨 `Record`, 모르는 값은 원문)이지만 이 문서의 대상이 아니다.

## 함께 고칠 테스트

- `{{PATH:user-ui:features.meeting-reservation.model.reservation-test}}`: 정본 값 목록
- `{{PATH:user-ui:features.meeting.model.rooms.meetingRoom-test}}`: 라벨 6종, 모르는 값 원문, 복제 상수·라벨 키 일치
- `{{PATH:user-ui:features.meeting-reservation.api.meetingReservation-api-test}}`: `myStatus` 응답 parse
