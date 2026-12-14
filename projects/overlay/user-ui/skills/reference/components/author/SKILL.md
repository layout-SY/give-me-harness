---
name: component-author-badge
description: {{PROJECT_NAME}}의 공용 작성자 배지 AuthorBadge(src/shared/ui/author)의 props·분기·문구 계약. 표·목록에 작성자를 아바타 칩으로 보이거나 이 컴포넌트의 대체 문구(이름 없는 작성자·미존재 계정)를 고칠 때 사용.
---

# 작성자 배지(AuthorBadge)

2026-12-14 `sy-main` `7189328`(작성자 계약 정리 `author-contract` 병합)에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다. admin-ui에도 같은 경로의 `AuthorBadge`가 있지만 이 문서의 분기·문구는 user-ui 계약이다. admin-ui와 대조하지 않았으므로 admin-ui에 적용하지 않는다.

## 대상

- `{{PATH:common:shared.ui.author.author-badge}}`: `AuthorBadge`(명명 내보내기)
- `{{PATH:common:shared.ui.author.author-badge-css}}`
- `{{PATH:common:shared.ui.author.types.dir}}`의 `cellType.ts`: `AuthorCellType`, `AuthorIdentity`
- 의존: `{{PATH:common:shared.lib.utils.selectColor}}`(`getAuthorAvatarColorByAuthorId`), 공용 helper `~/shared/lib/utils/author-name.util`(`UNIDENTIFIED_AUTHOR_NAME`, `hasAuthorName`. 공통 `reference/utils`의 `util-author-name` 문서)

## 공개 import

```tsx
import { AuthorBadge } from "~/shared/ui/author/author-badge";
import type { AuthorCellType, AuthorIdentity } from "~/shared/ui/author/types/cellType";
```

## props 계약

| prop | 타입·기본값 | 의미 |
| --- | --- | --- |
| `author` | `AuthorIdentity`(`{ id: number; name: string; role?: string }`), 선택 | 그릴 작성자 |
| `className` | `string \| undefined`, 선택 | Chip의 추가 클래스 |
| `nameClassName` | `string \| undefined`, 선택 | 이름·대체 문구 요소의 추가 클래스 |
| `showId` | `boolean`, `false` | `true`면 이름 뒤에 `(#id)`를 붙인다 |

- 외부 라이브러리: `@heroui/react`의 `Chip`(`color="default"`, `variant="soft"`)을 쓴다. 사용 계약은 공통 `reference/libraries/heroui` 문서를 따른다.
- 아바타 색은 `getAuthorAvatarColorByAuthorId(id)`로 정한다.

## 분기와 문구

분기는 위에서부터 차례로 검사한다. 마지막 열은 `author-contract` 이전(`sy-main` `7c2d43d`)의 동작이다.

| 순서 | 조건 | 출력 | 이전(`7c2d43d`) |
| --- | --- | --- | --- |
| 1 | `!author \|\| !hasAuthorName(author.name)`(author 없음, 이름 빈 값·공백. `AuthorIdentity.name`은 `string`이라 null은 타입상 오지 않는다) | `<span class="author-badge__name">`{`UNIDENTIFIED_AUTHOR_NAME`}("미식별 작성자") | 조건 `!author?.name`(공백만 있는 이름은 해당하지 않음), 문구 "이름 없음" |
| 2 | `!author.id`(id 0·없음) | `<p class="author-badge__name">`미존재 계정 | 같음. 이름이 아니라 계정 id 문제라 의미가 다르다 |
| 3 | `author.id <= 0`(음수 id) | `<span class="author-badge__name">`{`UNIDENTIFIED_AUTHOR_NAME`} | 문구 "이름 없음" |
| 4 | 그 외 | `Chip` 안에 아바타(이름 첫 글자 대문자)와 이름(`title`에 같은 값, `showId`면 `이름 (#id)`) | 같음 |

