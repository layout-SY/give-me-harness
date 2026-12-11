# 선행 작업 병합 대기와 보호 실행기 출력 요약 (2026-11-19)

## 0. 요약

- 커밋: `e58e05d fix: 선행 작업 병합까지 대기하고 보호 실행기 출력을 요약` (8개 파일, +298/-17)
- 계기: 소비자 오케스트레이션 세션이 보고한 두 문제
  1. `board-wait`가 선행 작업의 커밋에서 풀렸다. 요청은 "`sy-main` 병합 후 이어서 작업"이었다.
  2. `review`·`complete`·`execute` 출력이 한 번에 47MB까지 커졌다.
- 사용자 결정(2026-11-19 "권장안대로 진행"): 두 문제 모두 A안
  - 대기: 대기마다 조건을 저장하고, 병합 여부는 실제 Git 포함 관계로 판정한다.
  - 출력: 기본 출력은 요약만 보여 주고, 전체는 `show <ID> --detail`로 본다. 저장하는 근거는 바꾸지 않는다.

## 1. 병합 전에 풀리는 대기

### 1.1 발생한 문제

- 선행 작업이 커밋되자 대기가 풀렸다. 그 뒤로 병합까지 기다릴 방법이 없었다.
- guard가 Bash 반복문을 막아서 30분짜리 Monitor를 다섯 번 다시 걸어야 했다.

### 1.2 원인

1. 대기를 푸는 조건은 계약 전체에 하나로 고정돼 있었다. `release()`는 선행 작업의 단계가 `release_stages`에 있는지만 봤고, 목록의 첫 값이 `committed`다. 이 대기는 원래 "선행 작업이 커밋하면 바뀐 파일만 보고 재계획한다"는 용도로 만들어졌다.
2. 한 번 풀리면 `wait()`가 즉시 끝나므로 다시 실행해도 더 기다리지 않는다.
3. 보호 실행기로 병합해도 현황판 단계는 바뀌지 않는다. 병합 결과는 branch 관계 그래프에만 기록된다. 또 `merged` 단계는 직접 부모 기준이라 "`sy-main` 병합"을 표현하지 못한다.
4. 보호 실행기는 `;`, `&&`, `|`, `()`, 리다이렉션을 거부하므로 반복문으로 감싸 기다릴 수도 없다.

### 1.3 검토한 방안

| 방안 | 내용 | 판단 |
|---|---|---|
| **A (채택)** | 대기마다 조건(`--until`, `--into`)을 저장하고 실제 Git 포함 관계로 판정 | 기존 재계획 흐름 유지. 실행기 밖의 병합도 감지 |
| B | `release_stages`에서 `committed` 제거 | 커밋 후 재계획 흐름이 깨지고 직접 부모 한계가 남음 |
| C | A + 병합 후 현황판 단계 자동 갱신 | 대기 판정에는 A로 충분해 범위만 넓어짐 |

### 1.4 수정

- 사용법: `board-set --task B --wait-for A --until merged --into sy-main`
- 판정: 선행 작업이 커밋 이후 단계이고, 그 HEAD가 `--into` branch에 실제로 포함됐을 때 풀린다.
  - 커밋 전 branch HEAD는 이미 `sy-main`에 포함된 상태라 포함 여부만 보면 바로 풀린다. 그래서 커밋 이후 단계일 때만 판정한다.
  - `board-set --stage merged`를 따로 실행하지 않아도 된다. 직접 부모가 아닌 branch도 지정할 수 있다.
- 기본값: 조건이 없으면 지금처럼 커밋에서 풀린다. 선행 작업이 취소되면 조건과 관계없이 풀린다.
- 거부하는 입력: `--into` 없는 `merged`, 없는 branch, `--wait-for` 없이 조건만 준 경우
- 대기 중 안내: "A(커밋됨)의 sy-main 병합을 기다리는 중입니다."
- 위치: `policy/guards/work_board.py`(`WAIT_UNTIL`, `wait_condition`, `released`), `policy/guards/git_operations.py`(`board-set --until/--into`)

## 2. 47MB 실행기 출력

### 2.1 원인

