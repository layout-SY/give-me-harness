# Claude 하위 에이전트 모델 고정 제거와 코딩 규칙 정리 (2026-09-09)

## 0. 요약

- 커밋: `b6b01df chore: 역할별 모델 지정과 코딩 규칙 정리` (9개 파일, +4/-8)
- 커밋 본문
  - "Claude 하위 역할의 모델 고정을 제거하고 현재 주입된 역할 참조를 사용한다."
  - "필수 portfolio 스킬과 page·hook 화살표 함수, type alias 우선 규칙을 반영한다."
  - "검증: 해당 커밋 구성의 관련 테스트 22개 통과, 중앙·admin-ui·user-ui audit PASS."
- 계기: 2026-09-08 중앙 감사·개선 작업의 F14 "정책 일치" 항목이다. [runtime-remediation-2026-09-08.md](runtime-remediation-2026-09-08.md)의 결함 표에 "필수 portfolio binding, … Claude 고정 모델 제거, type alias·page/hook arrow 문서 정리"로 적혀 있다.
- 사용자 결정
  - 14개 항목 개선안 승인(2026-09-08T11:19:26Z): "proceed". 출처 `~/.codex/sessions/2026/09/08/rollout-2026-09-08T18-43-13-01a08066-741b-74b1-8c71-325b92c2c26e.jsonl`(이하 R3). 시각은 기록의 UTC 값이다.
  - 커밋 지시(2026-09-09 16:43:18 KST): "작업 단위로 묶어서 커밋 진행해". 출처 `~/.codex/history.jsonl`, Codex 세션 `01a0818c-e3f7-7e13-957b-f2c125b8a8e9`. 이 세션의 rollout 파일은 남아 있지 않다.
  - 이 네 가지를 항목별로 따로 고른 기록은 없다. 개선안 전체 승인에 포함됐다.
- 변경 내용은 R3에서 2026-09-08에 작성됐다. 다음 날 위 지시로 여러 커밋을 나눌 때 이 커밋으로 묶였다(같은 날 18:53에 `e60ade9` 등이 이어서 커밋됨).
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성

## 1. 목적

1. Claude 하위 에이전트 정의에서 특정 모델(opus·sonnet) 고정을 없앤다.
2. generator가 역할 reference를 고정 경로가 아니라 주입된 시스템 프롬프트에서 찾게 한다.
3. 모든 inject 역할 번들에 portfolio 스킬을 넣는다.
4. 공통 코딩 문서를 사용자 코딩 지침(type alias 우선, page·hook arrow function)과 맞춘다.

## 2. 이전 설계

| 항목 | 이전 상태 | 들어온 커밋 |
|---|---|---|
| 모델 고정 | `evaluator`·`generator`·`refactorer`는 `model: opus`, `planner`·`publisher`·`watcher`는 `model: sonnet` | `1fc8070` (2026-08-26, 최초 구축) |
| generator reference | "Logic 역할이면 `…/references/logic.md`, UI 역할이면 `…/references/ui.md`, 통합 구현이면 둘 다 읽는다" | 확인하지 않음 |
| portfolio 스킬 | `BASE_COMMON_SKILL_PREFIXES`에 없음 | — |
| 타입 규칙 | 두 주체 사이의 계약(속성, 콜백, 훅 반환, 어댑터 API)은 `interface`, 유니온·파생 타입·DTO·로컬 상태는 `type` | `1fc8070` |
| arrow 규칙 | 없음 | — |

모델을 opus·sonnet으로 나눈 이유를 적은 기록은 찾지 못했다.

R3의 감사 보고서 초안(2026-09-08T09:57:25Z, 원본 `/private/tmp/…audit-2026-09-08.md`는 지금 없음)이 불일치를 이렇게 적었다.

- portfolio: "owner의 portfolio 의무는 공통인데 logic/ui/orchest/review bundle에는 portfolio SKILL이 없음"
- 코딩 지침: "type alias 선호와 공통 type-definition의 interface 사용 규칙에 차이. 페이지/hook arrow 규칙도 공통 coding-convention에 없음"

"사용자 코딩 지침"은 R3 세션 컨텍스트(L5, 09:44:25Z)에 들어 있던 사용자 지침이다: "TypeScript: No `any`, strict typing, prefer Type Aliases.", "case : when creating/modifing, always use arrow function on every pages/hooks".

## 3. 검토한 방안과 선택

| 항목 | 기록된 방안 | 실제 반영 | 출처 |
|---|---|---|---|
| portfolio | "필수 산출물 관련 skill을 base binding에 포함하거나 공통 문서로 자급 가능하게 정리" | base binding에 포함 | 감사 초안 09:57:25Z |
| 모델 | "Claude 하위 agent의 고정 sonnet/opus는 역할 정책에서 분리한다. host가 지원하는 모델 상속 또는 별도 실행 설정으로 이동하고 유효 설정에서 확인한다. 특정 모델을 공통 정책에 고정하지 않는다." | `model:` 줄만 삭제. 별도 실행 설정은 추가하지 않음 | 개선안 11:13:30Z |
| 코딩 규칙 | "사용자 지정 type alias 선호와 page/hook arrow 규칙은 적용 범위를 밝힌 공통 코딩 문서로 반영하며 라이브러리상 예외가 필요한 경우 그 이유를 기록한다." | 아래 4절대로 반영 | 개선안 11:13:30Z |