- 이 컴포넌트에는 "이름 없음" 리터럴이 없고 "미존재 계정"만 남는다.
- 공백만 있는 이름은 id가 0이어도 1번 분기(공용 문구)에 든다. 분기 순서는 그대로이고 1번 조건이 넓어진 결과다. 이전에는 id 양수면 공백 이름의 Chip, id 0이면 "미존재 계정"이었다.
- 앞뒤 공백이 있는 이름(`"  김아산 "`)은 이름 있음이라 원문 그대로 Chip에 그린다(아바타는 첫 글자).
- 결정 근거(D13, 사용자 답 Q9 b): "미존재 계정"의 조건은 이름이 있고 `!author.id`(id 0 또는 없음)이고, 이름 없음 조건과 다르다. 그래서 "미존재 계정"은 공용 문구로 묶지 않았다.
- 문구 상수 `UNIDENTIFIED_AUTHOR_NAME`과 판정 함수 `hasAuthorName`은 공용 helper에서 import한다. 컴포넌트에 문구 리터럴이나 판정식을 쓰지 않는다.

## 사용 기준

- 작성자를 아바타 칩으로 보일 때 쓴다. API 응답의 이름을 화면 문자열로 바꾸는 일은 이 컴포넌트가 아니라 DTO→화면 모델 변환에서 공용 helper로 한다. 이 컴포넌트의 대체 문구는 변환을 거치지 않은 값이 들어올 때의 방어다.
- 현재 사용처는 `{{PATH:common:shared.ui.table.utils.commonCell}}` 41-42행의 `"author"` 셀(`AuthorCellType`)뿐이다. 확인 기준에서 공용 table(`~/shared/ui/table`)을 import하는 feature·page는 없다.

```tsx
import { AuthorBadge } from "~/shared/ui/author/author-badge";

<AuthorBadge author={{ id: 12, name: "김아산" }} />
<AuthorBadge author={{ id: 12, name: "김아산" }} showId />
```

## 수정할 때 지킬 규칙

- 대체 문구를 바꿀 때는 공용 helper의 상수를 바꾼다. 컴포넌트에서 따로 정하지 않는다.
- 이름 판정은 공용 helper의 `hasAuthorName`을 쓴다. 판정 기준을 바꿀 때는 공용 helper를 바꾸고 이 컴포넌트에서 따로 정하지 않는다.
- "미존재 계정" 분기는 이름 판정과 별개다. 이 문구를 공용 상수로 묶으려면 별도 결정이 필요하다(D13).
- 마크업 요소(`span`·`p`·`Chip`), 클래스, CSS, 분기 순서를 바꾸면 아래 테스트의 전체 markup 단언을 함께 고친다.
- props를 바꾸면 `commonCell.tsx`의 `"author"` 셀과 `AuthorCellType`을 함께 확인한다.

## 함께 고칠 테스트

- `{{PATH:user-ui:shared.ui.author.author-badge-test}}`(9건). 선례 `{{PATH:user-ui:shared.ui.status.status-badge-test}}`처럼 `vi.mock("@heroui/react")`로 `Chip`을 `<span data-mock="chip">`로 바꾸고 `renderToStaticMarkup`(vitest node 환경)으로 markup을 단언한다. 공용 문구는 `UNIDENTIFIED_AUTHOR_NAME`을 import해 단언한다.
  - author 없음, `{ id: 1, name: "" }`, `{ id: 1, name: "   " }`, `{ id: 0, name: "  " }`, `{ id: -1, name: "김아산" }` → `<span class="author-badge__name">` + 공용 문구(전체 markup 일치)
  - `nameClassName` → 대체 문구 `span`에 클래스가 붙는다
  - `{ id: 0, name: "김아산" }` → `<p class="author-badge__name">미존재 계정</p>`
  - `{ id: 12, name: "김아산" }` → Chip(`class="author-badge …"`), 아바타 `김`, 이름 `title="김아산"`, 공용 문구 없음. `showId` → `김아산 (#12)`
- 분기·문구를 바꾸면 위 사례를 먼저 고친다. `Chip` mock은 `className`만 넘기므로 `color`·`variant`를 단언하려면 mock을 넓힌다.
- 공용 helper 테스트 `{{PATH:user-ui:shared.lib.utils.author-name-util-test}}`
