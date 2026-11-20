---
name: component-image-file-input
description: {{PROJECT_NAME}}의 공용 이미지 파일 선택(src/shared/ui/image-file-input)과 업로드 권장 안내 사용 및 수정 가이드. 이미지 업로드 트리거, 숨긴 file input, accept 기본값, "가장 긴 변 1920px 이하, 2MB 이하 권장" 안내를 다룰 때 사용.
---

# ImageFileInput · ImageUploadGuide

2026-11-19 `sy-main` `4ee1c23`(이미지 공용화 `726a78f` 병합 뒤)에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

## 대상

- `src/shared/ui/image-file-input/image-file-input.tsx`(default export `ImageFileInput`, 타입 `ImageFileInputProps`·`ImageFileInputRenderProps`)
- `src/shared/ui/image-file-input/image-upload-guide.tsx`(default export `ImageUploadGuide`, 타입 `ImageUploadGuideProps`)
- `src/shared/ui/image-file-input/image-upload-guide.css`
- 상수: `src/shared/lib/image-file/`(`index.ts`에서 다시 내보낸다)
  - `IMAGE_ACCEPT_DEFAULT`: `readonly string[]`, `["image/jpeg", "image/png"]`. `includes(file.type)` 비교용이라 `as const` 튜플로 바꾸지 않는다.
  - `IMAGE_UPLOAD_RECOMMENDATION`: `{ maxLongEdgePx: 1920, maxBytes: 2_097_152 }`. 안내 전용이며 검증에 쓰지 않는다.
  - `IMAGE_UPLOAD_GUIDE`: `"가장 긴 변 1920px 이하, 2MB 이하 권장"`(권장값에서 만든다).
  - `toAcceptAttribute(accept)`: 문자열은 그대로, 배열은 `","`로 잇는다.

## 계약

### ImageFileInput

| prop | 타입·기본값 | 의미 |
| --- | --- | --- |
| `id` | `string`, 선택 | 숨긴 input의 id. 생략하면 `useId` |
| `accept` | `string \| readonly string[]`, `IMAGE_ACCEPT_DEFAULT` | `toAcceptAttribute`로 accept 속성에 넣는다 |
| `multiple` | `boolean`, `false` | 여러 장 선택 |
| `disabled` | `boolean`, `false` | `open`을 무시하고 input도 비활성화한다 |
| `ariaLabel` | `string`, 선택 | label 연결이 없을 때 input의 접근성 이름 |
| `ariaDescribedBy` | `string`, 선택 | 안내(`ImageUploadGuide`)의 id |
| `onSelect` | `(files: File[]) => void`, 필수 | 1개 이상일 때만 부른다. 부르기 전에 input 값을 비운다(같은 파일 재선택 허용) |
| `children` | `(picker: { open, inputId, disabled }) => ReactNode`, 필수 | 트리거를 그리는 render-prop |

- 렌더: `children(picker)` 다음에 `<input type="file" className="sr-only" tabIndex={-1} …>`를 그린다. **버튼은 렌더하지 않는다.** 트리거(버튼·빈 칸·카드)는 호출부가 정하고 `open`을 연결한다. 한 input을 여러 트리거가 함께 열 수 있다(ec-product 대표 빈 칸·추가 칸).
- 숨긴 input은 포커스를 받지 않는다. 키보드 포커스와 이름은 트리거 버튼이 가진다. input은 보조기술 트리에 남으므로 label `htmlFor={inputId}`(또는 같은 `id`) 연결이 없으면 `ariaLabel`을 준다.
- 업로드·형식/용량 검증·진행·오류·File 보관은 화면 controller가 맡는다. 이 컴포넌트는 선택한 `File[]`만 넘긴다. 단일 파일 화면은 `onSelect={(files) => onX(files[0])}`로 기존 callback에 넘긴다.
- input 요소는 callback ref + state로 잡는다(React Compiler 계열 lint `react-hooks/refs` 때문). 그래서 마운트 직후 render-prop이 한 번 더 그려진다.

### ImageUploadGuide

| prop | 타입·기본값 | 의미 |
| --- | --- | --- |
| `id` | `string`, 선택 | `ImageFileInput`의 `ariaDescribedBy` 대상 |
| `guides` | `readonly string[]`, `[]` | 화면별 기존 안내. 공용 문구보다 먼저 보인다 |
| `className` | `string`, 선택 | 화면 배치 class(예: `"ec-field__hint"`, `"cp-caption billboard-detail__guide"`) |

- 렌더: `<ul>`에 `guides…`를 먼저, 마지막 줄에 `IMAGE_UPLOAD_GUIDE`를 둔다. 각 `li`의 key는 문구 자체다.
- 기본 글자는 0.75rem·`--clr-gray-500`, 세로 gap 0.125rem이다. 규칙이 `:where(.image-upload-guide)`라 명시도가 0이므로 `className`이나 범위 CSS가 항상 이긴다.
- 안내만 한다. 크기·용량을 검사하거나 업로드를 막지 않는다.

