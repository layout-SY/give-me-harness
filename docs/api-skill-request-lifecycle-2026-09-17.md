# 공통 API 연결 스킬과 요청 수명 규칙 정리 (2026-09-17)

## 0. 요약

- 커밋: `34f2dab refactor: 공통 API 연결 스킬과 요청 수명 규칙 정리` (6개 파일, +116/-46)
- 계기: user-ui·admin-ui의 API 연결 패턴 전수조사. 조사 결과와 근거는 이미 [API 연결 패턴 조사](api-pattern-audit-2026-09-17.md)와 [API 파일 전수 목록](api-pattern-inventory-2026-09-17.md)에 있다. 이 문서는 그 결과 중 **중앙 스킬에 반영한 부분**만 다룬다.
- 사용자 결정(출처: `~/.codex/history.jsonl`, 세션 `01a0acfa-6f5d-7943-94d8-0cfe8a5f5e03`, 시각은 KST)
  - 09-17 10:29:41 요청: "user-ui/admin-ui에 들어가는 logic 구현 파트 쪽에 자주 사용하는 패턴을 공통화 하여 스킬화 하고 싶어. API 연결 관련 패턴인데 … 전수조사하여 … 일관되게 사용하고 있는 지 조사해."
  - 10:31:32 역할·범위 확인: "제안한 역할·범위로 진행"
  - 12:07:02 방향 지정: "스킬의 기존 안내의 React 18·Jotai 관련 항목들은 전부 레거시이므로 제거해. 그리고 user-ui의 useApi의 동시 요청/로딩 종료는 admin-ui의 방향을 따라가."
  - 14:45:34 커밋 지시: "작업 단위 커밋"
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성

## 1. 목적

- 두 앱의 신규 API는 `도메인 API factory → ApiClient → DTO/parser → TanStack Query`로 수렴하고 있었다. 하지만 parser 위치, 취소 변환, mutation 캐시 갱신 순서가 도메인마다 달랐다(조사 문서 1·3절).
- 기존 스킬 일부가 실제 코드와 맞지 않았다. 조사 문서의 API-11: "기존 use-api 스킬의 모든 API에 useApi 강제, onError만 호출, overload 순서, debounce 금지 설명이 현재 코드와 다름".
- 목적은 두 앱에 공통인 **책임과 계약**을 스킬로 남기는 것이었다. 앱마다 다른 인증, TTL, 반환 타입은 하나로 맞추지 않았다(조사 문서 1절).

## 2. 이전 설계

- `recipe/api-authoring/SKILL.md` 5번: "API 파일은 `api/<도메인>/<도메인>.api.ts`에 두고 `<도메인>Api(client)` factory가 `<HTTP메서드><도메인><대상>` 메서드를 반환하게 합니다." admin-ui의 `create<도메인>Api` 명명과 맞지 않았다.
- 전송 계약(검증 경계, null, 인증, 취소, multipart)과 Query 캐시 규칙을 담은 참조 문서가 없었다.
- `recipe/data-fetch/SKILL.md` 3번: "로딩/오류/취소를 처리하는 상태 훅을 추가합니다." Query가 이미 맡는 상태를 따로 만들 여지가 있었다.
- admin-ui overlay `custom-hooks/use-api/SKILL.md`
  - "화면에서 API를 호출할 때 이 훅을 거친다."
  - "`onError`가 있으면 그것만 호출한다." 실제 코드는 먼저 `reportApiFailure`에 넘긴다(조사 문서 API-11).
  - "race 가드가 이미 있으므로 별도 디바운스 취소 로직을 중복 구현하지 않는다."

## 3. 검토한 방안과 선택

출처: 중앙 세션 산출물 `.codex/logs/sessions/api-pattern-standardization/portfolio-log.md`(커밋 `b4d89b3`).

| 쟁점 | 검토한 방안 | 선택 | 결정 주체 |
|---|---|---|---|
| 공통화 방식 | 모든 API의 폴더·이름·반환 형식 통일 / 책임·계약만 표준화 | 책임·계약만 표준화. "auth/RTC의 수명, 두 앱의 인증, nullable 응답·mutation body가 실제로 다르므로 전면 통일은 영향 범위가 크다" | 에이전트 선택. 사용자 확인 기록은 없다. |
| 스킬 구조 | 새 범용 API registry / 기존 스킬 확장 | 기존 스킬 확장, 상세는 references로 분리 | 에이전트 선택 |
| user-ui useApi | admin hook 전체 복사 / sequence 판정만 이식 | sequence만 이식. 두 앱의 반환 형식이 달라 전체 복사는 소비처와 오류 UX까지 바꾼다 | 방향은 사용자(12:07), 방식은 에이전트 |
| 새 호출 시 이전 요청 | 즉시 abort / 결과만 무시 | 결과만 무시. "최신 결과 선택과 실제 HTTP 중단은 다른 의미이며 서버 mutation은 이미 실행되었을 수도 있다" | 에이전트 선택 |

## 4. 변경 내용

