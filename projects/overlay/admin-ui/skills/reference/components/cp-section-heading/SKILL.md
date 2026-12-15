---
name: component-cp-section-heading
description: {{PROJECT_NAME}}의 카드 밖 섹션 제목 전역 CSS class `.cp-section-heading`(`--split`)의 모양·마크업 계약 재사용 및 수정 가이드. 대시보드·통계·상세 화면에서 표 카드나 정보 구획 위에 [아이콘] + 제목(+ 오른쪽 동작)을 둘 때 사용.
---

# 카드 밖 섹션 제목(`.cp-section-heading`)

2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다. 사용 전 현재 worktree의 정의와 사용처를 다시 확인한다.

## 경로와 사용 방법

- 정의: `{{PATH:admin-ui:shared.assets.css._cp-admin-css}}`의 "카드 밖 섹션 제목" 절(`.cp-section-heading`, `.cp-section-heading svg`, `.cp-section-heading--split`, `.cp-section-heading--split h2`).
- React 컴포넌트가 아니라 전역 CSS class다. 전역 `main.css`가 `_cp-admin.css`를 import하므로 화면에서 따로 import하지 않는다.

제목만:

```tsx
<section>
  <h2 className="cp-section-heading">
    <PackageLineIcon aria-hidden="true" />
    최근 EC 아이템 등록 현황
  </h2>
  <TableCard>…</TableCard>
</section>
```

제목 + 오른쪽 동작:

```tsx
<section>
  <div className="cp-section-heading cp-section-heading--split">
    <h2>최근 주문</h2>
    <Button className="ghost" fullWidth={false} onClick={onRecentOrdersViewAll}>
      전체보기
    </Button>
  </div>
  <TableCard>…</TableCard>
</section>
```

## 계약

| 선택자 | 값 |
| --- | --- |
| `.cp-section-heading` | `margin-bottom: 0.75rem`, `display: flex`, `align-items: center`, `gap: 0.5rem`, `font-size: var(--cp-section-title)`(1rem), `font-weight: 700`, `color: var(--clr-gray-900)` |
| `.cp-section-heading svg` | `1.125rem` 정사각, `color: var(--clr-primary-500)` |
| `.cp-section-heading--split` | `justify-content: space-between` |
| `.cp-section-heading--split h2` | `font-size: inherit`, `font-weight: inherit` |

- 명시도는 0,1,0·0,1,1이라 전역 `:where(h2)`·`:where(h3)`·`:where(svg)`(0,0,0)보다 항상 우선한다.
- `--split`은 바깥 `div`가 글꼴을 갖고 안쪽 `h2`가 이어받는 구조다.
- 아이콘은 선택이며 `aria-hidden="true"`를 준다. props·이벤트 계약은 없다.

## 사용 기준

- 대시보드·통계·상세 화면의 구획 제목에 쓴다. 표 카드와의 배치(화면 주 목록은 보이는 제목 없이 `ariaLabel`, 구획은 `section` > 이 제목 > `TableCard`, 표 카드가 둘 이상 보이면 모두 제목)는 `table-card` 문서 "카드 밖 제목"을 따른다.
- 제목 수준은 페이지 `h1` 아래 구획이면 `h2`다. `SectionCard` 본문 안의 정보 소제목(EC 관리자 아이템·판매자 상세의 "기본 정보")은 `h3`에 같은 class를 쓴다.
- 제목 아래 설명 문단 class는 없다. 정보성 설명은 표 카드 `summary`로 옮긴다.
- 개수 표시가 필요한 EC 상세는 제목 안에 EC 전용 `span.ec-card-title__count`를 둔다(주문 상세 "주문 상품").
- 사용처를 다시 셀 때: `git grep -l "cp-section-heading" -- "*.tsx"`. 확인 기준 13개 파일(EC 9, VO 4)이고 `h3`는 2곳, `--split`은 판매자 대시보드·매출 현황 2곳이다.

## 수정 규칙

- 값을 바꾸면 EC 대시보드·주문 상세·매출 현황과 VO 대시보드·통계 등 모든 구획 제목이 함께 바뀐다. 위 명령으로 사용처를 전수 확인한다.
- `--split` 안의 `h2`에 직접 글자 크기를 주지 않는다. 바깥 `div`가 정한다.
- 화면 CSS에서 이 class를 다시 정의하지 않는다. 화면별 간격이 필요하면 감싸는 `section`에 화면 class를 둔다.
- 옛 이름 `.ec-section-heading`·`.ec-section-heading--split`은 남아 있지 않고 별칭도 없다. 다른 branch에서 옛 이름을 쓴 코드를 병합하면 `.cp-section-heading`·`.cp-section-heading--split`으로 바꾼다(값 같음).

## 함께 고칠 테스트

- 이 class를 단언하는 테스트는 없다(확인 기준 `git grep -l "section-heading" -- tests` 0건). 값을 바꾸면 위 사용처 화면을 확인한다.