```tsx
import ImageFileInput from "~/shared/ui/image-file-input/image-file-input";
import ImageUploadGuide from "~/shared/ui/image-file-input/image-upload-guide";

// label 연결(src/pages/ec-settings/ui/ec-settings-profile-view.tsx). EcField htmlFor와 id가 같아 ariaLabel이 필요 없다.
<ImageFileInput id={`${fieldId}-logo`} accept={EC_SETTINGS_LOGO_ACCEPT} onSelect={(files) => onLogoSelect(files[0])}>
  {({ open }) => (
    <div className="ec-logo-field__actions">
      <Button className="secondary" fullWidth={false} onClick={open}>로고 이미지 변경</Button>
      <ImageUploadGuide className="ec-field__hint" guides={[EC_SETTINGS_LOGO_GUIDE]} />
    </div>
  )}
</ImageFileInput>

// label 없음 + 안내 연결(src/pages/billboard/ui/billboard-detail-view.tsx)
<ImageFileInput id={BILLBOARD_FILE_INPUT_ID} accept={replace.accept} disabled={isFileLocked} ariaDescribedBy={BILLBOARD_FILE_GUIDE_ID} onSelect={(files) => replace.onSelectFile(files[0])}>
  {({ open }) => <Button className="outline" fullWidth={false} disabled={isFileLocked} onClick={open}>수정</Button>}
</ImageFileInput>
<ImageUploadGuide id={BILLBOARD_FILE_GUIDE_ID} className="cp-caption billboard-detail__guide" guides={[BILLBOARD_IMAGE_GUIDE]} />
```

## 사용처(확인 시점)

`ImageFileInput` 8개 파일, `ImageUploadGuide` 8개 파일이 import한다. 사용 전 `git grep -l "image-file-input/image-file-input\|image-file-input/image-upload-guide" -- src`로 다시 센다.

| 화면 | ImageFileInput | 안내 위치 |
| --- | --- | --- |
| billboard 상세 | `accept={replace.accept}`, `disabled`, `ariaDescribedBy` | 기존 안내 문단 자리(`id` 유지) |
| 이벤트 설정(`src/widgets/event-admin/ui/event-config-list.tsx`) | accept 생략, 카드마다 `ariaLabel={`${configKey} 이미지 파일 선택`}` | 카드 목록 위 1회 |
| EC 카테고리 폼 | `id={`${fieldId}-icon`}`, `accept={ICON_ACCEPT}`(SVG 포함 예외), `disabled` | `.ec-upload-box__text` 안, `guides={ICON_GUIDES}` |
| ec-settings 로고 | `id`, `accept={EC_SETTINGS_LOGO_ACCEPT}` | 버튼 아래 hint |
| ec-product 상품 이미지 | `multiple`, `accept={imageAccept}`, `ariaLabel="상품 이미지 파일 선택"` | 칸 목록 아래 hint |
| ec-seller-apply 로고 | `id={`${fieldId}-brand-logo`}`, `accept={EC_SELLER_APPLY_LOGO_ACCEPT}`, `disabled` 없음 | `.ec-upload-box__text` 안, 기존 안내 다음에 공용 문구 |
| image-manager `ImageSlotAdd`·`ImageSlotRow`(tutorial·npc·item) | `ariaLabel="이미지 파일 선택"`·`"이미지 N 파일 선택"` | `ImageManager`·`ImageSlotList` 루트 끝 1회, `isEditing`일 때 |

- 이미지 accept 상수는 `toAcceptAttribute(IMAGE_ACCEPT_DEFAULT)`로 맞춘다(ec-product·ec-settings·ec-seller-apply config, image-manager hook). billboard entities의 accept 계약과 카테고리의 SVG 허용은 화면 예외로 유지한다.
- 이미지가 아닌 file input(영상 `video-editor-view.tsx`, CSV `roulette-coupon-upload-modal.tsx`)은 대상이 아니다.

## 사용 기준

- 이미지 업로드 UI에서 `<input type="file">`을 직접 두지 않고 `ImageFileInput`을 쓴다. 파일 선택 팝업(pub-sub)이나 새 업로더 래퍼를 만들지 않는다(옛 `image-upload` 팝업은 삭제됐다).
- `ImageFileInput`을 쓰는 view에는 같은 화면에 `ImageUploadGuide`를 둔다. image-manager를 쓰는 화면은 manager가 안내를 그린다. 누락은 정적 확인으로 본다: `ImageFileInput`을 import하는 `src/pages`·`src/widgets` 파일마다 `ImageUploadGuide`가 있어야 한다.
- 안내는 업로더와 분리해 화면의 기존 안내 자리에 둔다. 카드가 여러 개인 화면은 목록 위에 한 번만 둔다.
- **`guides`에 공용 문구(`IMAGE_UPLOAD_GUIDE`나 같은 문자열)를 다시 넣지 않는다.** 공용 문구는 컴포넌트가 마지막 줄에 항상 넣는다. 같은 문자열이 둘이면 `li` key가 겹치고 화면에 두 번 보인다. `guides`끼리도 같은 문자열을 넣지 않는다.
- 화면 고유 검증(5MB 제한, 형식 오류 문구 등)은 controller와 화면 config가 유지한다. 공용 권장값으로 막지 않는다.

## 수정 규칙

- `ImageFileInput`이 버튼을 렌더하지 않는 render-prop 계약을 유지한다. 트리거 외형은 소비처마다 다르다.
- `onSelect` 전에 `event.target.value = ""`로 비우는 순서를 유지한다. 값을 비우면 `FileList`도 비므로 먼저 `Array.from`으로 복사한다.
- 숨긴 input의 `sr-only`·`tabIndex={-1}`를 유지한다. 포커스를 input으로 옮기면 트리거와 이중 탭 정지가 생긴다.
- `IMAGE_ACCEPT_DEFAULT`를 넓히거나 권장값을 강제 검증으로 바꾸는 변경은 서버 검증·요구와 함께 결정한다.
- 공용 안내 문구를 바꾸면 모든 이미지 등록 화면에 반영된다. 요구 확인 뒤 `IMAGE_UPLOAD_RECOMMENDATION` 값으로 바꾼다.
- 검증: `tests/image-file-input-view.test.mjs`(10건), `tests/image-file.test.mjs`(4건)를 함께 고친다.
