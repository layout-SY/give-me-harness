---
name: component-image-manager
description: {{PROJECT_NAME}}의 이미지 업로드·정렬 관리자(src/features/image-manager) 사용 및 수정 가이드. 아이템·NPC·튜토리얼의 이미지 칸(tile)·순서 목록(list), uploadApi 연결, 칸 크기 화면별 덮어쓰기, 안내 문구 배치를 다룰 때 사용.
---


# ImageManager

## 확인 기준

2026-11-26 `sy-main` `a59e70a`(아이템 폼 정리 `f6c5d1a` 병합 뒤)에서 확인했다. 위치는 `{{PATH:common:shared.ui.dir}}`가 아니라 기능 슬라이스 `{{PATH:admin-ui:features.image-manager.dir}}`이며, 세 화면이 함께 쓰는 재사용 UI라 이 카탈로그에 둔다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

2026-12-15 admin-ui `sy-main` `30bb23a`에서 사용처 확인 명령과 그 결과만 다시 확인해 고쳤다. 공개 계약과 다른 절은 다시 검증하지 않았다.

## 대상

- 공개 import: `~/features/image-manager/ui`(`{{PATH:admin-ui:features.image-manager.ui.index}}`)
  - `ImageManager`(named export)
  - 타입 `ImageManagerProps`, `UploadApiFunction`
  - `ImageManagerTileProps`·`ImageManagerListProps`는 `types.ts`에만 있고 `index.ts`에서 내보내지 않는다.
- 내부(외부 import 없음, 확인 시점 `git grep` 기준)
  - `ui/ImageManager.tsx`·`ui/ImageManager.css`: 분기와 tile 구현(`ImageTiles`)
  - `ui/components/ImageSlotItem.tsx`·`.css`(tile 칸), `ImageSlotAdd.tsx`·`.css`(tile 추가 칸), `ImageSlotList.tsx`·`.css`(list 구현), `ImageSlotRow.tsx`·`.css`(list 한 줄)
  - `ui/hooks/useImageSlots.tsx`(배열 조작 + 업로드), `ui/hooks/useImageUpload.tsx`(형식 검사·FormData·업로드)
  - `lib/image-slots.ts`: `appendImageSlot`·`removeImageSlot`·`replaceImageSlot`·`moveImageSlot`(원본을 바꾸지 않고 새 배열, 범위 밖 index는 원본과 같은 내용)
  - `ui/hooks/useImageDelete.ts`: 확인 시점 사용처 없음
- 의존하는 공용 자산: `ImageFileInput`(`~/shared/ui/image-file-input/image-file-input`), `Thumbnail`(`size="fill"`), `Button`, `useDialog`, `SortableList`(list, dnd-kit 어댑터), `IMAGE_ACCEPT_DEFAULT`(`~/shared/lib/image-file`), `useApi`.

## 계약

`layout`으로 두 형태를 고른다. 생략하면 tile이다.

### 공통 props(`ImageManagerBaseProps`)

| prop | 타입·기본값 | 의미 |
| --- | --- | --- |
| `uploadApi` | `UploadApiFunction = (formData: FormData) => Promise<string>`, 필수 | 업로드 후 이미지 URL을 돌려준다. `useApi().execute`로 감싸 부른다 |
| `maxImages` | `number`, tile `5`·list `20` | 칸 최대 개수 |
| `isEditing` | `boolean`, 필수 | 편집 모드. 추가·삭제·교체·정렬은 편집 중에만 보인다 |
| `onPreview` | `(url: string, index: number) => void`, 필수 | 이미지가 있는 칸의 미리보기. index는 칸 위치. 빈 칸은 대상이 아니다 |
| `accept` | `readonly string[]`, `IMAGE_ACCEPT_DEFAULT` | 파일 선택 창 형식과 업로드 전 `includes(file.type)` 검사 |
| `scope` | `string`, `SCOPE.WEB`(`"WEB"`) | FormData `type` 값 |
| `className` | `string`, `""` | 루트에 덧붙인다(tile 루트 `.image-manager`, list 루트 `.image-slot-list`) |
| `disabled` | `boolean`, `false` | 아래 형태별 동작 참고 |

### tile(`layout?: "tile"`, `ImageManagerTileProps`)

