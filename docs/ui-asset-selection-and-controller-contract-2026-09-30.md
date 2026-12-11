# UI 자산 선정 문서와 선행 구현별 controller 계약 (2026-09-30)

## 0. 요약

- 커밋: `ed79c48 feat: UI 자산 선정과 선행 구현별 컨트롤러 계약 정책 추가` (27개 파일, +326/-28)
- 계기: 사용자가 두 가지를 중앙 정책에 넣으라고 요청했다.
  1. UI 구현 계획마다 항목별 자산 선택을 판단한 문서와, 외부 라이브러리 사용 스킬 문서
  2. API 연결 패턴에 UI 없는 controller 구현 규칙
- 사용자 결정(출처: `~/.codex/sessions/2026/09/28/rollout-2026-09-28T15-43-02-01a0e6c0-acbf-7793-9df5-586673fdf3b3.jsonl`, 시각은 UTC)
  - 2026-09-28T06:46:01Z 요청: "계획 단계에선 항상 어떤 ui 구현에 들어가는 항목들을 어떤 자산을 사용할 지(기존 프로젝트에 있는 공용 자산인 지, 다른 도메인에서 사용되는 자산을 공용으로 올려 사용할 지, 외부 라이브러리를 사용할 지, 요구사항 내에 있는 구현해야 할 항목으로 그대로 재사용(공용 목적으로 작업)할 지)를 판단한 문서를 생성해야 하고, 외부 라이브러리 사용 시 해당 라이브러리의 사용 목적과 구현 방식(계약 등), 사용법과 같은 내용을 문서화한 스킬 문서 생성해야 해야 하는 내용 추가해."
  - 06:49:40Z 계획 승인: "오케이. 그렇게 진행"
  - 07:03:56Z 추가 요청: "API 연결 패턴에 controller 구현하라는 항목까지 추가해. 이 controller는 UI 없이 API로부터 들어오는 응답에 대한 ui 계약을 정의한 것과 API에게 제공하는 요청에 대한 ui 계약을 정의해주는 게 controller야. … 다른 도메인의 controller 구현 패턴을 분석하고, 그에 맞게 문서에 내용 추가해."
  - 07:15:35Z 질문 답변: "Proceed — controller 정책도 반영"
  - 07:21:06Z 방향 기준: "logic이 먼저 구현한 경우 controller <- ui 이렇게 ui가 controller 계약에 맞추는 방식, ui가 먼저 구현한 경우엔 controller -> ui 이렇게 ui 계약에 controller가 맞춰 설정되는 방식 … controller -> ui 이렇게 반영되는 경우 ui 항목과 controller 항목이 일치하지 않는 경우 나에게 물어봐."
  - 09-29T07:51:55Z 문서 유지 확인: "UI 자산 문서 생성에 대한 내용이 남아 있으면 그냥 생성해"
  - 09-30T06:01:40Z 커밋 지시: "작업 단위 커밋"
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성

## 1. 목적

- UI 구현 전에 항목별로 어떤 자산을 쓸지 판단하고 그 근거를 문서로 남긴다.
- 외부 UI 라이브러리를 쓰면 기설치 여부와 관계없이 사용 목적·계약·사용법을 스킬 문서로 갖춘다.
- UI와 API 사이에 UI 없는 controller를 두고, 어느 쪽이 먼저 구현됐는지에 따라 누가 누구에게 맞추는지 정한다.

## 2. 이전 설계

