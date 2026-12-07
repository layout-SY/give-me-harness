---
name: reference-ui-library-recharts
description: admin-ui의 recharts 3.x 기반 공용 차트 어댑터(src/shared/ui/chart의 BarChart·DonutChart)를 재사용하거나 수정할 때 확인할 버전·입력·접근성·스타일 계약.
---

# recharts

이 문서의 구현 근거는 프로젝트별 절에 한정한다. user-ui `sy-main`(`ce0f151`, 2026-11-10)에는 `recharts`가 선언되어 있지 않다.

## admin-ui

### 목적과 확인 범위

대시보드의 통계 그래프를 공용 어댑터로 그린다. 2026-11-10 관리자 프로젝트 `sy-main` `c30f265`을 확인했다. 선언은 `recharts ^3.10.1`, package-lock.json과 설치본은 **3.10.1**이다. 같은 commit(`c301815`)에서 `react-is ^19.3.1`을 명시 설치했다. 다른 major 버전에 그대로 적용하지 않는다.

- 어댑터: `{{PATH:admin-ui:shared.ui.chart.bar-chart}}`·`{{PATH:admin-ui:shared.ui.chart.bar-chart-css}}`·`{{PATH:admin-ui:shared.ui.chart.donut-chart}}`·`{{PATH:admin-ui:shared.ui.chart.donut-chart-css}}`, 공개 import는 `~/shared/ui/chart`(`index.ts`). `recharts` import는 이 두 파일에만 있다.
- 사용처: `{{PATH:admin-ui:pages.cp-dashboard.dir}}`(DonutChart, 참여 현황 4개, `c301815`), `{{PATH:admin-ui:pages.ec-dashboard.ui.ec-dashboard-view}}`(BarChart, 매출, `730e20d`). `{{PATH:admin-ui:widgets.ec.ui.ec-chart-placeholder}}`를 쓰는 다른 EC 화면은 아직 교체되지 않았다.
- 의존 방향은 `pages → {{PATH:admin-ui:shared.ui.chart.dir}} → recharts`다. 어댑터는 숫자·라벨·tone만 받고 DTO 매핑, 기간 전환, 대기·실패 판단은 controller와 View가 맡는다.
- `babel-plugin-react-compiler`가 devDependencies에 있지만 `vite.config.ts`의 plugins는 `react()`·`tsconfigPaths()`·`tailwindcss()`뿐이라 React Compiler는 동작하지 않는다. 컴파일러가 메모이제이션을 맡는다고 가정하지 않는다.

### 어댑터 계약

| 어댑터 | props(필수/기본값) → 라이브러리 연결 |
| --- | --- |
| `BarChart` | `title`(필수, 래퍼 `aria-label`), `data: readonly {key,label,value}[]`(필수, `XAxis dataKey="label"`·`Bar dataKey="value"`), `height?`(280px, 래퍼 높이), `formatValue?`(`toLocaleString("ko-KR")`, 툴팁·`aria-label`에만 적용). 시리즈 하나 |
| `DonutChart` | `title`(필수), `slices: readonly {key,label,value,tone}[]`(필수, `Pie`), `centerValue: number`(필수, SVG 위 HTML), `centerLabel?`, `size?`(160px, `PieChart width/height`), `showLegend?`(true, 어댑터 HTML 범례) |

- `DonutChartTone`: `primary`·`info`·`positive`·`warning`·`danger`·`neutral`. 비율은 `Math.round`라 합이 100이 아닐 수 있다. 합계가 0이면 `is-empty` 빈 링 하나를 그린다. 음수 검증은 호출부가 한다.
- BarChart는 `ResponsiveContainer` 없이 `responsive`와 `style` 100%로 부모 폭을 채운다. 높이는 숫자 `height`로만 받는다. Y축은 `Intl.NumberFormat("ko-KR", { notation: "compact" })`, X축은 `interval="preserveStartEnd"`·`minTickGap={8}`이다. 빈 데이터 문구는 호출부가 그린다.
- 두 어댑터 모두 애니메이션을 끈다(`isAnimationActive={false}`).

### 접근성

- 래퍼 요소가 `role="img"`이고 `aria-label`에 제목과 모든 값을 넣는다.
- `accessibilityLayer={false}`를 쓰고, 도넛은 `rootTabIndex={-1}`로 의미 없는 탭 정지점을 없앤다. BarChart 툴팁은 포인터 전용이며 같은 값이 `aria-label`에 있다.

### 스타일

- 막대·칸 색은 `shape`에서 className을 주고 CSS `fill: var(--clr-*)`로 칠한다. 작성자 CSS가 SVG 표현 속성보다 우선한다. 3.10.1에서 `Cell`은 deprecated(`types/component/Cell.d.ts`)이므로 쓰지 않는다.
- `bar-chart.css`는 공급자 내부 class(`recharts-cartesian-grid`, `recharts-cartesian-axis-line`, `recharts-cartesian-axis-tick-value`, `recharts-tooltip-cursor`)에 의존한다.
- `donut-chart.css`는 `_cp-admin.css` `:root`의 `--cp-kpi-value`·`--cp-label`·`--cp-body`를 쓴다(`main.css`로 전역 로드).

```tsx
import { BarChart, DonutChart } from "~/shared/ui/chart";

<BarChart title={SALES_CHART_TITLE} data={sales.points.map(({ key, label, amount }) => ({ key, label, value: amount }))} formatValue={formatWon} />
<DonutChart title={donut.title} centerValue={donut.total} centerLabel="전체" slices={donut.slices.map(({ key, label, count, tone }) => ({ key, label, value: count, tone }))} />
```

### 변경·검증

- 두 페이지는 `{{PATH:admin-ui:app.router.routes}}`에서 정적으로 import된다(lazy 아님). 번들 영향 측정값은 없다.
- admin-ui에는 DOM 테스트 도구가 없다. 어댑터 변경 후 lint·build를 실행하고 화면에서 폭 추적·툴팁·빈 링·범례를 확인한다. 빌드 통과만으로 화면 검증을 완료 처리하지 않는다.
- major 갱신이나 `Cell` 제거 때 `shape` 방식, `rootTabIndex`·`accessibilityLayer` 기본값과 공급자 class 의존을 다시 확인한다.

## 중앙 등록

- 세션 초안: admin-ui `시민참여-피그마-코멘트-todo`(DonutChart, 2026-10-29), `관리자-7건-개선`(BarChart, 2026-11-02)의 `unknown/ui-library-skills/recharts/SKILL.md`.
- 2026-11-10 `sy-main` 코드와 대조해 등록했다. 초안의 "React Compiler가 켜져 있다"는 사실과 달라 위 확인 범위의 문장으로 바꿨다.