| prop | 타입 | 의미 |
| --- | --- | --- |
| `images` | `string[]` | URL 목록 |
| `onChange` | `(images: string[]) => void` | 추가·삭제 뒤 전체 배열 |

- 렌더: `<div class="image-manager {className}"><div class="image-manager__slots">`에 칸(`ImageSlotItem`)과, `isEditing && images.length < maxImages`일 때 추가 칸(`ImageSlotAdd`)을 가로로 둔다(`flex`, `nowrap`, `gap 0.75rem`, `overflow-x: auto`).
- 추가 칸은 `disabled || isUploading`이면 비활성이다. `disabled`는 추가 칸에만 적용되고, 편집 중 칸의 삭제 버튼에는 적용되지 않는다.
- 칸: 편집 중이면 `div role="button" tabIndex=0`(Enter·Space로 미리보기)과 오른쪽 위 삭제 버튼, 편집 중이 아니면 미리보기 `button`. 이미지는 `Thumbnail size="fill"`, alt `"이미지 N"`.
- 추가 칸: `ImageFileInput`(`ariaLabel="이미지 파일 선택"`)의 트리거 `button.image-slot-add`. 아이콘만 그린다(tile에서 `label`을 넘기지 않는다).

### list(`layout: "list"`, `ImageManagerListProps`)

| prop | 타입·기본값 | 의미 |
| --- | --- | --- |
| `images` | `readonly (string \| null)[]` | 칸 순서가 저장 순서. `null`은 빈 칸 |
| `onChange` | `(images: (string \| null)[]) => void` | 채우기·교체·삭제·이동·빈 칸 추가 뒤 전체 배열 |
| `canAddSlot` | `boolean`, 생략 시 `images.length < maxImages` | "칸 추가" 버튼 활성 여부 |
| `slotGuide` | `ReactNode`, 선택 | 이미지가 있는 칸 오른쪽 안내(`white-space: pre-line`) |
| `emptySlotLabel` | `string`, `"이미지를 선택해 주세요"` | 빈 칸 업로드 영역 문구 |
| `addSlotLabel` | `string`, `"칸 추가"` | 추가 버튼 문구 |
| `addSlotCaption` | `ReactNode`, 선택 | 추가 버튼 아래 `p.cp-caption` |
| `removeConfirm` | `{ header: string; content: ReactNode }`, 선택 | 이미지가 있는 칸을 지우기 전 `Dialog.confirm`. 빈 칸은 확인하지 않는다 |

- 잠금: `!isEditing || disabled || isUploading`이면 정렬·교체·삭제·추가가 막힌다.
- 한 줄(`ImageSlotRow`): 번호, 정렬 핸들(편집 중), 빈 칸 버튼 또는 미리보기 버튼(`aria-label="이미지 N 미리보기"`)과 `slotGuide`, 편집 중 "수정"(이미지가 있을 때)·"삭제" 버튼. 빈 칸 버튼과 "수정"이 같은 `ImageFileInput`(`ariaLabel="이미지 N 파일 선택"`)을 연다.
- 정렬은 `SortableList`가 맡고 칸 위치를 ID로 쓴다(`slot-${index}`). 핸들 이름 `"이미지 N 순서 이동"`.
- "칸 추가" 영역은 편집 중에만 보인다.

### 업로드 동작(`useImageUpload`)

- `accept.includes(file.type)`가 거짓이면 `Dialog.alert`로 "이미지 첨부는 JPG, PNG만 가능합니다."를 보이고 업로드하지 않는다. 이 문구는 `accept`와 관계없이 고정이다.
- FormData에 `file`과 `type`(= `scope`)을 넣고 `uploadApi`를 부른다. 진행 중 `isUploading`이 true다. URL을 받으면 tile은 끝에 붙이고, list는 그 칸을 채운다.
- 크기·용량 검사는 하지 않는다.

### 안내 문구

- **컴포넌트는 업로드 안내 문구를 그리지 않는다.** 공용 권장 안내 줄(`ImageUploadGuide`, `.image-manager__guide`·`.image-slot-list__guide`)은 2026-11-26 `f6c5d1a`에서 지웠다.
- 안내는 화면이 둔다. list는 `slotGuide`·`addSlotCaption`으로 넘길 수 있고, tile은 안내 prop이 없어 화면이 `ImageManager` 바깥에 둔다.

