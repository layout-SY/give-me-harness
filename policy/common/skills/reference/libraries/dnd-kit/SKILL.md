---
name: reference-ui-library-dnd-kit
description: admin-ui의 @dnd-kit 기반 공용 어댑터 SortableList로 세로 목록 순서를 드래그·키보드로 바꿀 때 확인할 버전·입력·접근성·스타일 계약.
---

# dnd-kit

이 문서의 구현 근거는 프로젝트별 절에 한정한다. user-ui `sy-main`(`ce0f151`, 2026-11-10)에는 `@dnd-kit/*`가 선언되어 있지 않다.

## admin-ui

### 목적과 확인 범위

세로 한 줄 목록의 순서 변경을 공용 어댑터로 제공한다. 2026-11-10 `sy-main` `c30f265`을 확인했다. 선언·설치는 `@dnd-kit/core ^6.3.1`→6.3.1, `@dnd-kit/sortable ^10.0.0`→10.0.0, `@dnd-kit/utilities ^3.2.2`→3.2.2, 전이 의존 `@dnd-kit/accessibility` 3.1.1이다. 공식 문서와의 원문 대조는 하지 않았고 계약은 어댑터 코드 기준이다.

- 어댑터: `{{PATH:admin-ui:shared.ui.sortable-list.sortable-list}}`(default export `SortableList`, `be2af72`)·`sortable-list.css`(핸들 공용 규칙 `e518b92`). `@dnd-kit/*` import는 이 파일에만 있다.
- 직접 사용처: `{{PATH:admin-ui:features.image-manager.ui.components.ImageSlotList}}`, `{{PATH:admin-ui:pages.video.ui.playlist-editor-view}}`, `{{PATH:admin-ui:pages.cp-survey.ui.cp-survey-create-view}}`, `{{PATH:admin-ui:pages.menu-management.ui.menu-management-view}}`. `ImageManager layout="list"`를 통해 `{{PATH:admin-ui:pages.tutorial.dir}}`·`{{PATH:admin-ui:pages.npc.dir}}`가 간접 사용한다.
- 제외: 격자·가로 정렬, 목록 간 이동, 가상 스크롤, `DragOverlay`. 어댑터는 `verticalListSortingStrategy`만 쓴다. 필요하면 어댑터 확장을 먼저 확인받는다.

### 어댑터 계약

| prop | 필수·기본값 | 계약 |
| --- | --- | --- |
| `items` | 필수 | `readonly TItem[]`. 순서 배열은 호출부가 소유한다 |
| `getItemId` | 필수 | `(item, index) => string`. 목록 안에서 고유. 항목 추가·삭제가 있으면 안정적인 key를 쓴다 |
| `onMove` | 필수 | `(from, to) => void`. 위치가 바뀐 드롭에서만 한 번 호출한다. 같은 자리·목록 밖 드롭은 호출하지 않는다. 재배치는 호출부가 한다 |
| `renderItem` | 필수 | `(item, index, handle) => ReactNode`. `handle`은 어댑터가 만든 핸들 버튼이며 행 안 원하는 위치에 둔다 |
| `getHandleLabel` | 필수 | 핸들 `aria-label`. 순번과 항목 이름을 포함한다 |
| `handleContent` | 필수 | 핸들 안 아이콘. 선례는 `~/shared/assets/icons/menu.icon` |
| `handleClassName` | 선택 | `sortable-list__handle`에 덧붙는 배치 수정자(margin·flex-shrink 등) |
| `disabled` | `false` | 정렬 전체와 핸들 버튼을 막는다. 항목 안의 다른 버튼은 호출부가 막는다 |
| `className` | 선택 | `ul.sortable-list`에 덧붙는 class |