- `policy/ui-library/SKILL.md`는 한 문단이었다. "외부 기본 요소는 반드시 `src/shared/ui/`에서 감싸야 하며 … 새로운 UI 의존성을 도입하기 전에 사용자에게 확인받는다." 항목별 자산 선정 문서와 라이브러리 스킬 작성 의무는 없었다(transcript 06:47:32Z 에이전트 확인).
- `lib/agent_policy/role_profiles.py`: `ui-library` 스킬은 `ui` 역할 bundle에만 있었다(`generate`는 전체 스킬). 에이전트가 이를 확인했다. "기획·리뷰 역할의 inject 묶음에는 현재 `ui-library` 스킬이 빠져 있습니다."(06:50:24Z)
- `abstraction-strategy`: "최소 두 사용처가 … 공유할 때만 추상화한다." 요구사항에 공용 목적이 명시된 신규 자산과 충돌할 수 있었다. 에이전트가 계획에서 이 점을 짚었다(06:47:32Z "Proactive Feedback").
- UI·Logic 연결은 "UI 역할이 제공한 최신 props/callback 계약을 다시 읽고 기능을 연결하는 작업"(`task-role-routing/references/logic.md`)뿐이었다. controller 계층과 방향 규칙은 없었다.
- 기존 controller 구현: 에이전트가 `useCpNewsFormController`, `useEventAttendanceDetailController`, `useInquiry*Controller`를 찾았다. "일부 기존 controller에는 `<p>` 같은 JSX가 들어 있고, 사용자 문의 화면에는 응답 가공이 route에 남아 있습니다. 이 부분은 … 표준으로 채택하지 않겠습니다."(07:05:54Z)

## 3. 검토한 방안과 선택

- 자산 선정 문서의 위치·이름(`unknown/ui-asset-plan.md`), 선택지 4개, 라이브러리 스킬의 "세션 초안 → 중앙 인계" 흐름은 에이전트가 계획으로 제시하고 사용자가 "오케이. 그렇게 진행"으로 승인했다(06:47:32Z 계획, 06:49:40Z 승인). 대안을 나란히 비교한 기록은 없다.
- 소비자 저장소에 정책 사본을 두지 않는 규칙 때문에 라이브러리 스킬은 소비자 세션의 `unknown/`에 초안으로 쓰고 중앙 등록으로 넘기게 했다(06:47:32Z 계획 3번).
- controller 방향 규칙은 사용자가 직접 정했다(07:21:06Z). 에이전트는 "controller가 더 정확하다는 이유로 기존 UI 계약을 임의로 바꾸지는 않겠습니다"라고 덧붙였다(07:21:15Z).

## 4. 변경 내용

### 4.1 자산 선정 문서와 라이브러리 스킬

- `policy/common/skills/policy/ui-library/SKILL.md` 재작성
  - UI 구현을 계획하는 모든 작업은 규모·host·역할·`owner`/`contributor`와 관계없이 `unknown/ui-asset-plan.md`를 만든다. 외부 라이브러리를 쓰지 않아도 만든다. 조사·리뷰, 기존 변경의 commit·merge만 하는 요청은 제외한다.
  - 선택지 4개: 기존 공용 자산 재사용, 다른 도메인 자산 공용화, 외부 라이브러리 사용, 요구사항 항목을 공용 자산으로 신규 작성.
  - 계획·구현 승인 요청 전에 문서를 사용자에게 보여 준다. 문서 작성이 소스 변경 허가는 아니다.
  - 외부 UI 라이브러리는 기설치 여부와 관계없이 라이브러리별 `SKILL.md`를 갖춘다. 설치된 모든 패키지를 일괄 문서화하지는 않는다.
  - 중앙 등록: 소비자 세션은 `unknown/ui-library-skills/<library>/SKILL.md`에 초안을 쓴다. 정본 기본 위치는 중앙 `policy/common/skills/reference/libraries/<library>/SKILL.md`다. 등록 전에는 "초안"으로만 보고한다.
- 신규 템플릿
  - `ui-library/references/ui-asset-plan.template.md`: 조사 근거, 항목별 선택 표, 계약·공용화 영향, UI·Logic 연결, 라이브러리 스킬 표, 승인과 변경.
  - `ui-library/references/external-ui-library-skill.template.md`: 목적·범위, 버전·근거, 어댑터 계약, 사용법, 제약·검증, 중앙 등록 상태.