### 4.1 `policy/common/skills/recipe/api-authoring/SKILL.md`

- 5번 교체: 기존 FSD slice의 `api/` 경계를 유지한다. user-ui `<도메인>Api(client)`와 admin-ui `create<도메인>Api(client)`처럼 확인된 명명을 따른다. factory 안에서 도메인이 분명하면 `getList`, `getDetail` 같은 지역 이름을 허용한다. 규칙에 맞추려는 파일 이동·일괄 개명은 하지 않는다.
- "상황별 참조" 절 추가: 전송 계약과 Query·명령형 요청 문서로 안내한다. 스택은 현재 `package.json`·lockfile·소스에서 확인한다.
- 완료 조건: "API 이름에서" → "API의 소속 factory와 이름에서".

### 4.2 `references/transport-contracts.md` (신규)

- 표준 경로: `화면 → 도메인 hook / query·mutation options → 도메인 API factory → ApiClient → Axios`. 미연결 레거시 파일은 표준 근거가 아니다.
- 계층별 책임 표: 요청 DTO·mapper, API factory, 응답 parser, Query/mutation.
- 검증 경계: 외부 값은 `unknown`에서 parser로 좁힌다. Query 캐시나 UI 모델에 들어가기 전 **한 번만** 검증한다.
- 실패 `ApiResult`는 throw로 바꾼다. 업무 실패와 HTTP·네트워크·취소 reject를 모두 검증한다.
- 인증: user-ui의 token 자동 부착과 admin-ui의 `authRequired`는 다른 계약이라 서로 복사하지 않는다.
- Axios 인자 순서 `(url, body, config)`를 확인한다. 조사 문서 API-04(DAO POST의 config가 body 자리에 들어간 잠재 결함)에서 온 규칙이다.
- 예외: auth token 교환·refresh, RTC token, meeting-entry timeout/heartbeat는 근거가 있으면 유지한다.
- 개발 환경의 mock 성공 fallback을 표준으로 쓰지 않는다. 조사 문서 API-05에서 온 규칙이다.

### 4.3 `references/query-mutation.md` (신규)

- 조회: Query가 로딩·오류·취소·캐시를 맡는다. `useApi`로 다시 감싸지 않는다. key에는 결과를 바꾸는 모든 값을 넣는다.
- mutation별 캐시 표: 생성·수정·삭제·관계 변경.
- 캐시를 직접 덮을 때 순서: `await cancelQueries → setQueryData / removeQueries → invalidateQueries`. 조사 문서 API-02(admin CP 일부 도메인에 상세 조회 취소 없음)에서 온 규칙이다.
- 낙관적 갱신: `onMutate` 취소·snapshot·patch, `onError` rollback, `onSettled` 재검증.
- `useApi` 최신 호출 우선 4개 규칙. 핵심은 "**최신 호출이 끝나면 loading을 종료한다.** 이전 호출이 아직 남아 있어도 기다리지 않는다." 사용자 결정(12:07)을 문서화한 것이다.
- 두 앱의 공개 반환 형식은 다르게 둔다(user-ui `completed/failed/canceled`, admin-ui `ApiResult`·원시 값·`{ canceled: true }`).
- 최신 응답 판정과 debounce는 목적이 달라 함께 쓸 수 있다. 이전 overlay의 "디바운스 중복 구현 금지"를 대체한다.

### 4.4 `recipe/data-dto/SKILL.md`, `recipe/data-fetch/SKILL.md`

- data-dto: 응답 타입 지정만으로 검증을 대신하지 않는다. API factory에서 검증한 응답을 hook에서 다시 parse하지 않는다. null·undefined·필드 생략을 구분한다.
- data-fetch: 2·3·5번 교체. 기존 DTO/parser·factory 재사용, 서버 조회는 Query hook에 맡기고 `useApi`로 감싸지 않음, mutation 후 key 재검증과 signal 전달 확인.

### 4.5 `projects/overlay/admin-ui/skills/reference/custom-hooks/use-api/SKILL.md`

- 실제 admin-ui 계약으로 다시 썼다.
  - 옵션에 `unauthorizedBehavior` 추가.
  - 실패는 먼저 `reportApiFailure`에 넘기고, `onError`가 있으면 이어서 호출한다. 전역 보고는 생략되지 않는다.
  - throw·cancel·AbortError는 런타임에서 `undefined`를 돌려준다. 선언 타입과 다른 점을 기존 제약으로 적었다(조사 문서 API-10).
- "화면에서 API를 호출할 때 이 훅을 거친다"를 지웠다. 서버 캐시 조회·mutation은 Query를 쓰고, `useApi`는 명령형 lifecycle 조정에만 쓴다.
- 수정 시 finally의 상태 갱신에도 mounted 조건을 두라는 규칙을 더했다.

### 4.6 이 커밋에 없는 것