- 재배치는 `{{PATH:admin-ui:shared.lib.utils.array-move-util}}`의 `moveArrayItem(items, from, to)`을 쓴다. 정수가 아니거나 범위 밖이거나 같은 위치면 원본 참조를 돌려주고 입력 배열은 바꾸지 않는다. 여섯 사용처(image-manager, cp-survey, menu-management, video, tutorial, npc)가 이 함수에 위임한다(`e518b92`, 단위 테스트 `{{PATH:admin-ui:tests.array-move-util-test}}`).
- 내부 구성: `DndContext`(`closestCenter`) + `SortableContext`(`verticalListSortingStrategy`) + 항목별 `useSortable`. 센서는 `PointerSensor`(5px 이동 후 시작)와 `KeyboardSensor`(`sortableKeyboardCoordinates`)다. 항목 `li`에 transform·transition과 드래그 중 `is-dragging`을 적용한다.
- 한 화면에 `SortableList`를 여러 개 두면 각자 독립된 `DndContext`라 목록 사이 이동은 되지 않는다(`menu-management` 구획별 목록).
- `ImageManager layout="list"`를 쓰는 화면은 `SortableList`를 직접 다루지 않는다. 순서 변경도 `onChange` 전체 배열로 받는다.

### 접근성과 스타일

- 핸들은 `<button type="button">`이며 dnd-kit `attributes`·`listeners`는 핸들에만 붙는다. 키보드는 Space로 잡기, 화살표로 이동, Space로 놓기, Esc로 취소다.
- `DndContext`에 `accessibility`를 넘기지 않으므로 스크린리더 안내는 설치본 기본 영문이다. 화면 안내 문구는 호출부가 둔다(예: `cp-survey-create-view.tsx`의 "핸들을 끌거나 핸들에서 Space와 화살표 키로 순서를 바꿀 수 있습니다.").
- `sortable-list.css`가 목록의 세로 배치·간격 0.5rem·드래그 중 표시와 핸들 기본 모양을 정한다. 핸들은 1.75rem 정사각형, `cursor: grab`, `touch-action: none`, `:focus-visible` outline, `:disabled`의 `cursor: not-allowed`·반투명, 안쪽 svg 1.25rem이다. 화면은 `handleClassName`으로 배치 수정자만 둔다. 핸들 모양을 화면 CSS에서 다시 정의하지 않는다.
- 정렬 행을 표처럼 보이게 할 때는 공용 `Table` 대신 `table.css` class만 붙인다(`playlist-editor-view.tsx`·`video.css`).

```tsx
import menuIcon from "~/shared/assets/icons/menu.icon";
import SortableList from "~/shared/ui/sortable-list/sortable-list";

<SortableList
  items={fields.videos}
  getItemId={(video) => `video-${video.videoId}`}
  disabled={isLocked}
  onMove={fields.onMoveVideo}
  getHandleLabel={(video, index) => `${index + 1}번째 영상 '${formatVideoText(video.name)}' 순서 이동`}
  handleContent={menuIcon}
  handleClassName="playlist-videos__handle"
  renderItem={(video, index, handle) => <div className="playlist-videos__row table__row">{/* … */}{handle}</div>}
/>
```

### 변경·검증

admin-ui에는 DOM 테스트 도구가 없다. 어댑터 변경 후 lint·build를 실행하고 화면에서 포인터 드래그, 키보드 정렬, disabled, 터치 스크롤 차단을 확인한다. major 갱신 시 센서·전략 API와 기본 안내 문구를 다시 확인한다.

## 중앙 등록

- 세션 초안: admin-ui `튜토리얼-UI-2차-마무리`(2026-10-02), `swagger-api-명세-대조/tasks/parcels-video-ui`·`npc-관리-API-화면/tasks/npc-admin`(2026-10-15)의 `unknown/ui-library-skills/dnd-kit/SKILL.md`.
- 2026-11-10 `sy-main` 코드와 대조해 등록했다. 초안의 "핸들 크기·`cursor`·`touch-action`은 호출부가 정한다"는 `e518b92`에서 공용 CSS로 옮겨져 위 계약으로 바꿨다. `ImageManager`의 세부 계약은 features 영역이라 넣지 않았다.