### 칸 크기

- 공용 기본: tile 칸·추가 칸 `4.5rem × 4.5rem`(`ImageSlotItem.css`·`ImageSlotAdd.css`), 추가 아이콘 `1.25rem`, 삭제 버튼 `1rem`(위·오른쪽 `0.25rem`), 삭제 아이콘 `0.75rem`. list 미리보기 틀 `8rem`·16:9, 빈 칸 최소 높이 `4.5rem`.
- 화면마다 크기를 바꿀 때는 공용 CSS를 고치지 않고 화면 CSS에서 범위 선택자로 덮어쓴다. 선례는 아이템 폼(`{{PATH:admin-ui:pages.item.ui.item-css}}`)이다.

```css
/* 아이템 폼만 공용 칸(4.5rem)을 3배로, 칸 안 버튼·아이콘·문구는 2배로 덮어쓴다. */
.item-form__basic .image-manager .image-slot-item,
.item-form__basic .image-manager .image-slot-add { width: 13.5rem; height: 13.5rem; }
.item-form__basic .image-manager .image-slot-add { gap: 0.5rem; }
.item-form__basic .image-manager .image-slot-add > svg { width: 2.5rem; height: 2.5rem; }
.item-form__basic .image-manager .image-slot-add > span { font-size: 1.5rem; }
.item-form__basic .image-manager .image-slot-item__remove { top: 0.5rem; right: 0.5rem; width: 2rem; height: 2rem; }
.item-form__basic .image-manager .image-slot-item__remove > svg { width: 1.5rem; height: 1.5rem; }
```

- 화면 래퍼 class + `.image-manager`로 범위를 좁혀 명시도로 공용 규칙(단일 class)을 이긴다. `ImageManager`에 `className`을 넘기지 않아도 된다.
- `.image-manager`는 tile 루트에만 있다. list 루트는 `.image-slot-list`이므로 list 화면은 그 class로 범위를 잡는다.
- 이미지는 `Thumbnail size="fill"`이 칸을 채우므로 따로 크기를 정하지 않는다.

## 사용처(확인 시점)

`git grep -n "~/features/image-manager" -- src tests`로 다시 확인한다. 확인 기준 결과는 4줄(아래 세 화면 + 아이템 폼 타입)이다. 단위 테스트(`image-manager-slots.test.mjs`)는 공개 import가 아니라 파일 경로로 불러오므로 이 명령에 잡히지 않는다.

| 화면 | layout | 주요 props | 안내 위치 |
| --- | --- | --- | --- |
| 아이템 폼(`{{PATH:admin-ui:pages.item.ui.item-form-sections}}`) | tile | `maxImages={1}`, `isEditing={!isDisabled}`, `disabled={!image.canUpload \|\| image.isBusy}`, accept·scope·className 생략 | `ImageManager` 아래 `p.cp-caption.item-form__image-caption`("JPG·PNG 1장" 또는 서브 카테고리 선택 안내). 위에 이름표 `span.cp-field-label` "이미지". 칸 크기는 `item.css`에서 덮어쓴다 |
| NPC 편집(`{{PATH:admin-ui:pages.npc.ui.npc-editor-view}}`) | list | `canAddSlot`, `emptySlotLabel`, `addSlotLabel="이미지 추가"`, `addSlotCaption`(빈 칸이 있을 때), `removeConfirm` | `SectionCard` `description`, `addSlotCaption`, 목록 아래 빈 목록·오류 `cp-caption` |
| 튜토리얼 편집(`{{PATH:admin-ui:pages.tutorial.ui.tutorial-editor-view}}`) | list | `maxImages`, `canAddSlot`, `slotGuide={TUTORIAL_IMAGE_GUIDE}`, `emptySlotLabel`, `addSlotLabel="페이지 추가"`, `addSlotCaption`, `removeConfirm` | `SectionCard` `description`, `slotGuide`, `addSlotCaption` |

- 아이템 폼 타입 `{{PATH:admin-ui:pages.item.model.item-form-types}}`가 `UploadApiFunction`을 가져다 쓴다.

