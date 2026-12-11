# 소비자 경로 등록부와 존재 검사 (2026-12-07)

## 0. 요약

- 계기: admin-ui에서 지워진 파일을 중앙 스킬 문서가 가리켜 `start`가 막혔다.
- 커밋
  - `378ab25 docs: admin-ui image-modal 스킬을 판매자 문의 사진 열기 변경에 맞게 갱신` (1개 파일, +1/-24)
  - `eb1fcf6 feat: 정책 문서의 소비자 경로를 경로 등록부 참조로 바꾸고 존재를 검사` (86개 파일, +1492/-317)
- 결정(사용자, 2026-12-07)
  - 문서에 근거 경로를 적는 방식은 유지하되, 세션 시작 때는 존재·누락만 확인한다. 문서의 기능 설명이 실제 코드와 같은지는 판정하지 않는다. 시간이 너무 오래 걸리기 때문이다.
  - 경로는 공통 등록부 하나에 정리하고, 문서는 경로를 직접 쓰지 않고 등록부를 참조한다.
  - 경로를 user 전용, 공통, admin 전용으로 나누고, 프로젝트 안에서는 구조·역할·기능에 맞게 나눈다.
  - 공통 정책 문서도 검사 대상에 넣는다.
  - 설계안 승인: "그대로 진행"

## 1. 발단: image-modal 문서 때문에 `start`가 막힘 (`378ab25`)

- 증상: `bin/agent-policy start --project user-ui --host claude --role orchest`가 `중앙 정책 audit 실패: admin-ui: overlay references a missing path: …image-modal/SKILL.md -> src/pages/ec-inquiry/lib/ec-inquiry-attachment.ts`로 멈췄다.
- 원인: admin-ui `5c74ecf`(판매자 문의를 실서버 API에 연결)가 그 파일과 테스트를 지웠고 `sy-main`에 들어갔다. 문의 첨부를 여는 방식도 바뀌었다.
  - 예전: `onAttachmentOpen`이 파일 이름·확장자로 이미지인지 판단해 이미지면 ImageModal, 아니면 새 탭으로 열었다.
  - 지금: `onImageOpen(imageUrl)`이 응답의 `imageUrls`에 있는 http(s) 사진만 `open-image`로 연다. 새 탭은 열지 않는다.
- 수정: 발행처 표의 행을 "EC 판매자 문의 사진 | `use-ec-inquiry-controllers.ts` `onImageOpen` | 응답의 `imageUrls`에 있고 http(s)일 때. 그 밖의 값은 무시하고 새 탭은 열지 않는다"로 바꾸고, 삭제된 파일의 판정 규칙·경계 사례 표·테스트 안내 절을 지웠다.
- 보강 절로 덧붙이지 않고 원문을 고친 이유: audit는 문서에 남은 경로 자체를 실패로 잡으므로 원문을 두면 계속 실패한다.

## 2. 이전 검사의 한계

당시 audit(`core.py`의 `audit_source_contract`)는 overlay 문서에서 백틱 안의 `src/...`만 정규식으로 뽑아, 소비자 기본 checkout 작업 트리에 있는지만 봤다. 경로 목록은 어디에도 보관하지 않았다.

| 빠지던 경우 | 예 |
|---|---|
| `src/` 밖의 경로 | `tests/...`, `public/...` |
| 행 번호·패턴이 붙은 경로 | `src/a.ts:12`, `src/pages/*` |
| 공통 정책 문서 | `policy/common/**`. 어느 프로젝트에서 확인할지 본문만으로는 알 수 없음 |
| 기준 branch | 작업 트리 기준이라 checkout 상태에 따라 결과가 달라짐 |
| 소비자 저장소가 없을 때 | 경로 검사를 통째로 건너뜀 |

이번 사례의 `tests/ec-inquiry-attachment.test.mjs`도 이미 지워졌는데 잡지 못했다.

## 3. 검토한 방안

| 방안 | 내용 | 판단 |
|---|---|---|
| 범위만 넓히기 | 같은 본문 추출 방식으로 `tests/` 등과 행 번호 경로까지 확인 | 공통 문서는 확인할 프로젝트를 정할 수 없어 사실상 빠짐 |
| 스킬 frontmatter에 근거 경로와 확인 커밋 기록 | 존재·누락·변경(확인 커밋 이후 바뀜)까지 검사 | 변경 감지는 비용이 크고 코드가 바뀔 때마다 판단이 필요 |
| **공통 등록부 + 참조 (채택)** | 경로를 등록부 하나에 모으고 문서는 키로 참조. 존재·누락만 검사 | 사용자 제안. 경로 변경 시 등록부 한 줄만 고침 |

## 4. 설계

### 4.1 등록부