- user-ui `src/shared/lib/hooks/use-api.tsx` 변경은 user-ui `57c88ac fix: useApi 동시 요청을 최신 호출 기준으로 처리`(09-17 15:52)로 따로 커밋됐다.
- React 18·Jotai 안내 제거는 전역 `~/.codex/AGENTS.md`에서 했다. 중앙 저장소에는 해당 안내가 없었다(`exploration.md`). 전역 파일은 Git 밖이라 커밋 기록이 없다.
- 조사 문서·전수 목록·세션 산출물은 `b4d89b3 docs: API 패턴 전수조사와 포트폴리오 기록`(09-17 16:03)에 들어갔다.
- `implementation-log.md`: "api-authoring의 기존 2·6·9번 지침 변경은 스테이징에서 제외했다." 다른 세션의 미커밋 변경이었다. **[추측]** 이 변경은 `f990c26 docs: 공통 응답 DTO 재사용 지침 보완`(09-28)에서 2·3·6·9번이 바뀐 것과 같은 것으로 보인다.

## 5. 회귀 테스트

- 중앙 저장소에는 이 커밋으로 추가·변경한 테스트가 없다. 문서 내용을 고정하는 테스트도 없다.
- 렌더 결과에 새 references가 들어가는지는 `bin/agent-policy audit`의 bundle 검사로만 확인했다(`review-log.md`).
- user-ui의 회귀 테스트(`use-api.test.tsx`)는 user-ui 커밋 `57c88ac`에 있다. 두 완료 순서, 오래된 성공·실패 무시, 최신 실패 시 loading 종료를 고정한다.
- 이후 `74b92c9`(12-10)가 `tests/test_rendering.py`에서 `transport-contracts.md`의 admin-ui 예외 절을 검사하기 시작했다. 이 커밋의 원래 내용을 고정하는 테스트는 아니다.

## 6. 검증 결과

출처: `.codex/logs/sessions/api-pattern-standardization/review-log.md`.

| 검증 | 결과 |
|---|---|
| user-ui useApi 회귀, 변경 전 | 19개 중 5 실패 / 14 통과 |
| user-ui useApi + useMeetingEntry + MeetingPage, 변경 후 | 36개 통과 |
| user-ui 전체 `npm run test` | 758개 중 720 통과 / 38 실패. MSW endpoint 불일치, UI assertion·timeout. 변경 전 전체 비교는 하지 않았다. |
| user-ui lint, build | 통과. 500 kB chunk 경고 남음 |
| 중앙 `python3 -m unittest discover -s tests -v` | 344개 통과 |
| `bin/agent-policy audit` | central-contract, admin-ui 276개·user-ui 206개 bundle 파일 통과 |

- 실제 backend와 브라우저 E2E는 실행하지 않았다.

## 7. 이후 변경

| 커밋 | 날짜 | 바뀐 것 |
|---|---|---|
| `f990c26` | 09-28 | api-authoring 2·3·6·9번 보강. `transport-contracts.md`에 "공통 응답 DTO 재사용" 절, data-dto에 공통 DTO import 규칙 |
| `ed79c48` | 09-30 | api-authoring에 UI 없는 controller 단계(11·12번)와 `ui-controller.md` 추가. 표준 경로에 controller 계층 삽입 ([문서](ui-asset-selection-and-controller-contract-2026-09-30.md)) |
| `eb1fcf6` | 12-07 | 소비자 경로를 `{{PATH:…}}` 등록부 참조로 교체 |
| `74b92c9` | 12-10 | `transport-contracts.md`에 "응답 검증의 환경 예외(admin-ui)" 절 추가 |

- 현재(2026-12-11 `main`) 확인 결과
  - api-authoring 5번의 factory 명명 규칙, "상황별 참조" 절, `query-mutation.md`의 최신 호출 우선 규칙, admin-ui overlay의 `reportApiFailure` 순서와 "최신 호출의 finally만 loading을 내린다"가 그대로 있다.
  - 두 앱의 `use-api.tsx`는 이후 바뀌지 않았다. user-ui 마지막 변경은 `57c88ac`(09-17), admin-ui `sy-main`은 `a4c4ec9`(09-10)다. 문서의 동작 설명은 지금 코드와 맞는다.

## 8. 확인하지 못한 것

- 이 작업의 Codex 대화 원문. `~/.codex/sessions/2026/09/17/` 폴더는 비어 있다. 안내받은 `rollout-2026-09-10T12-10-44-…jsonl`은 09-16 11:49에 끝나 이 작업을 담지 않는다. 사용자 입력은 `~/.codex/history.jsonl`에서만 확인했다.
- 3절 방안들을 사용자에게 제시했는지. 남은 기록은 에이전트가 쓴 `portfolio-log.md`뿐이다.
- 스테이징에서 뺀 2·6·9번 변경이 어느 세션의 것이었는지.
- 전역 `~/.codex/AGENTS.md`에서 무엇을 지웠는지. Git 밖 파일이라 diff가 남지 않았다.
- 조사 문서의 후속 과제(API-02 캐시 경합 수정, API-03 mutation parser 보완, API-04 DAO config 위치 등)가 소비자 저장소에서 처리됐는지는 이번에 확인하지 않았다.
