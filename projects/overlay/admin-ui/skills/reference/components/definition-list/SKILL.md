---
name: component-definition-list
description: {{PROJECT_NAME}}의 정의 목록(src/shared/ui/definition-list) 사용 및 수정 가이드. 상세 패널의 라벨-값 배치와 layout 선택, 일시 값의 시간 흐림 표시를 다룰 때 사용.
---

# DefinitionList

일시 값 표시 절은 2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다.

## 대상

- `{{PATH:admin-ui:shared.ui.definition-list.definition-list}}` (기본 export `DefinitionList`, type `DefinitionItem`)
- `{{PATH:admin-ui:shared.ui.definition-list.definition-list-css}}`
- 일시 판정 helper: `{{PATH:admin-ui:shared.ui.date-time-text.render-whole-date-time-text}}`의 `renderWholeDateTimeText`

## 계약

시맨틱 `<dl>`로 라벨-값 쌍을 렌더링한다.

| prop | 기본값 | 설명 |
| --- | --- | --- |
| `items` | 필수 | `{ label: string; value: ReactNode }[]` |
| `layout` | `"inline"` | `inline \| rows \| stack \| grid` |
| `columns` | `2` | `1 \| 2 \| 3 \| 4`. `grid`·`rows`에서만 쓰인다 |
| `labelWidth` | `"6rem"` | 라벨 폭. `grid`·`rows`에서만 쓰인다 |

layout 의미는 다음과 같다.

- `inline`: 한 줄 나열. 기본 정보 요약용
- `rows`: 한 행에 "라벨 값". **상세 패널 기본형**
- `stack`: 라벨 위, 값 아래
- `grid`: 라벨 폭 고정 n열 정렬

`grid`와 `rows`일 때만 CSS 변수 `--definition-columns`, `--definition-label-w`를 인라인 style로 내린다. 다른 layout에서 `columns`·`labelWidth`를 넘겨도 반영되지 않는다.

## 일시 값 표시

- `dd.definition-list__value` 안을 `renderWholeDateTimeText(item.value)`로 그린다. helper와 `DateTimeText` 계약은 `date-time-text` 문서가 다룬다.
- `value`가 **문자열**이고 그 전체가 일시·기간(`splitKstDateTimeDisplay`가 null이 아님: `YYYY-MM-DD, HH:mm[:ss]` 또는 양쪽 모두 그 형식인 `A ~ B`)이면 `DateTimeText`로 그린다. 시간 조각만 `--clr-gray-500`이고 날짜는 값 색(`--clr-gray-900`)이다.
- 마크업: `dd.definition-list__value > span.date-time-text > ("YYYY-MM-DD, " + span.date-time-text__time)`. 보이는 글자와 읽기 순서는 원문과 같다.
- 문자열이 아닌 값(`StatusBadge`·링크 등 ReactNode, 숫자)과 일시가 아닌 문자열(날짜만, `-`, "… 기준" 같은 문장)은 그대로다.

## 사용 기준

- 상세 패널의 속성 나열은 이 컴포넌트를 사용한다. 표나 div 조합으로 만들지 않는다.
- 상세 패널 기본형은 `layout="rows"`다.
- `value`는 `ReactNode`이므로 `StatusBadge`나 링크를 그대로 넣을 수 있다.
- 항목 키는 `label + index` 조합이다. 같은 라벨이 반복돼도 안전하다.
- 일시 값은 `formatKstDateTime` 등의 결과 문자열을 `value`에 그대로 넣는다. `DateTimeText`로 직접 감싸지 않는다(감싼 ReactNode도 보이는 결과는 같지만 중복이다).
- 일시를 다른 글·마크업과 함께 넣는 값(예: 일시 + 배지)은 자동 감지되지 않는다. 그 안의 일시는 호출부가 `DateTimeText`(`{{PATH:admin-ui:shared.ui.date-time-text.date-time-text}}`)로 직접 감싼다.
- 사용처를 다시 셀 때: `git grep -l "definition-list/definition-list" -- src`. 확인 기준은 38개 파일이다.

## 수정 규칙

- `<dl>/<dt>/<dd>` 시맨틱 구조를 `div`로 바꾸지 않는다.
- `is-{layout}` 클래스와 두 CSS 변수는 CSS 계약이다. layout을 추가하면 CSS도 함께 추가한다.
- `columns`·`labelWidth`가 일부 layout에서만 유효한 현재 동작을 바꾸려면 CSS를 함께 확인한다.
- 일시 판정은 `renderWholeDateTimeText`(내부적으로 `splitKstDateTimeDisplay`)에만 맡긴다. 이 컴포넌트에 정규식이나 별도 판정 함수를 두지 않는다.
- 문자열 값 처리를 바꾸면 위 사용처 전체의 상세 표시가 함께 바뀐다.

## 함께 고칠 테스트

- 일시 판정: `{{PATH:admin-ui:tests.kst-date-util-test}}`(`splitKstDateTimeDisplay`).
- 이 컴포넌트의 마크업을 직접 단언하는 테스트는 없다. `{{PATH:admin-ui:tests.ec-seller-api-test}}`는 판매자 주문서 인쇄 시트의 `DefinitionList` 라벨→값 글자를 태그를 뺀 글자로 비교하므로 일시 감싸기에 영향을 받지 않는다. 값 글자나 라벨 구조를 바꾸면 이 테스트를 함께 본다.
