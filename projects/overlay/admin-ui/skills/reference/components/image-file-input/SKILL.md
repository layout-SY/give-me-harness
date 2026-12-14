---
name: component-image-file-input
description: {{PROJECT_NAME}}의 공용 이미지 파일 선택(src/shared/ui/image-file-input)과 화면별 업로드 안내 목록 사용 및 수정 가이드. 이미지 업로드 트리거, 숨긴 file input, accept 기본값, 화면별 안내 문구(ImageUploadGuide)를 다룰 때 사용.
---


# ImageFileInput · ImageUploadGuide

## 확인 기준

2026-11-26 `sy-main` `a59e70a`(아이템 폼 정리 `f6c5d1a` 병합 뒤)에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

2026-12-14 `sy-main` `a6a8359`(EC 카테고리 아이콘 안내 제거 `ec-category-icon-guide` 병합 `2c8e9a1` 포함)에서 import 파일 수, EC 카테고리 폼 행, 이미지 accept 구절만 다시 확인해 고쳤다. 공용 자산 source와 공개 계약은 바뀌지 않았고 다른 사용처 행은 다시 검증하지 않았다.

## 대상

- `{{PATH:admin-ui:shared.ui.image-file-input.image-file-input}}`(default export `ImageFileInput`, 타입 `ImageFileInputProps`·`ImageFileInputRenderProps`)
- `{{PATH:admin-ui:shared.ui.image-file-input.image-upload-guide}}`(default export `ImageUploadGuide`, 타입 `ImageUploadGuideProps`)
- `{{PATH:admin-ui:shared.ui.image-file-input.image-upload-guide-css}}`
- 상수: `{{PATH:admin-ui:shared.lib.image-file.dir}}`(`index.ts`에서 `IMAGE_ACCEPT_DEFAULT`·`toAcceptAttribute`만 다시 내보낸다)
  - `IMAGE_ACCEPT_DEFAULT`: `readonly string[]`, `Object.freeze(["image/jpeg", "image/png"])`. `includes(file.type)` 비교용이라 `as const` 튜플로 바꾸지 않는다.
  - `toAcceptAttribute(accept)`: 문자열은 그대로, 배열은 `","`로 잇는다.

### 삭제한 공개 export

| 없어진 export | 경로 | 대체 | 이전 방법 |
| --- | --- | --- | --- |
| `IMAGE_UPLOAD_GUIDE`(`"가장 긴 변 1920px 이하, 2MB 이하 권장"`) | `~/shared/lib/image-file` | 없음 | 공용 문구를 화면에 보이지 않는다. 화면 고유 안내는 각 화면 상수로 `guides`에 넘긴다 |
| `IMAGE_UPLOAD_RECOMMENDATION`(`{ maxLongEdgePx: 1920, maxBytes: 2_097_152 }`, 안내 전용) | `~/shared/lib/image-file` | 없음 | 소비처가 `image-upload-guide.tsx`와 테스트뿐이었다. 다시 필요하면 Git 이력에서 복원한다 |

- 내부 상수 `BYTES_PER_MB`도 함께 지웠다(export 아님).
- 정적 확인: `git grep -n "1920px 이하\|IMAGE_UPLOAD_GUIDE\|IMAGE_UPLOAD_RECOMMENDATION" -- src tests` 0건.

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

- 렌더: `children(picker)` 다음에 `<input type="file" className="sr-only" tabIndex={-1} …>`를 그린다. **버튼은 렌더하지 않는다.** 트리거(버튼·빈 칸·카드)는 호출부가 정하고 `open`을 연결한다. 한 input을 여러 트리거가 함께 열 수 있다(ec-product 대표 빈 칸·추가 칸, image-manager `ImageSlotRow`의 빈 칸·"수정" 버튼).
- 숨긴 input은 포커스를 받지 않는다. 키보드 포커스와 이름은 트리거 버튼이 가진다. input은 보조기술 트리에 남으므로 label `htmlFor={inputId}`(또는 같은 `id`) 연결이 없으면 `ariaLabel`을 준다.
- 업로드·형식/용량 검증·진행·오류·File 보관은 화면 controller가 맡는다. 이 컴포넌트는 선택한 `File[]`만 넘긴다. 단일 파일 화면은 `onSelect={(files) => onX(files[0])}`로 기존 callback에 넘긴다.
- input 요소는 callback ref + state로 잡는다(render 중 ref를 읽지 않도록, React Compiler 계열 lint `react-hooks/refs`). 그래서 마운트 직후 render-prop이 한 번 더 그려진다.

