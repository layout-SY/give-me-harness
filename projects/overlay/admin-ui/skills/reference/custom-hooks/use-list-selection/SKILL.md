---
name: hook-use-list-selection
description: {{PROJECT_NAME}}의 useListSelection 훅(src/shared/lib/hooks/use-list-selection.ts) 사용 및 수정 가이드. 목록 다중 선택의 쪽 간 누적, 전체 토글, 선택 상한과 비우는 시점을 다룰 때 사용.
---

# useListSelection

확인 범위: 2026-11-19 admin-ui `sy-main` `4ee1c23`의 소스·사용처·테스트 파일을 읽어 확인했다. 테스트는 실행하지 않았다.

## 대상

- `{{PATH:admin-ui:shared.lib.hooks.use-list-selection}}`
- `{{PATH:admin-ui:shared.ui.table.utils.toTableSelection}}` (공용 Table 어댑터, `table` 스킬 참고)
- `{{PATH:admin-ui:tests.use-list-selection-test}}`

**명명 내보내기다.** `~/shared/lib/hooks/use-list-selection`에서 직접 import한다.

## 계약

```ts
const selection = useListSelection<TItem, TId extends string | number>({ items, getId, canSelect });
```

| 인자 | 기본값 | 설명 |
| --- | --- | --- |
| `items` | 필수 | 지금 쪽에서 고를 수 있는 항목. 표시 순서대로 준다 |
| `getId` | 필수 | `(item) => TId` |
| `canSelect` | 항상 `true` | `(id, selected) => boolean`. 아직 고르지 않은 항목을 더 고를 수 있는지 판정한다 |

반환 `ListSelection`은 `selectedItems`, `selectedIds`, `selectedCount`, `isSelected(id)`, `isSelectable(id)`, `isAllSelected`, `onToggle(id)`, `onToggleAll()`, `reset()`이다.

동작에서 알아야 할 점은 다음과 같다.

- 상태는 id가 아니라 **항목 객체 배열**이다. `items`가 바뀌어도 고른 항목은 고른 순서대로 남는다. 다른 쪽에서 고른 항목도 이름 등 표시 정보를 유지한다.
- `onToggle`은 지금 `items`에 있는 id만 바꾼다. 없는 id는 무시한다.
- `onToggleAll`은 지금 `items`만 다룬다. 모두 선택이면 지금 쪽 선택만 해제하고, 아니면 표시 순서대로 `canSelect`가 허용하는 동안 끝에 추가한다. 다른 쪽 선택은 그대로 둔다.
- `items`가 비어 있으면 토글·전체 토글을 무시하고 선택은 유지한다.
- `canSelect`가 false면 새로 고르지 않는다. 이미 고른 항목의 해제는 막지 않는다.
- `isAllSelected`는 지금 `items`의 후보(고른 항목 + 고를 수 있는 항목) 기준이다. 후보가 없으면 false다.
- `reset()`은 모든 쪽의 선택을 비운다.
- 반환 객체와 함수는 매 렌더 새로 만들어진다. 고정 참조가 아니다.

## 사용처

| 화면 | 위치 | 사용 방식 |
| --- | --- | --- |
| EC 상품 목록 | `{{PATH:admin-ui:pages.ec-product.hook.use-ec-product-controllers}}` | 상품 id. 비움: 상태 탭 변경, 검색 제출, 초기화 |
| EC 주문 목록 | `{{PATH:admin-ui:pages.ec-order.hook.use-ec-order-controllers}}` | 주문 id. 비움: 검색 제출, 초기화 |
| EC 관리자 문의 목록 | `{{PATH:admin-ui:pages.ec-admin-inquiry.hook.use-ec-admin-inquiry-controllers}}` | `canRequestAnswer` 행만 `items`로 준다. 비움: 검색 제출, 초기화, 답변 요청 성공 |
| 아이템 목록 일괄 상태 변경 | `{{PATH:admin-ui:pages.item.hook.use-item-list-batch-status}}` | placeholder 동안 `items`를 비워 토글을 막고 선택 수는 유지한다. 요청 `itemIds`는 복사 후 id 오름차순. 비움: 검색 제출, 초기화, 변경 성공 |
| 이벤트 아이템 검색 팝업 | `{{PATH:admin-ui:widgets.event-admin.hook.use-event-item-search}}` | `{ id, name }` 항목과 `canSelect`로 상한을 둔다. 비움: 열기, 확인, 닫기 |

EC 화면은 `{{PATH:admin-ui:widgets.ec.model.ec-common-types}}`의 `EcRowSelection`(`selectedIds`, `isSelected`, `onToggle`, `onToggleAll`)으로 View에 넘긴다.

이전 EC 전용 훅 `useEcSelection`(use-ec-selection.ts)과 `{{PATH:admin-ui:widgets.ec.dir}}`의 `toTableSelection`(ec-table-selection.ts)은 삭제됐다. 사용하거나 복원하지 않는다. EC 판매자 입점 검수 목록은 `6feb91c`에서 일괄 처리가 제거되어 이 훅을 쓰지 않는다.

## 사용 기준

- 목록 다중 선택은 이 훅 + `toTableSelection` + Table `selection` 조합을 사용한다. 선택 상태를 화면마다 `Set`이나 배열로 따로 만들지 않는다.
- **쪽 이동·페이지 크기·정렬 변경으로 선택을 풀지 않는다.** 비우는 시점은 소비자 handler에서 `reset()`으로 정한다. 현재 사용처는 검색 제출(입력 검증 결과와 무관), 초기화, 탭 변경, 일괄 처리 성공에서 비운다. 실패하면 유지한다.
- 잠금·읽기 전용·조회 중 같은 차단 조건은 hook에 넣지 않는다. 소비자가 handler를 감싸거나 `items`를 비워 막는다.
- 고를 수 없는 행은 `items`에서 빼거나 `canSelect`로 막는다. Table 체크박스 비활성은 `toTableSelection`의 `isRowSelectable`과 맞춘다.
- 상한은 `canSelect`로 둔다. 전체 토글의 남은 자리 처리는 hook이 한다.
- 일괄 요청은 `selectedIds`로 모든 쪽 선택을 보낸다. 정렬이 필요하면 복사해서 정렬하고 원본 배열은 바꾸지 않는다.

## 수정 규칙

- 쪽 간 누적 유지와 "지금 `items`만 토글"은 모든 사용처의 공통 동작이다. 바꾸려면 사용자 승인을 받고 사용처를 전수 확인한다.
- 차단 조건이나 자동 비움을 hook 안에 추가하지 않는다. 화면별 비우는 시점이 다르다.
- `canSelect`가 해제를 막지 않는 규칙을 유지한다. 상한에 걸린 선택을 풀 수 없게 된다.
- 반환 키 이름은 `EcRowSelection`과 `toTableSelection`의 입력 계약과 짝이다. 이름을 바꾸면 함께 고친다.
- 동작을 바꾸면 `{{PATH:admin-ui:tests.use-list-selection-test}}`와 사용처 테스트(`{{PATH:admin-ui:tests.item-list-batch-selection-test}}`, `{{PATH:admin-ui:tests.ec-admin-controllers-test}}`)를 함께 갱신한다.
