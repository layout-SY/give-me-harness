---
name: util-date-format
description: 서버 응답의 날짜·일시를 화면에 표시할 때 쓰는 프로젝트별 공용 포맷 함수와 형식. user-ui는 formatDateToLocalTimezone과 "YYYY.MM.DD", admin-ui는 formatKstDate·formatKstDateTime과 표시 일시를 날짜·시간 조각으로 나누는 splitKstDateTimeDisplay를 쓴다. 날짜 표시 코드를 새로 쓰거나 고칠 때 사용.
---

# 날짜 표시 포맷

서버 응답의 날짜·일시를 화면에 표시할 때는 항상 아래 프로젝트별 공용 함수를 쓴다. `slice`, `replaceAll`, `toLocaleDateString`, 화면 안 `dayjs(...).format(...)`으로 직접 만들지 않는다.

두 프로젝트의 함수와 형식은 서로 다르다. 한 프로젝트의 규칙을 다른 프로젝트에 적용하지 않는다.

## user-ui

`sy-main` `b62c8ab`에서 확인했다.

- 함수: `{{PATH:common:shared.lib.utils.date-util}}`의 `formatDateToLocalTimezone(value, format, timeZone?)`
- 날짜 형식: `"YYYY.MM.DD"`
- 값은 UTC로 해석한다. 해석할 수 없으면 `"-"`를 돌려준다.
- `timeZone` 기본값은 브라우저 시간대다. KST 고정이 필요한 화면만 `"Asia/Seoul"`을 넘긴다. 현재 hackathon과 meeting이 그렇게 한다.
- 포맷 호출은 화면이 아니라 model·presentation 함수에 둔다.

```ts
import { formatDateToLocalTimezone } from "~/shared/lib/utils/date.util";

const formatDate = (value: string) => formatDateToLocalTimezone(value, "YYYY.MM.DD");
```

사용 예: `{{PATH:user-ui:pages.manage.model.presentation}}`, `{{PATH:user-ui:pages.citizen-participation.model.presentation}}`.

현황(규칙과 다른 기존 코드이며 새 코드에서 따라 하지 않는다):

- `{{PATH:common:shared.ui.table.utils.commonCell}}`의 date 셀은 `"YYYY-MM-DD"`다.
- `{{PATH:user-ui:pages.ec.model.presentation}}`의 `toEcDate`는 문자열을 직접 자른다.
- 일시는 hackathon(`{{PATH:user-ui:features.hackathon.model.hackathonRules}}`)만 `"YYYY.MM.DD HH:mm"`을 쓴다. 공용 일시 형식은 정해지지 않았다.

## admin-ui

`sy-main` `7861239`에서 확인했다. 2026-12-15 admin-ui `sy-main` `30bb23a`에서 표시 일시 조각 분리(`splitKstDateTimeDisplay`)와 그 사용처를 다시 확인했다.

- 함수: `{{PATH:admin-ui:shared.lib.utils.kst-date-util}}`
  - 날짜: `formatKstDate(value)` → `YYYY-MM-DD`
  - 일시: `formatKstDateTime(value)` → `YYYY-MM-DD, HH:mm:ss`
  - 표시 일시 조각: `splitKstDateTimeDisplay(value)` → `ReadonlyArray<KstDateTimeDisplayPart> | null`. 아래 "표시 일시 조각 분리" 참조
- offset이 있는 일시는 KST로 변환하고, offset이 없으면 KST 벽시계 값으로 그대로 쓴다. 해석할 수 없으면 `"-"`다. `formatKstDateTime`은 날짜만 있는 값에도 `"-"`를 돌려준다.
- `{{PATH:common:shared.lib.utils.date-util}}`의 `formatDateToLocalTimezone`은 이 유틸의 내부 구현과 폼 초기값 변환(`{{PATH:admin-ui:widgets.event-admin.lib.event-form}}`, `{{PATH:admin-ui:entities.vo.lib.format}}`)에만 쓴다. 화면 표시에 직접 쓰지 않는다.
- 판정 규칙을 바꾸면 `{{PATH:admin-ui:tests.kst-date-util-test}}`를 함께 고친다.