### ImageUploadGuide

| prop | 타입·기본값 | 의미 |
| --- | --- | --- |
| `id` | `string`, 선택 | `ImageFileInput`의 `ariaDescribedBy` 대상 |
| `guides` | `readonly string[]`, `[]` | 화면별 안내. 넘긴 순서대로 한 줄씩 보인다 |
| `className` | `string`, 선택 | 화면 배치 class(예: `"ec-field__hint"`, `"cp-caption billboard-detail__guide"`) |

- 렌더: `guides`가 없거나 비면 `null`을 반환한다(빈 `<ul>`을 남기지 않는다). 그 밖에는 `<ul id className="image-upload-guide …">`에 `guides`만 순서대로 `li`로 그린다. **공용 문구를 덧붙이지 않는다.** 각 `li`의 key는 문구 자체다.
- `guides`가 비어 `null`이면 `id` 요소도 없다. `ariaDescribedBy`로 연결하는 화면은 비지 않은 `guides`를 넘긴다(현재 billboard는 상수 1줄을 항상 넘긴다).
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

// label + 안내 연결(src/pages/billboard/ui/billboard-detail-view.tsx)
<ImageFileInput id={BILLBOARD_FILE_INPUT_ID} accept={replace.accept} disabled={isFileLocked} ariaDescribedBy={BILLBOARD_FILE_GUIDE_ID} onSelect={(files) => replace.onSelectFile(files[0])}>
  {({ open }) => <Button className="outline" fullWidth={false} disabled={isFileLocked} onClick={open}>수정</Button>}
</ImageFileInput>
<ImageUploadGuide id={BILLBOARD_FILE_GUIDE_ID} className="cp-caption billboard-detail__guide" guides={[BILLBOARD_IMAGE_GUIDE]} />

// 화면별 안내가 없는 화면(src/widgets/event-admin/ui/event-config-list.tsx). ImageUploadGuide를 두지 않는다.
<ImageFileInput disabled={isDisabled} ariaLabel={`${field.configKey} 이미지 파일 선택`} onSelect={(files) => onReplace(field.configKey, files[0])}>
  {({ open }) => <button type="button" className="event-config-image__thumb" aria-label={`${field.configKey} 이미지 변경`} onClick={open}>…</button>}
