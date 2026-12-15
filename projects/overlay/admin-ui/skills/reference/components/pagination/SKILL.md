---
name: component-pagination
description: {{PROJECT_NAME}}의 공용 Pagination(src/shared/ui/pagination) 사용 및 수정 가이드. 10개 단위 페이지 묶음과 1-based 페이지 계약, 좁은 폭 가로 스크롤과 세로 wheel 스크롤 연결을 다룰 때 사용.
---

# Pagination

스타일 절은 2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다.

## 대상

- `{{PATH:common:shared.ui.pagination.pagination}}`
- `{{PATH:common:shared.ui.pagination.pagination-css}}`

## 계약

`@heroui/react`의 `Pagination`을 감싼 래퍼다.

| prop | 기본값 | 설명 |
| --- | --- | --- |
| `page` | `0` | 현재 페이지. **1-based다** |
| `pageCount` | `0` | 전체 페이지 수 |
| `handler` | 필수 | `(page: number) => void` |

페이지 번호는 `getValues`가 10개 단위 묶음으로 계산한다. 현재 페이지가 속한 10단위 구간만 노출하며 `pageCount`를 넘지 않는다. `page`가 10의 배수면 이전 구간에 속하도록 보정한다.

- 이전 버튼은 `page - 1 <= 0`일 때 비활성이다.
- 다음 버튼은 `page >= pageCount`일 때 비활성이다.
- 현재 페이지 링크는 활성인 동시에 비활성이다. 중복 호출을 막는다.

## 스타일

```css
.pagination {
  max-width: 100%;
  overflow-x: auto;
  overscroll-behavior-inline: contain;
  overscroll-behavior-y: auto;
}

.pagination__content {
  width: max-content;
  min-width: 100%;
}
```

- 좁은 폭에서 번호가 넘치면 `.pagination` 안에서 가로로 스크롤한다. 가로 넘침은 `overscroll-behavior-inline: contain`으로 안에서 멈춘다.
- 전역 리셋 `_default.css`가 모든 요소에 `overscroll-behavior-y: none`을 준다. `overflow-x: auto`인 `.pagination`은 세로 축도 스크롤 컨테이너가 되므로, 그대로 두면 페이지네이션 위 세로 wheel이 문서 스크롤로 이어지지 않는다. `overscroll-behavior-y: auto`가 이를 되돌린다.
- 이 파일은 cascade layer 밖이고 HeroUI `.pagination`과 전역 리셋은 layer 안이라 이 값이 이긴다.
- 표 아래 간격(`.table > .pagination`의 `margin-top: 1rem`, 구분선 없음)과 표 카드 안 여백은 `table`·`table-card` 문서가 다룬다.

## 사용 기준

- 페이지는 1부터 센다. 0-based 인덱스를 그대로 넘기지 않는다.
- 페이지 크기와 총 개수 계산은 소비처 책임이다. 이 컴포넌트는 `pageCount`만 받는다.
- 표 목록은 `table`의 데이터 흐름과 함께 사용한다. 확인 기준에서 이 컴포넌트를 직접 import하는 곳은 공용 Table(`{{PATH:common:shared.ui.table.table}}`) 한 곳이다(`git grep -n "pagination/pagination" -- src`).

## 수정 규칙

- `getValues`의 10단위 묶음 규칙은 화면 전반의 페이징 UX 계약이다. 임의로 바꾸지 않는다.
- 1-based 전제를 0-based로 바꾸지 않는다. 모든 소비처가 함께 깨진다.
- 경계 비활성 조건을 완화하면 범위를 벗어난 페이지 요청이 발생한다.
- `.pagination`의 `overscroll-behavior-y: auto`를 지우면 페이지네이션 위에서 페이지 세로 스크롤이 막힌다(전역 리셋이 `none`이다). `overscroll-behavior-inline: contain`과 함께 유지한다.
- 화면 CSS에서 `.pagination`에 padding·border를 다시 주지 않는다. 정적 표에서 숨길 때만 화면 범위 `display: none`을 쓴다(`table` 문서 "내장 페이지네이션").

## 함께 고칠 테스트

- Pagination만 단언하는 테스트는 없다. 표 아래 렌더 여부는 `{{PATH:admin-ui:tests.table-pagination-test}}`가 HeroUI 루트 `data-slot="pagination"` 개수로 확인한다. HeroUI 판올림이나 래퍼 마크업 변경 때 이 테스트를 함께 본다.