| 파일 | 넣는 경로 | 확인 대상 | 이전 직후 항목 수 |
|---|---|---|---|
| `projects/paths/common.json` | 두 프로젝트에 같은 경로로 있는 것 | 두 프로젝트 | 79 |
| `projects/paths/admin-ui.json` | admin-ui에만 있는 것 | admin-ui | 145 |
| `projects/paths/user-ui.json` | user-ui에만 있는 것 | user-ui | 70 |

- 키는 FSD 계층 → slice → 역할 순서다. 예: `pages.ec-inquiry.hook.use-ec-inquiry-controllers`
- 폴더는 마지막 키를 `dir`로, 값을 `/`로 끝낸다. 파일·glob은 `dir`이 아닌 키를 쓴다.
- 값은 `src/`·`tests/`·`public/`·`scripts/` 아래만 받는다. 상대 이동, 절대 경로, 행 번호, 중괄호, 자리표시자, 공백은 쓰지 않는다. glob은 허용한다.
- 위치를 `projects/`로 둔 이유: 중앙 `CLAUDE.md`가 프로젝트 경로를 `projects/`의 소유로 정한다. `CLAUDE.md`·`AGENTS.md` 소유권 목록에 등록부를 한 줄 추가했다.

### 4.2 참조

- 문서에는 `` `{{PATH:<범위>:<키>}}` ``를 쓴다. 범위는 `common`, `admin-ui`, `user-ui`다.
- 렌더할 때 실제 경로로 바뀐다(`core.render_content`). 하위 에이전트 본문은 렌더 경로가 달라 `_agent_contracts`에도 치환을 넣었다. 세션의 에이전트는 등록부를 열 필요 없이 실제 경로를 읽는다.
- 모르는 키는 치환하지 않고 남겨 audit가 잡게 한다.
- overlay 문서는 `common`과 자기 프로젝트 키만 쓸 수 있다. 공통 문서는 세 범위를 모두 쓸 수 있다.
- 꺾쇠가 든 `{{PATH:<범위>:<키>}}`는 규칙 설명으로 보고 참조로 세지 않는다.
- 등록부는 정책 source digest에 포함된다.

### 4.3 audit (`lib/agent_policy/path_registry.py`, `start`가 실행)

| 검사 | 실패 문구 |
|---|---|
| 등록 경로가 각 프로젝트 `base_branch` 커밋에 있는지(`git ls-tree`, 작업 트리 무관). `common`은 두 프로젝트 모두. glob은 하나 이상 맞아야 함 | `registered path missing on <프로젝트> base branch: <범위>:<키> -> <값>` |
| 기준 branch를 읽을 수 있는지 | `cannot read base branch tree: <프로젝트>` |
| 공통·adapters·overlay 문서의 코드 블록 밖 inline code에 소비자 경로를 직접 썼는지. `src/` 등 네 뿌리와 `pages/` 같은 FSD 단축 표기. `<`가 든 자리표시자와 `~/` 별칭은 제외 | `literal consumer path (use {{PATH:...}}): <문서> -> <경로>` |
| 없는 키 참조 | `unknown path reference: <문서> -> {{PATH:…}}` |
| overlay가 다른 프로젝트 범위를 참조 | `path reference outside its project: …` |
| 어떤 문서도 쓰지 않는 등록 항목 | `unused path registry entry: <범위>:<키>` |
| 참조 문법이 틀림 | `malformed path reference: …` |
| 등록부 파일 구성·값 형식 | `unexpected/missing path registry file: …`, `invalid path registry value: …` |
| 렌더 결과에 치환되지 않은 참조가 남음 | `unresolved placeholder: <파일>` |

기존 overlay `src/` 정규식 검사는 이 검사로 대체했다.

### 4.4 기본값으로 정한 것

| 항목 | 정한 값 | 이유 |
|---|---|---|
| 확인 기준 | `sy-main` 커밋 | checkout 상태와 관계없이 결과가 같음 |
| `common` 분류 | 두 프로젝트에 같은 경로로 있으면 `common` | 같은 경로에서 다른 기능을 하는 경우는 드묾 |
| 설명용 예시 경로 | `<domain>`, `<파일>` 같은 자리표시자로 바꾸고 검사에서 뺌 | 실제 경로와 섞이지 않게 |
| 중괄호 묶음 | 파일별 항목으로 펼침 | 파일마다 확인 |
| 행 번호 | 쓰지 않음 | 코드가 조금만 바뀌어도 틀린 값이 됨 |
| 코드 블록 안 import 예시 | 검사하지 않음 | 설명용 코드 |

## 5. 이전 작업

- 스크립트로 등록부 초안을 만들고 문서 75개의 경로를 참조로 바꿨다. 대상은 공통 문서, adapters 문서, overlay 문서다.
- 렌더 결과에서 표기가 달라진 곳
  - `pages/ec-*` 같은 단축 표기에 `src/`가 붙었다(38곳).
  - 폴더 경로 끝에 `/`가 붙었다(18곳).
  - heroui 문서의 CSS 행 번호(`:26` 등)가 빠졌다(12곳).
  - 중괄호로 묶은 경로는 파일 하나씩 적었다.