1. `review`가 검토 근거 전체를 출력했다. 근거에는 형제 branch와 과거 통합 이력의 전체 diff, 파일당 최대 80KB 미리보기, 참조 심볼 160개와 worktree당 최대 120KB 검색 결과, 전체 relation snapshot이 들어 있다. 이 근거는 이미 `reviews/<id>.json`에 저장되는데도 같은 내용을 그대로 출력했다.
2. `complete`·`execute`도 같은 근거와 전체 관계 그래프를 다시 출력했다.
3. 필요한 실행 명령은 JSON 전체 뒤에 나왔다. 보호 실행기에는 파이프를 붙일 수 없어 `jq`·`head`로 거를 수도 없었다. 그래서 매번 출력이 파일로 빠졌고, 그 파일을 다시 찾아 읽어야 했다.

### 2.2 검토한 방안

| 방안 | 내용 | 판단 |
|---|---|---|
| **A (채택)** | 기본 출력은 요약, 전체는 `show <ID> --detail`. 저장 근거는 유지 | digest·승인 검증에 영향 없음 |
| B | 기존 출력 유지 + `--summary` 옵션 | 기본 출력이 그대로라 낭비가 계속됨 |
| C | 근거 자체를 축소 | 의미 검토 근거가 약해지고 digest 체계가 바뀜 |

### 2.3 수정

- `review` 기본 출력: 보고 틀, 충돌 여부와 충돌 파일·메시지, 미처리 형제(`pending_siblings`), 참여 branch별 역할·diff 범위·commit 수·변경 파일·미커밋 파일(`participants`), 참조 후보 개수
- `complete`·`execute`·`show`: 근거는 요약, 관계 그래프는 개수, 작업 변경 diff는 파일 이름으로 줄였다. 실행 명령은 마지막 줄에 그대로 나온다.
- 전체 내용: `show <ID> --detail`. review ID도 받는다.
- 저장 기록, digest, fingerprint는 바꾸지 않았다.
- 위치: `policy/guards/integration_review.py`(`summary`, `pending_siblings`), `policy/guards/git_operations.py`(`brief`, `show --detail`)

## 3. 문서와 프롬프트

- `lib/agent_policy/injection.py`: orchest 프롬프트에 `--until merged --into`와 `show <ID> --detail` 사용법
- `orchestration.md`, `git-branch-strategy/SKILL.md`: 대기 조건과 요약 출력 설명

## 4. 회귀 테스트

| 테스트 | 고정하는 것 |
|---|---|
| `test_orchestration.py::test_wait_until_merged_into_a_named_branch_is_not_released_by_commit` | 커밋만으로는 병합 대기가 풀리지 않고, 지정 branch에 포함되면 풀림 |
| `test_relation_operations.py::test_review_complete_and_execute_print_a_summary_and_keep_full_evidence` | 요약 출력과 전체 근거 보존. 300KB 넘는 diff에서도 출력이 30KB 아래 |
| `test_relation_operations.py::test_relation_output_summarizes_the_graph` | 관계 그래프를 개수로 요약 |
| 기존 충돌 테스트 보강 | `conflict_files`와 충돌 메시지 |

수정 전 실패, 수정 후 통과를 확인했다. 예시 fixture의 review 출력은 약 3KB다.

## 5. 검증 결과와 남은 일

- 전체 486개 중 4개가 실패했고 `bin/agent-policy audit`도 실패했다. 원인은 이 변경이 아니라 admin-ui overlay 스킬이 `sy-main`에 없는 이미지 파일 4개를 가리킨 것이었다. 다음 작업([미등록 공용 자산 반영](shared-asset-registration-2026-11-19.md))에서 해소됐고, 그 뒤 전체 487개와 audit가 통과했다.
- 따로 발견하고 고치지 않은 것: `test_relation_operations.py`의 기존 테스트 `test_review_output_starts_with_a_report_template_for_complete`는 상태 파일을 테스트 환경 밖에서 읽는다. `{}`를 받아도 `assertNotIn`이 그냥 통과한다.
- `board`·`board-set` 출력은 이 커밋의 범위에 없었다. 이후 [B14](orchestration-repeated-improvements-2026-12-04.md)에서 줄였다.

## 6. 적용

실행 중인 소비자 세션은 시작할 때의 번들을 계속 쓴다. 새 inject 세션부터 적용된다.