- 신규 `reference/libraries/SKILL.md`: 라이브러리 스킬 색인. 카탈로그에 있다고 모든 소비자에 있다고 가정하지 않는다. `reference/SKILL.md`에 연결.
- `abstraction-strategy/SKILL.md`: 요구사항이 공용 목적·재사용 대상·공개 계약을 명시하고 사용자가 확인했으면 사용처가 하나여도 공용 자산으로 작성할 수 있다. 근거는 자산 선정 문서에 남긴다.
- `AGENT_POLICY.template.md`
  - 탐색 단계(4번)에 "UI 구현을 계획할 때는 역할·작업 규모와 관계없이 `ui-library` 스킬에 따라 항목별 자산 선정 문서를 작성해 승인 요청에 포함한다"를 추가.
  - 같은 4번에 "작업 항목별로 선택한 스킬의 적용 이유와 실제로 적용할 지침, 확인한 코드 경로, 재사용 후보의 채택·확장·제외 이유를 현재 계획에 기록한다"도 추가됐다. 이 문장은 09-29 사용자 지시("1번 : 그 내용 추가하면 돼.", 09-29T07:37:37Z, 스킬 적합성 기록 건)에 해당한다. **[추측]** 같은 줄이라 이 커밋에 함께 묶였다. 커밋 분리 때 에이전트는 "한 파일에 섞인 변경도 해당 단위로 나누고"라고만 적었다(09-30T06:04:37Z).
  - 산출물 절: UI 구현 계획에서는 `owner`·`contributor` 모두 `unknown/ui-asset-plan.md`를 필수로 쓰고 `plan.md` 또는 `handoff.md`에서 연결한다.
- `documentation`, `review-checklist`, `templates/README.md`, `plan.md`, `plan.template.md`, `handoff.md`, `handoff.template.md`: 같은 의무와 연결 칸 추가. 리뷰는 문서 누락·초안을 등록 완료로 보고한 경우를 FAIL로 본다.
- 이 의무는 문서 규칙이다. `documentation`과 `templates/README.md`에 "Git 접근이나 무관한 작업의 기계적 차단 조건으로 사용하지 않는다"를 명시했다.

### 4.2 UI 없는 controller 계약

- 신규 `recipe/api-authoring/references/ui-controller.md`
  - controller는 응답→UI 데이터·상태와 UI 입력·동작→요청을 잇는 adapter이자 interface다. JSX·마크업·CSS를 만들지 않는다.
  - 선행 구현별 기준 표

    | 선행 구현 | 계약 제공자 | 방향 |
    |---|---|---|
    | Logic | Logic의 controller | `controller <- UI` (UI가 맞춤) |
    | UI | 기존 UI의 props·입력·callback | `controller -> UI` (controller가 맞춤) |

  - `controller -> UI`에서 UI 항목과 controller·DTO가 다르면 "**반드시 사용자에게 질문하고 해당 연결 결정을 기다린다.**" 응답에 없는 필드 생성, 입력 누락·강제 변환·임의 기본값, 타입 단언·mock으로 차이를 숨기지 않는다.
  - 서버 데이터·loading·error를 controller state로 복제하지 않는다.
  - 조사한 기존 패턴 표: admin-ui 공지사항·출석 이벤트, user-ui 문의·토론. JSX를 만드는 admin-ui 일부 controller와 user-ui `InquiryRoutes.tsx`는 표준에서 제외한다고 적었다.
  - 검증: 화면 없이 mapper·controller 반환 값·요청 필드를 테스트한다.
- `api-authoring/SKILL.md`: 절차 11·12번과 완료 조건 추가. 1번 조사 대상에 다른 도메인의 controller·공개 타입·mapper 추가.
- `transport-contracts.md`: 표준 경로를 `화면 → UI 없는 controller → 도메인 hook …`으로 바꾸고 계층 표에 Controller 행 추가. 응답 parser의 출력은 "UI 모델"에서 "도메인 데이터"로 바꿨다.
- `data-fetch-layer`, `data-fetch`, `task-role-routing/references/{logic,ui,orchestration,pipeline-roles,workflows}.md`, `AGENT_POLICY.template.md`: 같은 방향 규칙을 참조하도록 문구를 맞췄다.

### 4.3 배포 범위

- `lib/agent_policy/role_profiles.py`: `policy/ui-library/`, `reference/libraries/`, `recipe/api-authoring/references/ui-controller.md`를 `BASE_COMMON_SKILL_PREFIXES`로 옮겼다. 이제 모든 역할 bundle에 들어간다. `ui` 역할의 개별 `ui-library` 항목은 지웠다.

## 5. 회귀 테스트

| 테스트 | 고정하는 것 |
|---|---|
| `tests/test_injection.py::test_ui_asset_and_controller_guidance_reaches_every_host_and_role` | codex·claude·opencode × logic·orchest·ui·generate·review 모두에서 `ui-library/SKILL.md`, 두 템플릿, `reference/libraries/SKILL.md`, `ui-controller.md`가 bundle에 있고 원본과 바이트가 같은지. 소비자 저장소가 바뀌지 않는지 |