</ImageFileInput>
```

## 사용처(확인 시점)

`ImageFileInput` 8개 파일, `ImageUploadGuide` 4개 파일이 import한다. 사용 전 `git grep -l "image-file-input/image-file-input\|image-file-input/image-upload-guide" -- src`로 다시 센다.

| 화면 | ImageFileInput | 안내 |
| --- | --- | --- |
| billboard 상세(`{{PATH:admin-ui:pages.billboard.ui.billboard-detail-view}}`) | `id={BILLBOARD_FILE_INPUT_ID}`(label `htmlFor`), `accept={replace.accept}`, `disabled`, `ariaDescribedBy` | 기존 안내 문단 자리, `id` 유지, `guides={[BILLBOARD_IMAGE_GUIDE]}` |
| 이벤트 설정(`{{PATH:admin-ui:widgets.event-admin.ui.event-config-list}}`, 출석·룰렛 상세 `event-attendance-detail-view`·`event-roulette-detail-view`가 `EventConfigList`로 사용) | accept 생략, 카드마다 `disabled`, `ariaLabel={`${configKey} 이미지 파일 선택`}` | 없음(`ImageUploadGuide` 호출을 지웠다). 설명은 `SectionCard` `description`이 맡는다 |
| EC 카테고리 폼(`{{PATH:admin-ui:pages.ec-admin-category.ui.ec-admin-category-form-dialog}}`) | `id={`${fieldId}-icon`}`(label `htmlFor`), accept 생략(공용 기본값 JPG·PNG), `disabled` | 없음(`ImageUploadGuide` 호출을 지웠다). 형식·용량·규격 위반은 `EcField` `error`로만 알린다 |
| ec-settings 로고(`{{PATH:admin-ui:pages.ec-settings.ui.ec-settings-profile-view}}`) | `id`, `accept={EC_SETTINGS_LOGO_ACCEPT}` | 버튼 아래 hint, `guides={[EC_SETTINGS_LOGO_GUIDE]}` |
| ec-product 상품 이미지(`{{PATH:admin-ui:pages.ec-product.ui.ec-product-form-view}}`) | `multiple`, `accept={imageAccept}`, `ariaLabel="상품 이미지 파일 선택"` | 칸 목록 아래 hint, `guides={[EC_PRODUCT_IMAGE_GUIDE]}` |
| ec-seller-apply 로고(`{{PATH:admin-ui:pages.ec-seller-apply.ui.ec-seller-apply-view}}`) | `id={`${fieldId}-brand-logo`}`, `accept={EC_SELLER_APPLY_LOGO_ACCEPT}`, `disabled` 없음 | `.ec-upload-box__text` 안, `guides={[EC_SELLER_APPLY_LOGO_GUIDE]}`만 |
| image-manager `ImageSlotAdd`(tile, item)·`ImageSlotRow`(list, tutorial·npc) | `accept`(배열), `disabled`, `ariaLabel="이미지 파일 선택"`·`"이미지 N 파일 선택"` | 없음(`ImageManager`·`ImageSlotList`의 호출을 지웠다). 화면 안내는 각 화면이 둔다. image-manager 문서([`image-manager`](../image-manager/SKILL.md)) 참고 |

- 이미지 accept: ec-product·ec-settings·ec-seller-apply config는 `toAcceptAttribute(IMAGE_ACCEPT_DEFAULT)`로 문자열을 만든다. image-manager는 배열 `IMAGE_ACCEPT_DEFAULT`를 그대로 넘기고(`ImageManager`·`ImageSlotList`·`useImageUpload` 기본값), 문자열 변환은 `ImageFileInput`이 한다. 이벤트 설정과 EC 카테고리 폼은 accept를 생략해 기본값을 쓴다. billboard entities의 accept 계약은 화면 예외로 유지한다.
- 이미지가 아닌 file input(영상 `video-editor-view.tsx`, CSV `roulette-coupon-upload-modal.tsx`)은 대상이 아니다.

## 사용 기준

- 이미지 업로드 UI에서 `<input type="file">`을 직접 두지 않고 `ImageFileInput`을 쓴다. 파일 선택 팝업(pub-sub)이나 새 업로더 래퍼를 만들지 않는다(옛 `image-upload` 팝업은 삭제됐다).
- `ImageUploadGuide`는 화면별 안내 문구가 있을 때만 둔다. 화면별 안내가 없는 화면(이벤트 설정, image-manager)에는 두지 않는다. `guides` 없이 부르면 아무것도 그리지 않으므로 빈 호출을 남기지 않는다.
- 안내는 업로더와 분리해 화면의 기존 안내 자리에 둔다. 카드가 여러 개인 화면은 목록 위에 한 번만 둔다.
- `guides`끼리 같은 문자열을 넣지 않는다. `li` key가 문구 자체라 겹치면 key가 중복된다.
- 화면 고유 검증(5MB 제한, 형식 오류 문구 등)은 controller와 화면 config가 유지한다.

## 수정 규칙

- `ImageFileInput`이 버튼을 렌더하지 않는 render-prop 계약을 유지한다. 트리거 외형은 소비처마다 다르다.
- `onSelect` 전에 `event.target.value = ""`로 비우는 순서를 유지한다. 값을 비우면 `FileList`도 비므로 먼저 `Array.from`으로 복사한다.
- 숨긴 input의 `sr-only`·`tabIndex={-1}`를 유지한다. 포커스를 input으로 옮기면 트리거와 이중 탭 정지가 생긴다.
- `ImageUploadGuide`의 "비면 `null`" 동작을 유지한다. 빈 `<ul>`을 그리게 바꾸면 안내 없는 화면에 빈 목록이 남는다.
- `IMAGE_ACCEPT_DEFAULT`를 넓히는 변경은 서버 검증·요구와 함께 결정한다.
- 공용 권장 문구는 2026-11-26 `f6c5d1a`에서 지웠다. 모든 이미지 화면에 같은 문구를 다시 들이는 변경은 요구 확인 뒤 `~/shared/lib/image-file` 상수, `ImageUploadGuide` 렌더 계약, 안내 없는 화면(이벤트 설정·image-manager)의 배치, 이 문서를 함께 정한다.
- 검증: `{{PATH:admin-ui:tests.image-file-input-view-test}}`(10건. `ImageUploadGuide`는 "guides가 없거나 비면 아무것도 그리지 않는다", "넘긴 guides만 순서대로 그리고 공용 권장 문구를 붙이지 않는다", "id와 화면 배치 class" 3건), `{{PATH:admin-ui:tests.image-file-test}}`(2건: 기본 허용 형식, `toAcceptAttribute`)를 함께 고친다.
