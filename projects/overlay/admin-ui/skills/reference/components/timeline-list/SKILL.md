---
name: component-timeline-list
description: {{PROJECT_NAME}}의 이력 목록(src/shared/ui/timeline-list) 사용 및 수정 가이드. 처리 이력 나열과 빈 상태 표시, 일시 at의 시간 흐림 표시를 다룰 때 사용.
---

# TimelineList

일시 `at` 표시 절은 2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다.

## 대상

- `{{PATH:admin-ui:shared.ui.timeline-list.timeline-list}}` (기본 export `TimelineList`, type `TimelineEntry`)
- `{{PATH:admin-ui:shared.ui.timeline-list.timeline-list-css}}`
- 일시 판정 helper: `{{PATH:admin-ui:shared.ui.date-time-text.render-whole-date-time-text}}`의 `renderWholeDateTimeText`

## 계약

시맨틱 `<ol>`로 시간순 항목을 렌더링한다.

| prop | 기본값 | 설명 |
| --- | --- | --- |
| `entries` | 필수 | `{ at: string; title: string; description?: ReactNode }[]` |
| `variant` | `"plain"` | `plain`은 한 줄 나열, `marker`는 좌측 점 + 세로선 |
| `emptyText` | `"이력이 없습니다."` | 빈 상태 문구 |

- `entries`가 비면 목록 대신 `<p class="cp-caption">{emptyText}</p>`만 렌더링한다. `NoResults`를 쓰지 않는다.
- `at`은 컴포넌트가 포맷하지 않는다. **표시할 문자열 그대로 넘긴다.**
- 키는 `at + index` 조합이라 같은 시각이 중복돼도 안전하다.
- `description`은 있을 때만 렌더링되며 `ReactNode`다.

## 일시 `at` 표시

- 컴포넌트는 형식을 만들지 않고 표시만 나눈다. `span.timeline-list__at` 안을 `renderWholeDateTimeText(entry.at)`로 그린다. helper와 `DateTimeText` 계약은 `date-time-text` 문서가 다룬다.
- `at` 전체가 일시·기간(`splitKstDateTimeDisplay`가 null이 아님: `YYYY-MM-DD, HH:mm[:ss]` 또는 양쪽 모두 그 형식인 `A ~ B`)이면 `DateTimeText`(`span.date-time-text`)로 그려 시간 조각만 `--clr-gray-500`이 된다. 그 밖의 문자열(날짜만, "예정" 같은 글)은 그대로다.
- 보이는 글자·읽기 순서·키는 원문과 같다.
- `.timeline-list__at` 색은 `--clr-gray-900`(제목과 같은 본문 색)이다. 그래서 일시 `at`은 날짜·구분자가 gray-900, 시간 조각만 gray-500으로 보이고, 일시가 아닌 `at`은 전체가 gray-900이다.

## 사용 기준

- 처리 이력·상태 변경 내역 표시에 사용한다.
- 날짜 포맷은 소비처에서 끝내고 `at`에 넣는다. 일시는 `formatDateTime`·`formatKstDateTime` 결과 문자열을 그대로 넣고 `DateTimeText`로 다시 감싸지 않는다(`at` 타입이 `string`이다).
- 정렬 순서도 소비처 책임이다. 컴포넌트는 받은 순서대로 렌더링한다.
- 상세 패널 안에서는 `section-card`와 함께 쓴다.
- 사용처를 다시 셀 때: `git grep -l "timeline-list/timeline-list" -- src`. 확인 기준은 판매자 주문 상세(`marker`)와 EC 관리자 문의 상세의 메모 이력, 2개 파일이다.

## 수정 규칙

- `<ol>` 시맨틱을 `div`로 바꾸지 않는다. 순서 있는 목록이라는 의미가 사라진다.
- 빈 상태에서 `cp-caption` 전역 클래스를 사용한다. 이름을 바꾸기 전에 전역 CSS를 확인한다.
- `is-{variant}` 클래스는 CSS 계약이다. variant를 추가하면 CSS도 추가한다.
- 컴포넌트 안에서 날짜를 포맷하도록 바꾸면 기존 호출부의 표시가 달라진다.
- 일시 판정은 `renderWholeDateTimeText`(내부적으로 `splitKstDateTimeDisplay`)에만 맡긴다. 이 컴포넌트에 정규식이나 별도 판정 함수를 두지 않는다.
- `.timeline-list__at` 색을 gray-500 이하로 옅게 하면 시간 흐림 차이가 보이지 않는다. 바꿀 때 사용처의 이력 표시를 함께 확인한다.

## 함께 고칠 테스트

- 일시 판정: `{{PATH:admin-ui:tests.kst-date-util-test}}`(`splitKstDateTimeDisplay`). 이 컴포넌트의 마크업을 단언하는 테스트는 없다(확인 기준 `git grep -l -E "TimelineList|timeline-list" -- tests` 0건).