- 에이전트 보고: "새 문서의 inject 전달 테스트는 수정 전 실패하고 수정 후 통과했습니다."(09-28T06:56:15Z)
- 문서의 내용(선택지, 방향 규칙)을 검사하는 테스트는 없다.

## 6. 검증 결과

출처: 같은 transcript의 에이전트 보고.

- 자산 선정 정책 반영 후 전체 테스트 361개 통과(09-28T07:21:46Z).
- controller 반영 후 "controller 추가분 관련 55개 테스트와 audit 재검증까지 통과"(07:25:28Z). 이 시점에 전체 테스트를 다시 돌렸다는 기록은 없다.
- 09-29T08:02:44Z: "기존 UI 자산·controller 지침이 모든 host와 role에 포함되는 것도 확인했습니다."
- 커밋 직후: "커밋 후 audit도 통과했습니다."(09-30T06:10:52Z)

## 7. 이후 변경

| 커밋 | 날짜 | 바뀐 것 |
|---|---|---|
| `233e1cf` | 10-02 | 소비자 세션 초안을 받아 `reference/libraries/heroui`, `lucide-react`, `components/trend-badge` 첫 등록. 4.1의 인계 흐름이 처음 쓰인 사례 |
| `c73923a` | 10-09 | `ui-controller.md`에 병렬 구현 행 `controller -> 계약 <- UI` 추가 |
| `84405d9` | 10-10 | 위 병렬 행 등 오케스트레이션 내용을 orchest 세션 전용으로 옮기며 일반 세션 문서를 되돌림. orchest bundle은 전체 스킬을 받게 됨 |
| `8785771`, `cb81ceb` | 10-26, 11-11 | 라이브러리 스킬 갱신·추가(HeroUI·lucide-react, recharts·dnd-kit) |
| `9d1f7b1` | 11-18 | 자산 선정 문서 대상을 UI에서 모든 구현 항목으로 넓히고 선택지를 6개로 늘림. 계획 승인 때 표 확인과 공용 자산 스킬 초안 추가 ([문서](asset-reuse-confirmation-and-shared-asset-skills-2026-11-18.md)) |
| `752d20c` | 11-20 | 공용 자산 중앙 등록은 기준 branch 병합 뒤에 한다는 문장 추가 |
| `eb1fcf6` | 12-07 | 소비자 경로를 `{{PATH:…}}` 등록부 참조로 교체. 5절 테스트도 등록부를 읽도록 수정 |

- 현재(2026-12-11 `main`) 확인 결과
  - `ui-controller.md`의 두 방향 행과 "반드시 사용자에게 질문" 규칙은 그대로 있다. 병렬 행은 없다.
  - `role_profiles.py`의 `BASE_COMMON_SKILL_PREFIXES`에 `ui-library`가 남아 있다.
  - 5절 테스트는 남아 있다.
  - 자산 선정 문서는 9d1f7b1로 범위가 넓어졌다. 파일 이름 `unknown/ui-asset-plan.md`와 라이브러리 스킬 흐름은 유지된다. 중앙 로그 사본에서 `ui-asset-plan.md` 96개를 찾았다.

## 8. 확인하지 못한 것

- 09-29T07:37:37Z 사용자 메시지에 "UI 자산 문서는 내가 별도로 생성하지 말라 명시했기 때문에 그럴꺼야"가 있다. 어느 세션에서 그렇게 지시했는지는 찾지 못했다. 이후 사용자는 문서 생성을 유지하기로 답했다(07:51:55Z).
- 4.1의 스킬 적합성 문장이 이 커밋에 들어간 이유. 위 **[추측]** 외 기록이 없다.
- 선택지 4개, 파일 이름, 초안 경로를 다른 대안과 비교했는지. 계획 승인만 남아 있다.
- 커밋 직전 전체 테스트 결과. 09-28의 361개 통과 뒤 같은 커밋 묶음(aa7a2e4 등)의 변경이 더해졌다. 커밋 단위로 전체 테스트를 돌린 기록은 없다.
