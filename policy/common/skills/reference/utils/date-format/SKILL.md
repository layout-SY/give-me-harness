---
name: util-date-format
description: 서버 응답의 날짜·일시를 화면에 표시할 때 쓰는 프로젝트별 공용 포맷 함수와 형식. user-ui는 formatDateToLocalTimezone과 "YYYY.MM.DD", admin-ui는 formatKstDate·formatKstDateTime을 쓴다. 날짜 표시 코드를 새로 쓰거나 고칠 때 사용.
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

`sy-main` `7861239`에서 확인했다.

- 함수: `{{PATH:admin-ui:shared.lib.utils.kst-date-util}}`
  - 날짜: `formatKstDate(value)` → `YYYY-MM-DD`
  - 일시: `formatKstDateTime(value)` → `YYYY-MM-DD, HH:mm:ss`
- offset이 있는 일시는 KST로 변환하고, offset이 없으면 KST 벽시계 값으로 그대로 쓴다. 해석할 수 없으면 `"-"`다. `formatKstDateTime`은 날짜만 있는 값에도 `"-"`를 돌려준다.
- `{{PATH:common:shared.lib.utils.date-util}}`의 `formatDateToLocalTimezone`은 이 유틸의 내부 구현과 폼 초기값 변환(`{{PATH:admin-ui:widgets.event-admin.lib.event-form}}`, `{{PATH:admin-ui:entities.vo.lib.format}}`)에만 쓴다. 화면 표시에 직접 쓰지 않는다.
- 판정 규칙을 바꾸면 `{{PATH:admin-ui:tests.kst-date-util-test}}`를 함께 고친다.

```ts
import { formatKstDate, formatKstDateTime } from "~/shared/lib/utils/kst-date.util";
```