- 두 portfolio 방안 중 무엇을 고를지 사용자가 답한 기록은 없다. 개선안 전체를 "proceed"로 승인했다.
- 모델 원칙의 배경: V3 작업 평가에 "model 선택은 host와 role과 독립적으로 유지돼 모델 교체가 정책 권한 변경으로 이어지지 않는다"가 있다(`.codex/logs/sessions/2026-09-03-host-neutral-branch-v3/evaluation-log.md` 25행, 커밋 `cf2c1c6`). **[추측]** 이 원칙과 어긋나는 고정값을 정리한 것으로 보인다.

## 4. 변경 내용

| 파일 | 변경 |
|---|---|
| `adapters/claude/files/.claude/agents/{evaluator,generator,planner,publisher,refactorer,watcher}.md` | frontmatter의 `model:` 줄 삭제 |
| `adapters/claude/files/.claude/agents/generator.md` | reference 안내를 "주입된 시스템 프롬프트에 나열된 현재 역할 reference를 읽는다. 통합 구현 역할에는 Logic과 UI reference가 함께 제공된다."로 변경 |
| `lib/agent_policy/role_profiles.py` | `BASE_COMMON_SKILL_PREFIXES`에 `.agent-policy/common/skills/policy/portfolio/` 추가. 모든 역할 번들에 portfolio 스킬이 들어감 |
| `policy/common/skills/policy/coding-convention/SKILL.md` | "생성·수정하는 page와 hook은 arrow function으로 작성한다." 추가 |
| `policy/common/skills/policy/type-definition/SKILL.md` | 속성·콜백·훅 반환값·DTO·로컬 상태를 포함해 `type` alias 우선. `interface`는 라이브러리 확장·declaration merging처럼 필요할 때 이유를 적고 사용. 사용자 지정 규칙과 실제 프로젝트 지침 우선 |

작성 시점(R3)

- 타입·arrow 규칙과 `model:` 줄 삭제: 2026-09-08T11:48:18Z (L689)
- portfolio prefix 추가: 2026-09-08T11:24:48Z (L455)
- generator 안내 변경: 2026-09-08T12:24:49Z (L1077). 같은 패치가 `project-ui/SKILL.md`의 고정 경로도 바꿨지만 그 파일은 이 커밋에 없다.

`model:`을 지운 뒤 Claude 하위 에이전트가 어떤 모델로 실행되는지는 Claude Code 기본 동작에 맡겨진다. **[추측]** 부모 세션의 모델을 따르게 하려는 의도로 보인다. 개선안의 "유효 설정에서 확인한다"를 수행한 기록은 찾지 못했다.

## 5. 회귀 테스트

- 이 커밋에는 테스트 파일 변경이 없다.
- portfolio 포함 여부는 이어진 커밋 `e60ade9`(2026-09-09 18:53, refactor: 호스트 이벤트와 세션 런타임 처리 분리)가 고정했다.
  - `tests/test_remediation.py::test_every_owner_role_can_read_portfolio_skill`: logic·ui·orchest·review·generate 번들에 `portfolio/SKILL.md`가 있음
  - `lib/agent_policy/core.py`의 audit 검사: 모든 프로젝트·host·role 조합에 portfolio 스킬이 없으면 `required portfolio skill missing`
- 모델 줄 삭제, arrow 규칙, type alias 규칙을 고정하는 테스트는 현재 `tests/`에 없다(`model:`, `arrow function`, `type` alias 문자열 검색 결과 없음).

## 6. 검증 결과

- 커밋 본문: "해당 커밋 구성의 관련 테스트 22개 통과, 중앙·admin-ui·user-ui audit PASS."
- 어떤 22개 테스트인지는 기록이 없다. 커밋 세션 rollout이 남아 있지 않다.

## 7. 이후 변경

- `generator.md`: `c520a31`(2026-10-09), `f2541b3`(2026-10-09), `84405d9`(2026-10-10)이 오케스트레이션 하위 에이전트 계약으로 고쳤다. 이 커밋의 reference 안내 문장은 현재 12행에 그대로 있다.
- 모델: 현재 `adapters/` 아래 어떤 파일에도 `model:` 줄이 없다. 중앙 `CLAUDE.md`는 "모델 이름은 정책과 분리하고 `start --host`와 `--model`의 독립 인자로 유지한다"고 적는다.
- portfolio: `role_profiles.py` 50행에 그대로 있다.
- arrow 규칙: `coding-convention/SKILL.md` 10행에 그대로 있다. 이후 `eb1fcf6`(2026-12-07)은 다른 줄의 경로 표기만 바꿨다.
- type alias 규칙: `type-definition/SKILL.md`는 이 커밋 뒤 바뀌지 않았다.

## 8. 확인하지 못한 것

- 커밋을 만든 Codex 세션(`01a0818c-…`)의 대화 기록. `~/.codex/history.jsonl`의 사용자 입력만 남아 있다.
- 커밋 본문의 "관련 테스트 22개"의 목록.
- 처음에 opus·sonnet을 역할별로 나눈 이유.
- `model:` 삭제 뒤 실제 하위 에이전트 모델이 어떻게 정해졌는지.
- 커밋 제목의 "역할별 모델 지정"은 내용상 "역할별 모델 고정 제거"다. 제목을 이렇게 정한 이유는 기록에 없다.