- 스크립트가 자동으로 분류하지 못한 17건은 손으로 처리했다.

| 문서 | 경로 | 처리 |
|---|---|---|
| `CHILD_AGENT_CORE.template.md` (4건) | `src/a.ts` (셸 예시) | `<파일>`로 바꿈. 이 예시를 guard에 넣는 테스트도 맞춤 |
| `handoff-and-ownership.md` (2건) | `src/features/tasks/TaskPanel.tsx`, `useTask.ts` (지어낸 예시) | `src/features/<domain>/...` |
| `orchestration.md` | `src/features/roulette` (예시) | `--scope src/features/<domain>` |
| `embla-carousel/SKILL.md` | 중괄호 묶음 | 파일별로 나눔 |
| `embla-carousel/SKILL.md` | `shared/lib/security/imageOriginPolicy` | 이 정책은 user-ui `a3fdae2`에서 제거됨. 설명을 지금 동작("`image.src`를 trim해 값이 있으면 그린다, 출처는 제한하지 않는다")으로 고침 |
| `heroui/SKILL.md` (5건) | drawer·AppMenuDrawer·accordion·quantity-stepper·chip-group 중괄호 묶음 | 파일별로 나눔 |
| `recharts/SKILL.md` | chart 중괄호 묶음 | 파일별로 나눔 |
| admin-ui `thumbnail/SKILL.md` | `shared/ui/thumbnail/thumbnail` (확장자 없는 모듈) | grep 패턴을 `~/shared/ui/thumbnail/thumbnail` 별칭으로 바꿈 |
| 키 충돌 | `shared.api.common.api-result`가 파일 키이자 폴더 접두어 | 파일 키를 `api-result-barrel`로 둠 |

- 규칙 문서: `ui-library` 스킬에 "중앙 등록 때 경로를 등록부에 넣고 참조로 쓴다"를 넣었다.

## 6. 새 경로를 쓰는 절차

1. 경로가 대상 프로젝트의 `sy-main`에 병합됐는지 확인한다. 등록부는 기준 branch 커밋으로 검사한다.
2. 두 프로젝트에 같은 경로로 있으면 `common.json`, 한쪽에만 있으면 그 프로젝트 파일에 넣는다.
3. 키는 계층·slice·역할 순서로 둔다. 폴더는 `….dir`과 `/`로 끝나는 값을 쓴다.
4. 문서에는 `` `{{PATH:<범위>:<키>}}` ``로 쓴다.
5. `bin/agent-policy audit`로 확인한다. 등록만 하고 쓰지 않으면 `unused` 실패가 난다.
6. 경로가 바뀌거나 지워지면 등록부 값을 고치거나 항목과 참조를 함께 지운다.

## 7. 회귀 테스트 (`tests/test_path_registry.py`, 14개)

- 참조 치환과 모르는 키 보존, inline code에서만 직접 경로 찾기, 등록부 값 거부 규칙
- 기준 branch 커밋 기준 존재 확인(작업 트리의 미추적 파일은 무시), 읽을 수 없는 branch 보고
- 정상 통과, 직접 경로 실패, 모르는 키·다른 프로젝트 범위·미사용 항목 실패, 프로젝트별 존재, 파일 구성
- 렌더·digest 연결, 치환되지 않은 참조, 하위 에이전트 본문 치환, 규칙 설명용 표기 제외

기존 테스트 두 개(`test_injection.py`의 UI 자산 안내 전달, `test_orchestration.py`의 역할 본문 단일 출처)는 "번들 문서 = 원본 바이트"를 확인했다. 이제 렌더 때 참조가 바뀌므로 원본을 등록부로 치환한 값과 비교하게 고쳤다.

## 8. 검증과 한계

- 전체 520개에서 위 두 테스트의 하위 케이스 27건이 실패했다. 기대값을 고친 뒤 두 테스트만 다시 돌려 통과했고, 그 뒤 전체를 다시 돌리지는 않았다.
- audit 세 대상(central-contract, admin-ui 331, user-ui 261) PASS.
- 커밋 분리: B 변경과 같은 파일 9개가 겹쳐 B 시점 내용을 따로 만들어 `6631e53`에 넣었다. `6631e53` 단독 시점은 image-modal 문제로 audit가 실패하고 `378ab25`에서 해소된다.
- 기능 설명이 코드와 맞는지는 검사하지 않는다. 파일이 남아 있고 동작만 바뀌면 통과한다(1절 사례의 나머지 절반).
- 코드 블록 안의 경로, 백틱 없이 본문에 쓴 경로는 검사하지 않는다.
