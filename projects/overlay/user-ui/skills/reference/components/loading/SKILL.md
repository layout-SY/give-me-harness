---
name: component-loading
description: {{PROJECT_NAME}}의 공용 로딩 스피너 Loading(HeroUI Spinner 어댑터) 사용 및 수정 가이드. 영역 안 로딩, 처리 중 문구(label), 차단 오버레이와의 조합을 다룰 때 사용.
---

# Loading

2026-12-08 `sy-main` `4f123ca`(회의 입장 로딩 오버레이 병합, `label` 추가)에서 확인했고, 2026-12-10 `e25d6b1`에서 Loading 파일이 그대로이고 주소 검색 팝업이 사용처로 더해진 것을 확인했다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다. admin-ui의 같은 이름 문서는 `isOverlay` prop을 가진 다른 계약이다.

## 대상

- `{{PATH:common:shared.ui.loading.loading}}`
- `{{PATH:common:shared.ui.loading.loading-css}}`
- `{{PATH:common:shared.ui.loading.loading-custom-css}}`
- `{{PATH:common:shared.ui.loading.index}}`
- `{{PATH:user-ui:shared.ui.loading.loading-test}}`
- 의존: `@heroui/react` `Spinner`(선언 `^3.2.3`, 설치본 3.2.3). HeroUI 쪽 계약은 공통 HeroUI 라이브러리 문서의 user-ui `Spinner(Loading)` 절도 함께 본다.
- 사용처: `e25d6b1` 기준 30개 파일(EC·시민참여·문의·해커톤·ACP·회의 예약·회의 입장·주소 검색 팝업). `label`을 쓰는 곳은 `{{PATH:user-ui:features.meeting.ui.room.DeviceCheckView}}` 하나다.

## 공개 import

```tsx
import Loading from "~/shared/ui/loading";
```

- index가 `loading.css`·`loading.custom.css`를 import한다. 새 코드는 index 경로로 가져온다.
- `~/shared/ui/loading/loading`을 직접 import하면 CSS를 받지 않는다. `e25d6b1` 기준 회의 예약 4곳(page `MeetingEntryRoute.tsx`·`MeetingReserveRoute.tsx`, feature `MeetingReservationDetailPage.tsx`·`MeetingReservationListPage.tsx`)이 직접 import한다. 같은 번들의 다른 모듈이 index를 불러오지 않으면 스타일이 빠질 수 있다(화면 영향은 확인하지 않았다). 정리는 별도 작업이다.

```sh
git grep -n 'shared/ui/loading/loading"' -- src
```

## 계약

| prop | 타입·기본값 | 동작 |
| --- | --- | --- |
| `label` | `string`, 선택 | 스피너 아래 처리 중 문구. 없거나 공백뿐이면 지정하지 않은 것과 같다 |

- `label` 없음: `<div class="loading-component"><Spinner size="lg" color="accent" /></div>`. class 문자열·자식 구조가 `label` 추가 이전과 같다. 접근성은 HeroUI `Spinner` 기본값(`role="status"`, `aria-label="Loading"`)이다.
- `label` 있음: 루트에 `loading-component--labeled`(세로 배치, 간격 12px)가 더해지고, 스피너에 `aria-hidden="true"`를 주어 영문 "Loading"이 함께 읽히지 않게 한다. 스피너 아래 `<p class="loading-component__label" role="status">`가 문구를 알린다(14px/700/1.45, 가운데 정렬, 색은 상속).
- 배치: `.loading-component`는 `position: absolute`로 가장 가까운 위치 지정 조상을 채우고 가운데 정렬하며 `pointer-events: none`, `z-index: var(--z-loading-component, 900)`이다. 조작 차단·배경·가운데 배치 기준은 감싸는 컨테이너가 맡는다. `Loading` 자체는 아래 화면을 막지 않는다.
- 색: 스피너는 `--accent`, 문구는 부모 글자색을 따른다. 범위 class에서 `--accent`를 다시 정의하면 스피너 색이 따라온다(예: `.ec-app`, 회의 입장 오버레이). 색 prop은 없다.
- 모션: HeroUI `.spinner`의 `motion-reduce:animate-none`으로 모션 감소 설정에서 회전이 멈춘다. 문구는 그대로 남는다.

## 사용 예시

```tsx
// 영역 안 로딩. 부모에 position 지정이 필요하다.
{isPending && <Loading />}

// 화면 전체 차단 오버레이 안의 처리 중 문구(DeviceCheckView)
<Popup open={isEntering} close={keepEnteringOverlay} className="meeting-room__entering-overlay" aria-label="회의실 입장 중">
  <Loading label="회의실 입장 중" />
</Popup>
```

두 번째 예시의 dim 배경·흰 스피너·화면 전체 크기는 `{{PATH:user-ui:features.meeting.ui.room.meeting-room-css}}`의 `.meeting-room__entering-overlay` 규칙이 맡는다. 이 규칙은 dialog 자체를 화면 전체 크기로 두고 배경을 `--overlay-dim`(`{{PATH:user-ui:features.meeting.ui.meeting-css}}`의 `.meeting-app` 범위, `rgb(0 0 0 / 0.6)`)으로 칠하며 `::backdrop`은 투명으로 둔다. `--accent`를 `var(--text-on-dark)`로 다시 정의해 스피너를 흰색으로 만든다.

## 수정 규칙

- `label` 없는 DOM과 class를 바꾸지 않는다. 아래 회귀 테스트가 그 DOM을 직접 확인한다.
- HeroUI `Spinner`는 이 어댑터 밖에서 import하지 않는다(`DESIGN.md` "공유 기본 요소"의 외부 경계).
- 색·크기 변형이 필요하면 먼저 사용하는 쪽 범위의 토큰 재정의로 해결할 수 있는지 본다. prop을 더하면 이 문서와 공통 HeroUI 문서의 user-ui `Spinner(Loading)` 절을 함께 고친다.
- 차단 오버레이가 필요하면 `Loading`에 넣지 않고 공용 `Popup` 같은 컨테이너와 조합한다.

## 함께 고칠 테스트

- `{{PATH:user-ui:shared.ui.loading.loading-test}}`(jsdom 3건): label 없음(루트 class 정확히 `loading-component`, 자식 1개, 스피너 `aria-label="Loading"`), 공백 label, label 있음(수정자 class, 문구 `role="status"`, 스피너 `aria-hidden`).
- label 없는 DOM(`.loading-component` 또는 `.loading-component [role='status']`)을 확인하는 회귀 테스트: `{{PATH:user-ui:features.hackathon.ui.dir}}`의 `HackathonApplyPage`·`HackathonDetailPage`·`HackathonMainPage`·`HackathonResultPage`·`HackathonSubmitPage`·`MySubmissionPage` `.test.tsx` 6곳, `{{PATH:user-ui:features.acp.ui.innovation.InnovationView-test}}`, `{{PATH:user-ui:features.acp.ui.smart-pole.SmartPoleView-test}}`, `{{PATH:user-ui:pages.meeting-reservation.ui.MeetingEntryRoute-test}}`, `{{PATH:user-ui:shared.ui.address-search.address-search-popup-test}}`(준비 전 로딩 표시).
- label 사용처: `{{PATH:user-ui:features.meeting.ui.room.DeviceCheckView-test}}`(오버레이 문구·status·스피너 `aria-hidden`).
- 흰 스피너와 dim 대비, 모션 감소 시 회전 정지는 화면에서 확인한다.
