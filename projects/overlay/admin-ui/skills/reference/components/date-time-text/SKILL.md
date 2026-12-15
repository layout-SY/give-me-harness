---
name: component-date-time-text
description: {{PROJECT_NAME}}의 공용 일시 표시 DateTimeText와 자동 감지 helper renderWholeDateTimeText(src/shared/ui/date-time-text) 사용 및 수정 가이드. 표·상세·이력에서 `YYYY-MM-DD, HH:mm:ss` 일시나 `A ~ B` 기간의 시간 부분만 흐리게 그릴 때, 공용 Table·DefinitionList·TimelineList의 자동 감지를 다룰 때 사용.
---

# DateTimeText

2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 대상

- `{{PATH:admin-ui:shared.ui.date-time-text.date-time-text}}`: 기본 export `DateTimeText`
- `{{PATH:admin-ui:shared.ui.date-time-text.render-whole-date-time-text}}`: named export `renderWholeDateTimeText`
- `{{PATH:admin-ui:shared.ui.date-time-text.date-time-text-css}}`: 시간 조각 색
- 의존: `{{PATH:admin-ui:shared.lib.utils.kst-date-util}}`의 `splitKstDateTimeDisplay`. 분리 규칙은 `util-date-format`의 "표시 일시 조각 분리"가 정본이다.

```ts
import DateTimeText from "~/shared/ui/date-time-text/date-time-text";
import { renderWholeDateTimeText } from "~/shared/ui/date-time-text/render-whole-date-time-text";
```

index 파일은 없다. 공용 UI 폴더 안의 다른 컴포넌트는 기존 양식대로 상대 경로(`../date-time-text/…`)로 import한다.

## `DateTimeText` 계약

| prop | 기본값 | 설명 |
| --- | --- | --- |
| `value` | 필수 | 이미 표시 형식으로 만든 문자열. 예: `formatKstDateTime` 결과 `2026-11-23, 14:05:00`, 기간 `2026-11-23, 09:00:00 ~ 2026-11-23, 18:00:00` |
| `className` | 없음 | 루트 `span`에 `date-time-text` 뒤로 붙는다 |

- `splitKstDateTimeDisplay(value)`가 조각을 주면 순서대로 그린다. `isTime: true` 조각은 `span.date-time-text__time`, 나머지는 텍스트 노드다. 조각을 그대로 이어 붙이므로 보이는 글자는 `value`와 같다.
- `null`(날짜만 있는 값, `-`, 일부만 일시인 문자열 등)이면 `value`를 루트 `span` 안에 그대로 그린다.
- 형식을 만들지 않는다. 서버 원값(ISO)은 먼저 `formatKstDateTime`(또는 그것을 감싼 도메인 함수, 예: `~/widgets/ec`의 `formatDateTime`)으로 바꿔 넘긴다.

```
span.date-time-text[.className]
├─ "2026-11-23, "                       텍스트 노드(날짜·구분자, 부모 글자색)
├─ span.date-time-text__time "14:05:00"  시간 조각(--clr-gray-500)
├─ " ~ 2026-11-24, "                    (기간일 때)
└─ span.date-time-text__time "18:00:00"
```

## `renderWholeDateTimeText` 계약

```ts
renderWholeDateTimeText(value: ReactNode): ReactNode
```

- `value`가 문자열이고 `splitKstDateTimeDisplay(value)`가 `null`이 아니면 `<DateTimeText value={value} />`, 아니면 `value`를 그대로 돌려준다(숫자·ReactNode·`null`·날짜만·`-`·일부만 일시인 문장 포함).
- `className`을 넘기지 않는다. 감싸는 요소는 호출부가 소유한다.
- 공용 표시 지점의 자동 감지용 렌더링 보조 함수다. 화면이 일시 문자열을 직접 그릴 때는 `DateTimeText`를 쓴다.
- 컴포넌트 파일과 나눈 이유: `eslint.config.js`가 `reactRefresh.configs.vite`(`react-refresh/only-export-components`)를 켠다. `date-time-text.tsx`에 소문자 함수를 named export로 더하면 이 규칙에 걸린다. JSX를 반환하므로 확장자는 `.tsx`다.

## 접근성

