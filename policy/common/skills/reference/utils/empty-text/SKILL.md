---
name: util-empty-text
description: user-ui에서 서버 응답의 제목·본문이 없을 때(null·빈 값·공백) 화면에 "제목 미등록"·"등록된 내용이 없습니다."를 보이는 공용 문구 상수와 변환 함수. 제목이나 본문을 화면 모델로 옮기는 변환을 새로 쓰거나 고칠 때 사용. admin-ui에는 없다.
---

# 빈 제목·본문 표시(user-ui)

2026-12-14 user-ui `sy-main` `bedf450`(응답 빈 값 처리 `api-null-safety` 병합)에서 확인했다. **user-ui 전용**이다. admin-ui에는 이 파일이 없으므로 같은 자산이 있다고 가정하지 않는다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

결정 근거는 user-ui 작업 `api-null-safety`의 계획 D1(null이 올 수 있다고 가정한다)·N2(문구)다. 실제 서버가 null을 보낸 것을 확인한 것은 아니다.

## 경로와 공개 import

- 파일: `{{PATH:user-ui:shared.lib.utils.empty-text-util}}`
- 테스트: `{{PATH:user-ui:shared.lib.utils.empty-text-util-test}}`(대상 옆)

```ts
import { EMPTY_BODY_TEXT, EMPTY_TITLE_TEXT, toBodyText, toTitleText } from "~/shared/lib/utils/empty-text.util";
```

## 계약

| export | 타입 | 동작 |
| --- | --- | --- |
| `EMPTY_TITLE_TEXT` | `"제목 미등록"` | 제목이 없을 때의 화면 문구 |
| `EMPTY_BODY_TEXT` | `"등록된 내용이 없습니다."` | 본문이 없을 때의 화면 문구 |
| `toTitleText(value)` | `(value: string \| null) => string` | `null`이거나 `trim()` 뒤 빈 값이면 `EMPTY_TITLE_TEXT`, 아니면 원문 |
| `toBodyText(value)` | `(value: string \| null) => string` | `null`이거나 `trim()` 뒤 빈 값이면 `EMPTY_BODY_TEXT`, 아니면 원문 |

- 원문의 앞뒤 공백은 다듬지 않는다. `trim()`은 판정에만 쓴다.
- `undefined`는 받지 않는다. 응답에서 키가 빠지는 것은 계약 위반이라 schema에서 실패한다.
- 두 문구의 리터럴은 src(테스트 제외)에서 이 파일에만 있다.
- 기본값이나 문구를 바꾸는 인자는 없다. 다른 모듈을 import하지 않는 순수 함수다.

## 사용 기준

- **DTO→화면 모델 변환**(presentation, controller의 화면 모델)에서 부른다. View 컴포넌트 안에서는 부르지 않는다.
- DTO schema는 `z.string().nullable()`로 받고 null을 그대로 둔다. schema나 parser에서 문구로 바꾸지 않는다.
- null을 받을 필드인지는 따로 결정한다. 시민이 필수로 입력하는 글(제안, 문의 제목·내용, 댓글, 회의명, 해커톤 제출물)은 null을 받지 않으므로 이 함수를 쓰지 않는다(N1).

다음 값에는 쓰지 않는다.

| 값 | 쓰는 것 |
| --- | --- |
| 사람 이름 | `toAuthorDisplayName`(같은 카탈로그의 [작성자 이름 표시](../author-name/SKILL.md)) |
| 날짜 | `formatDateToLocalTimezone(value ?? "", …)` → "-". `undefined`를 넘기면 오늘 날짜가 나온다 |
| 투표·토론 목록 요약 | 숨긴다. `{{PATH:user-ui:pages.citizen-participation.model.presentation}}`의 지역 함수 `toSummaryText` |
| 해커톤 소개·주제 | 해커톤 화면의 기존 빈 안내 |
| 문의 유형 이름 | `inquiryTypeLabel(code)` |
| 내 활동의 빈 제목 | "삭제된 콘텐츠"(같은 presentation 파일의 `ACTIVITY_UNTITLED_LABEL`) |

```ts
// 예: 공지 상세(noticePresentation.ts)
export const toNoticeDetail = (detail: GetNoticeDetailResponseDto): NoticeDetailView => ({
  ...toNoticeListItem(detail),
  content: toBodyText(detail.content),
  updatedDate: formatDate(detail.updatedAt ?? ""),
});
```

## 사용처

| 도메인 | 파일 | 대상 필드 |
| --- | --- | --- |
| 해커톤 | `{{PATH:user-ui:features.hackathon.hook.dir}}`의 `useHackathonMainController.ts`, `useHackathonDetailController.ts`, `useHackathonApplyController.ts`, `useHackathonSubmitController.ts`, `useHackathonResultController.ts`, `useMySubmissionController.ts` | `title` → `eventName`. `toTitleText` |
| 시민참여 | `{{PATH:user-ui:pages.citizen-participation.model.presentation}}` | `toTitleText`: 투표·토론·설문의 목록과 상세, 시민참여 공지(메인 카드와 상세)의 `title`. `toBodyText`: 투표 `agenda`, 토론 `description`, 설문 문항 `content`, 시민참여 공지 `content` |
| 공지 | `{{PATH:user-ui:pages.manage.model.noticePresentation}}` | `title`(`toTitleText`), `content`(`toBodyText`) |
| `/manage` 문의 | `{{PATH:user-ui:pages.manage.model.presentation}}` | 답변 `content`(`toBodyText`). 문의 제목·내용은 대상이 아니다 |

- 확인 명령: `git grep -l "empty-text.util" -- src`. 확인 기준 결과는 12개 파일(사용처 9, 테스트 3)이다. 구현 파일 자신은 이 문자열을 담지 않아 잡히지 않는다.

## 수정할 때 지킬 규칙

- 문구나 판정을 바꾸면 위 화면이 모두 함께 바뀐다. 바꾸기 전에 사용처와 아래 테스트를 확인한다.
- 같은 판정을 변환마다 다시 쓰지 않는다.
- features·pages·UI를 import하지 않는다. 의존 방향은 항상 사용처 → 이 파일이다.

## 함께 고칠 테스트

- 함수: `{{PATH:user-ui:shared.lib.utils.empty-text-util-test}}`
- 변환: `{{PATH:user-ui:pages.citizen-participation.model.presentation-test}}`, `{{PATH:user-ui:pages.manage.model.noticePresentation-test}}`(상수를 import한다)
- 문구를 직접 적은 테스트: `{{PATH:user-ui:features.hackathon.hook.dir}}`의 `useHackathonMainController.test.tsx`·`useHackathonDetailController.test.tsx`·`useHackathonResultController.test.tsx`, `{{PATH:user-ui:pages.citizen-participation.ui.CitizenDataRoutes-test}}`, `{{PATH:user-ui:pages.manage.ui.NoticeRoutes-test}}`, `{{PATH:user-ui:pages.manage.ui.InquiryRoutes-test}}`