```tsx
import { ImageManager } from "~/features/image-manager/ui";

// tile(아이템 폼)
<ImageManager
  images={image.imageUrls}
  maxImages={1}
  isEditing={!isDisabled}
  disabled={!image.canUpload || image.isBusy}
  uploadApi={image.uploadApi}
  onChange={image.onImagesChange}
  onPreview={image.onPreview}
/>

// list(튜토리얼)
<ImageManager
  layout="list"
  images={fields.images}
  maxImages={fields.maxImages}
  canAddSlot={fields.canAddImage}
  isEditing={fields.isReady}
  disabled={isLocked}
  uploadApi={fields.uploadApi}
  onChange={fields.onImagesChange}
  onPreview={(_url, index) => preview.onOpen(index)}
  slotGuide={TUTORIAL_IMAGE_GUIDE}
  emptySlotLabel="순서대로 등록하여 주세요"
  addSlotLabel="페이지 추가"
  addSlotCaption={`최대 ${fields.maxImages}페이지까지 추가 가능합니다.`}
  removeConfirm={TUTORIAL_IMAGE_REMOVE_CONFIRM}
/>
```

## 사용 기준

- 공개 import(`~/features/image-manager/ui`)만 쓴다. `ui/components/*`·`ui/hooks/*`를 화면에서 직접 가져오지 않는다.
- 업로드 API·서버 응답 변환은 화면 controller가 `uploadApi`로 넘긴다. 이 컴포넌트는 URL 배열만 `onChange`로 돌려준다.
- 업로드 안내 문구는 화면이 둔다(list는 `slotGuide`·`addSlotCaption`, tile은 바깥). `ImageManager` 안에 `ImageUploadGuide`를 다시 넣지 않는다.
- 칸 크기를 화면마다 바꿀 때는 화면 CSS의 범위 선택자로 덮어쓴다(아이템 폼 선례).

## 수정 규칙

- `ImageManagerProps`(tile·list 판별 union)와 `onChange`가 전체 배열을 넘기는 계약을 유지한다.
- 공용 칸 크기(4.5rem)와 칸 안 요소 크기를 한 화면 때문에 바꾸지 않는다. 바꾸면 세 사용처 모두에 반영된다. 아이템 폼은 덮어쓰기 값을 따로 갖고 있으므로 공용 값을 바꿀 때 `item.css` 덮어쓰기와의 관계를 함께 본다.
- 공용 CSS의 class 이름(`.image-manager`, `.image-slot-item`, `.image-slot-add`, `.image-slot-item__remove`)을 바꾸면 `{{PATH:admin-ui:pages.item.ui.item-css}}`의 덮어쓰기가 깨진다. 함께 고친다.
- 파일 선택은 `ImageFileInput`으로 유지한다. `<input type="file">`을 직접 두지 않는다.
- 배열 조작은 `lib/image-slots.ts`에 두고 원본을 바꾸지 않는 계약을 유지한다.
- 정렬 관련 변경은 dnd-kit 문서(`reference/libraries/dnd-kit/SKILL.md`)의 `SortableList` 계약을 따른다.

## 알려진 제한(확인 시점 코드)

- tile 칸의 삭제 버튼(`button.image-slot-item__remove`)은 아이콘만 있고 접근성 이름(`aria-label`)이 없다.
- tile 편집 중 칸(`div role="button"`)은 `ImageTiles`가 `editingAriaLabel`을 넘기지 않아 별도 이름이 없다(안의 이미지 alt만 있다).
- 형식 오류 alert 문구가 "JPG, PNG만"으로 고정이라 `accept`를 바꾸는 화면과 어긋날 수 있다(현재 세 사용처는 모두 `accept`를 생략한다).
- `disabled`는 tile에서 추가 칸에만 적용된다.

## 검증

- `{{PATH:admin-ui:tests.image-manager-slots-test}}`(4건, `lib/image-slots.ts`의 이동·범위 밖·빈 칸 채우기·삭제)
- 화면 쪽 `uploadApi` 어댑터: `{{PATH:admin-ui:tests.tutorial-controller-test}}`("ImageManager adapter는 file만 전송하고 원래 서버 오류를 reject한다"), `{{PATH:admin-ui:tests.npc-controller-test}}`(ImageManager가 덧붙이는 FormData 파트 처리)
- 렌더 테스트는 없다. 칸 크기·안내 배치는 화면에서 확인한다.