- 시간 조각은 **색만** 바꾼다. `aria-hidden`·`sr-only`·`aria-label`을 쓰지 않는다. 읽기 순서와 접근성 이름은 원래 문자열과 같다.
- 흐림 색은 `--clr-gray-500`(#666666, 흰 배경 대비 5.74:1, WCAG AA 통과)이다. `--clr-gray-300`(2.32:1)처럼 AA에 못 미치는 색으로 바꾸지 않는다.
- `<time>`을 쓰지 않는다. 표시 문자열은 `datetime` 속성에 쓸 기계 판독 형식이 아니다. 기계 판독 일시가 필요해지면 원값을 받는 별도 prop을 계약 변경으로 더한다.
- 글자 크기·굵기·줄바꿈은 부모를 따른다. 컴포넌트는 `white-space`를 정하지 않는다.

## 사용 기준

공용 표시 지점의 자동 감지(호출부가 감쌀 필요 없음). 네 지점 모두 `renderWholeDateTimeText`로 판정하며, 값 전체가 일시·기간 문자열이 아니면 바뀌기 전 출력 그대로다.

| 지점 | 대상 값 | 감싸는 요소 |
| --- | --- | --- |
| `{{PATH:common:shared.ui.table.utils.commonCell}}` | `text` 셀 | `span.ellipsis[title=원문]` |
| `{{PATH:common:shared.ui.table.table}}` | `custom` 셀이 반환한 값 | `td` |
| `{{PATH:admin-ui:shared.ui.definition-list.definition-list}}` | 항목 `value` | `dd` |
| `{{PATH:admin-ui:shared.ui.timeline-list.timeline-list}}` | 항목 `at` | `span.timeline-list__at`(글자색 `--clr-gray-900`이라 날짜는 진하고 시간만 흐리다) |

직접 사용(자동 감지를 거치지 않는 조합 마크업):

- 직접 쓴 `<dl>`의 `dd`처럼 공용 지점 밖에서 일시를 그리면 호출부가 `DateTimeText`로 감싼다. 값만 감싸고 라벨 문구는 감싸지 않는다.
- 확인 기준 사용처는 6곳(5파일)이다. 관리자 문의 상세 작성일·답변일(`{{PATH:admin-ui:pages.ec-admin-inquiry.ui.ec-admin-inquiry-detail-view}}`), 관리자 상품 상세 검수일(`{{PATH:admin-ui:pages.ec-admin-item.ui.ec-admin-item-detail-view}}`), 관리자 주문 상세 주문 일시(`{{PATH:admin-ui:pages.ec-admin-order.ui.ec-admin-order-detail-view}}`), 관리자 판매자 상세 처리 일시(`{{PATH:admin-ui:pages.ec-admin-seller.ui.ec-admin-seller-detail-view}}`), 판매자 문의 상세 작성일(`{{PATH:admin-ui:pages.ec-inquiry.ui.ec-inquiry-detail-view}}`).
- 다시 셀 때: `git grep -n "<DateTimeText" -- src`. 확인 기준 결과는 7줄(화면 6 + `renderWholeDateTimeText` 1)이다.

```tsx
import DateTimeText from "~/shared/ui/date-time-text/date-time-text";
import { formatDateTime } from "~/widgets/ec";

<dd>
  <DateTimeText value={formatDateTime(order.orderedAt)} />
</dd>
```

적용하지 않는 자리:

- 날짜만(`formatKstDate`) 그리는 자리. 분리 결과가 `null`이라 효과가 없으므로 문자열을 그대로 쓴다.
- 문장 일부(예: "… 기준" 설명)처럼 값 전체가 일시가 아닌 문자열.
- 부모 글자색이 이미 gray-500인 자리(`.ec-order-detail__meta`·`.ec-admin-seller-profile__meta`·`.ec-text-muted`·`.ec-cell-lines__secondary`·`.ec-order-progress__time`·`.maintenance-setting__meta-item`). 흐림이 보이지 않는다.
- 글자 전체가 gray-500인 표 열(`col-muted`). 그래서 일시 열(`formatDateTime`)에는 `col-muted`를 쓰지 않는다. 날짜만 쓰는 열은 `col-muted`를 유지해도 된다. 확인 기준에서 `col-muted` 날짜 열 4곳은 모두 `formatDate` 열이다(`git grep -n col-muted -- src`).
- 부모가 `display: inline-flex`인 자리에서 `라벨: <DateTimeText />`로 나누면 라벨 끝 공백이 익명 flex item 끝에서 사라진다. 그런 자리에 적용하려면 라벨과 값을 한 inline 요소로 묶는다.

## 수정 규칙

- 분리 규칙(어떤 문자열을 일시·기간으로 볼지)은 `splitKstDateTimeDisplay`에서만 바꾼다. 컴포넌트·공용 지점에서 정규식·`split`으로 따로 나누거나 판정을 복사하지 않는다.
- 조각을 이어 붙인 결과가 `value`와 같다는 전제(글자 추가·삭제 없음)를 깨지 않는다. 구분자 표시를 바꾸려면 함수 계약부터 바꾼다.
- 흐림 색을 바꿀 때는 흰 배경과 표 머리 배경 대비 4.5:1 이상을 확인하고 이 문서의 대비 값을 갱신한다.
- `renderWholeDateTimeText`의 판정이나 반환을 바꾸면 위 자동 감지 네 지점의 출력이 함께 바뀐다.
- props를 더하거나 바꾸면 자동 감지 네 지점과 직접 사용처를 함께 확인한다.

## 함께 고칠 테스트

- `{{PATH:admin-ui:tests.kst-date-util-test}}`: 분리 함수 `splitKstDateTimeDisplay`의 일시·기간·`null` 테스트. 컴포넌트·helper 단위 테스트는 없다.
- 표시 확인은 화면에서 한다(표 `text`·`custom` 셀, 상세 `dd`, 이력 `at`, 직접 사용 6곳).