```ts
import { formatKstDate, formatKstDateTime } from "~/shared/lib/utils/kst-date.util";
```

### 표시 일시 조각 분리

표·상세·이력에서 일시의 시간 부분만 흐리게 그리기 위해 **이미 표시 형식으로 만든 문자열**을 날짜와 시간 조각으로 나눈다. 서버 원본(ISO) 값을 넣는 함수가 아니다. 그리는 일은 컴포넌트 스킬 `component-date-time-text`(`DateTimeText`·`renderWholeDateTimeText`)가 맡는다.

```ts
import { splitKstDateTimeDisplay, type KstDateTimeDisplayPart } from "~/shared/lib/utils/kst-date.util";

// export type KstDateTimeDisplayPart = { readonly text: string; readonly isTime: boolean };
```

- 나누는 값: 값 전체가 `YYYY-MM-DD, HH:mm:ss`(`formatKstDateTime` 결과), 초 없는 `YYYY-MM-DD, HH:mm`, 또는 양쪽 모두 그 형식인 기간 `A ~ B`(구분자 ` ~ `, 앞뒤 공백 한 칸. 예: `formatVoDateTimeRange` 결과)일 때만이다.
- 반환 조각: 날짜·쉼표·공백·` ~ `는 `isTime: false`, 시간은 `isTime: true`다. 이웃한 `isTime: false` 조각은 하나로 합친다. 조각의 `text`를 순서대로 이어 붙이면 원래 값과 같다.
  - 일시: `[{ text: "2026-11-01, ", isTime: false }, { text: "09:30:00", isTime: true }]`
  - 기간: `"2026-11-01, "`(false) → `"09:30:00"`(true) → `" ~ 2026-11-02, "`(false) → `"18:00:00"`(true)
- `null`: 값 전체가 위 형식이 아닐 때다. `-`·`—`·빈 문자열, 날짜만 있는 값, 날짜 기간(`YYYY-MM-DD ~ YYYY-MM-DD`), 일부만 일시인 문자열(`… 기준`, 한쪽이 `-`인 기간, 세 구간 이상), 다른 일시 형식(`T` 구분, 쉼표 없음, 한 자리 시, 소수 초, 앞뒤 공백, 공백 없는 `~`), 범위 밖 시각(24시·60분·60초), 달력에 없는 날짜(2월 30일, 평년 2월 29일)가 모두 `null`이다.
- 렌더하지 않는 순수 함수다. `null`이면 UI가 값을 그대로 그린다.

사용 기준:

- 표시 문자열은 계속 `formatKstDateTime`(또는 그것을 감싼 도메인 함수)으로 만든다. 이 함수는 시간 부분만 다르게 그려야 할 때만 쓴다.
- 화면 컴포넌트에서 정규식이나 `split(", ")`로 일시를 직접 나누지 않는다.
- 직접 부르는 곳은 `{{PATH:admin-ui:shared.ui.date-time-text.date-time-text}}`(`DateTimeText`)와 `{{PATH:admin-ui:shared.ui.date-time-text.render-whole-date-time-text}}`(`renderWholeDateTimeText`) 두 곳뿐이다. 공용 Table·DefinitionList·TimelineList와 화면은 이 두 파일을 거쳐 쓴다. 다시 셀 때: `git grep -n splitKstDateTimeDisplay -- src`.

수정 규칙:

- `formatKstDateTime`의 표시 형식이나 기간 구분자(` ~ `)를 바꾸면 이 함수의 형식도 함께 바꾼다. 둘이 어긋나면 결과가 `null`이 되어 시간 흐림이 조용히 꺼진다.
- 판정 규칙을 바꾸면 `{{PATH:admin-ui:tests.kst-date-util-test}}`의 `splitKstDateTimeDisplay` 테스트 3개(일시 분리, 기간 분리, `null` 목록)를 함께 고친다.
- 조각을 이어 붙이면 원래 값이라는 전제(글자 추가·삭제 없음)를 깨지 않는다. `DateTimeText`가 보이는 글자를 `value`와 같게 유지하는 근거다.
