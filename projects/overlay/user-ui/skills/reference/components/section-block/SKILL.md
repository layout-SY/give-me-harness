---
name: component-section-block
description: {{PROJECT_NAME}}의 공용 내용 영역 SectionBlock(제목 h2·보조 정보·본문·안내) 사용 및 수정 가이드. 화면을 제목 있는 영역으로 나누거나, 영역 제목이 입력의 라벨 역할을 해서 필수 `*`를 붙일 때 사용.
---

# SectionBlock

2026-12-17 user-ui `sy-main` `7c29ee6`(DTO 필수/선택 반영 `dto-required-fields` 병합. `required` prop 추가)에서 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

`required` prop의 결정 근거는 user-ui 작업 `dto-required-fields`의 결정이다. 라벨 없는 칩 묶음처럼 영역 제목이 라벨을 대신하는 필수 입력에 `*`를 붙이려고 SectionBlock에 `required`를 더했고, 표시는 공용 RequiredMark가 그린다.

## 대상

- `{{PATH:user-ui:shared.ui.content.section-block}}`
- `{{PATH:user-ui:shared.ui.content.content-css}}`(`.cp-section*` 규칙. 같은 폴더의 `content-card`·`info-list`·`meta-line`과 함께 쓴다)
- `{{PATH:user-ui:shared.ui.content.section-block-test}}`
- 의존: `{{PATH:user-ui:shared.ui.required-mark.required-mark}}`(같은 카탈로그의 `component-required-mark`)

## 공개 import

```tsx
import SectionBlock from "~/shared/ui/content/section-block";
```

## props와 동작 계약

| prop | 타입·기본값 | 동작 |
| --- | --- | --- |
| `title` | `string`(필수) | `h2.cp-section__title`로 그린다 |
| `aside` | `ReactNode`, 선택 | 있으면 제목과 함께 `div.cp-section__head`로 감싸고 오른쪽에 `div.cp-section__aside`로 그린다(개수, 선택 안내, 복사 버튼 등). 없으면 `h2`만 그린다 |
| `body` | `string`, 선택 | 있으면 제목 아래 `p.cp-section__body`(`white-space: pre-line`) |
| `children` | `ReactNode`, 선택 | `body` 뒤에 그린다 |
| `note` | `string`, 선택 | 있으면 맨 아래 `p.cp-section__note`(위 구분선) |
| `required` | `boolean`, 기본 `false` | true면 `h2` 안 제목 텍스트 바로 뒤에 RequiredMark(`<span class="cp-field__required" aria-hidden="true"> *</span>`)를 그린다. `aside` 유무와 관계없이 같은 위치다. false·미지정이면 출력이 prop 추가 전과 같다 |

- 루트는 `section.cp-section`이다. 순서는 제목(또는 제목 줄) → 본문 → children → 안내다.
- `required`는 표시만 한다. 영역 안 입력의 `aria-required`는 호출처가 그 속성을 지원하는 role에만 붙인다. `*`는 `aria-hidden`이라 제목의 접근 가능한 이름(`heading` 이름)은 바뀌지 않지만 `h2.textContent`에는 ` *`가 붙는다.

## 사용 기준과 예시

- 영역 제목이 라벨을 대신하는 필수 입력(라벨이 없는 칩 묶음 등)에만 `required`를 쓴다. 텍스트 입력처럼 라벨이 있는 필드는 `{{PATH:user-ui:shared.ui.field-group.field-group}}`(`FieldGroup`)의 `required`를 쓴다.
- 값은 JSX 리터럴로 쓰지 않고 schema 모듈의 필수 맵(`*_REQUIRED`, 공통 utils 카탈로그의 `util-required-fields`)에서 가져온다.
- ChipGroup(HeroUI TagGroup, `role="grid"`)은 `aria-required`를 지원하지 않으므로 표시는 제목의 `*`만 둔다.

```tsx
import SectionBlock from "~/shared/ui/content/section-block";
import ChipGroup from "~/shared/ui/chip-group/chip-group";
import { EC_INQUIRY_FORM_REQUIRED } from "../../model/forms";

<SectionBlock title="문의 유형" required={EC_INQUIRY_FORM_REQUIRED.type}>
  <ChipGroup items={TYPE_ITEMS} value={values.type} label="문의 유형" layout="wrap" onChange={(next) => onTypeChange?.(next)} />
</SectionBlock>
<SectionBlock title="사진 첨부" aside={`선택 (${attachments.length}/${max})`}>…</SectionBlock>
```

- 사용처: 확인 명령 `git grep -l "~/shared/ui/content/section-block" -- src`. 확인 기준 결과는 features 아래 29개 파일(EC 9, ACP 6, 시민참여 6, 해커톤 5, 문의 2, 회원 탈퇴 1)이다.
- `required` 사용처는 `{{PATH:user-ui:features.ec.ui.support.EcInquiryWritePage}}`(문의 유형) 1곳이다.
- 해커톤 결과 제출(`HackathonSubmitPage.tsx`)의 입력 절은 SectionBlock이 아니라 도메인 `HackathonFormSection`이다. SectionBlock `required`를 쓰지 않는다.

## 수정 규칙

- 공개 props를 바꾸면 위 사용처와 이 문서를 함께 고친다. 기본 출력(선택 prop을 넘기지 않을 때)은 기존 사용처 전체에 영향을 주므로 바꾸지 않는다.
- 필수 표시 마크업을 이 파일에 직접 쓰지 않고 RequiredMark를 쓴다. `.cp-field__required`를 `content.css`에 복제하지 않는다.
- `h2` 수준을 바꾸면 화면별 제목 구조가 바뀐다. 도메인 CSS(EC `ec.css`, 문의 `inquiry-detail.css`)가 `.cp-section__title`·`.cp-section > .cp-section__title`·`.cp-section__head .cp-section__title`을 덮어쓰므로 class 이름과 구조를 바꾸면 함께 확인한다.

## 함께 고칠 테스트

- `{{PATH:user-ui:shared.ui.content.section-block-test}}`(node, `renderToStaticMarkup`, 5건): `required` 유무 × `aside` 유무 4경우의 전체 마크업, `required={false}`와 미지정의 출력 동일.
- `{{PATH:user-ui:features.ec.ui.EcPages-test}}`: 문의 작성의 "문의 유형" 제목 안 `.cp-field__required`(`aria-hidden`)와 칩 묶음에 `aria-required` 없음, "문의 상품" 제목 텍스트.
- 화면 회귀: EC·해커톤·시민참여 화면 테스트처럼 `h2.textContent`를 비교하는 테스트는 `required`를 켠 영역에서 ` *`가 붙는다.
- 빨간색과 제목 줄 배치는 jsdom이 계산하지 않으므로 화면에서 확인한다.
