---
name: policy-git-branch-strategy
description: 세션과 독립된 브랜치 관계, 직접 부모 통합 순서와 사용자 Git 승인·안전한 로컬 정리를 관리한다.
---

# Git 운영

기준 branch는 `{{BASE_BRANCH}}`다. 모든 host·role·session은 같은 프로젝트의 모든 branch와 linked worktree에서 사용자 요청을 이어갈 수 있다. 브랜치 소유자, 허용 파일 목록, Git integrator, 독점 claim, CLOSED 접근 조건은 없다. 역할은 구현 책임이며 Git 실행 권한이 아니다.

다른 프로젝트의 명령 실행은 승인 전에 차단한다. 같은 Git common directory를 공유하는 linked worktree만 같은 프로젝트다. 다른 host의 설정·세션 로그와 다른 세션 산출물은 읽기 전용이다. 기존에 commit된 로그는 승인된 branch 전환·병합으로 그대로 전달할 수 있다. 다른 작업의 변경을 임의로 stage·commit·stash·복원하지 않는다.

기존 변경의 commit·merge만 맡은 요청은 새 세션에서도 `documentation`의 산출물 예외를 적용한다. 계획·최종 요약·handoff·portfolio를 새로 작성하지 않고 Git 작업과 결과 보고만 수행한다. 필요한 변경 검토·검증·승인은 수행하며, 같은 작업에서 구현을 변경했다면 그 작업의 산출물에 Git 결과를 함께 기록한다.

## 조회·승인·실행

조회형 status/diff/log/branch/config/worktree list와 일반 lint·test·build에는 Git 승인이 필요 없다. 파일 출력 옵션이나 해석할 수 없는 Git 명령은 조회로 간주하지 않는다. `.git` 직접 편집, 다른 저장소·Git alias·모호한 실행 경로로 우회하지 않는다.

Git 변경은 **현재 bundle의 `runtime/git_operations.py`**를 `python3 -I`로 호출한다. 일반 Git 변경을 도구에 요청하면 guard가 동일 명령의 보호 실행 명령을 제시한다. 제시된 `execute <id>`를 같은 workdir에서 호출한다. 실행 직전에 대상과 변경을 다시 확인하고 Git 명령이 실행되는 동안만 lock을 유지한다. native Git lock 제거·force 삭제는 하지 않는다.

사용자에게 실제 repository·workdir·명령·source/target HEAD·선택한 변경·영향을 보고한다. Claude는 `execute`의 native 권한 요청, Codex·OpenCode는 대기 중인 작업에 대한 **`명령 실행 승인`**을 사용한다. `Proceed`·`진행` 같은 구현 승인 문구로 별개의 Git 작업을 승인하지 않는다. 승인된 같은 작업 묶음은 다시 질문하지 않는다. 관련 HEAD·index·검토 변경·새 자식이 바뀌면 재검토한다. 무관한 세션 로그 갱신은 재승인 사유가 아니다.

명령 승인 요청·응답 기록과 승인 후 실행 예약에는 시간에 따른 유효 기간을 두지 않는다. 답변이나 실행이 늦어졌다는 이유로 같은 승인을 다시 요구하지 않는다. 승인은 보고한 동일 작업의 1회 실행 범위이며, 실제 실행 전 명령·위치·대상·변경 내용과 현재 실행 주체를 확인한다.

일반 Git operation이 `prepared` 상태로 막혔고 실제 Git 결과가 없으면 원인을 해결한 뒤 같은 `execute <id>`를 재시도한다. runtime이 실제 runner 진입에서 기록한 host·native session·assignment·fingerprint·철회 세대를 대조해 동일 승인으로 호출 예약을 다시 발급한다. 승인 요청만 남은 ticket이나 주체 정보가 없는 과거 authorized 기록은 재개 근거가 아니다. `명령 실행 승인 취소` 또는 `Git 승인 취소`는 이 세션의 저장 동의와 미사용 ticket을 무효화한다. `executing` 이후의 부분·미확인 결과는 `show`로 먼저 확인하며 전체 명령을 반복하지 않는다. completion의 중단 복구는 기존 `recover` 절차를 따른다. 이 자동 재예약 범위는 일반 Git이며 관계 변경·완료 병합의 재실행으로 확대하지 않는다.

`git add -- <경로> && git commit -m <메시지>`는 하나의 작업으로 준비할 수 있다. 보호 실행기는 셸을 평가하지 않고 확인한 Git argv와 cwd를 순서대로 실행한다. `cd`, `git -C`, `env -C`의 실제 경로를 검사하며 동적 wrapper·파이프·해석하지 못한 변경 명령은 명시적인 형태로 풀어 쓴다.

## 관계와 작업 공간

새 worktree를 생성하거나 이전할 때 [저장 위치와 보존 규칙](references/worktree-storage.md)을 읽는다. 새 작업 폴더는 프로젝트 설정의 `{{WORKTREE_ROOT}}` 바로 아래에 두며 임시 디렉토리를 사용하지 않는다.

관계 기록은 Git common directory를 기준으로 중앙 runtime state의 `branch-relations/v1/graph.json`에 둔다. UUID, 현재 이름, 직접 부모 UUID, fork commit, 목적, 관계 변경 이력을 기록한다. assignment와 소유 파일 목록을 추가하지 않는다. 완료·검증·정리는 `operations/`, 검토 근거는 `reviews/`, 필요한 파일은 `archives/`에 보존한다. 병합 commit과 fork는 `refs/asan-policy/integrations/`로 보존한다.

관계 명령은 먼저 작업을 준비하고 같은 `execute` 승인 경로를 사용한다.

- `relation --action register --name <branch> --parent <parent> --fork <전체 commit> --purpose <목적>`: 사용자와 확인한 기존 관계 등록. sy-main 등록은 parent를 생략한다. 이름·upstream·오래된 V3 assignment로 부모를 추측하지 않는다.
- `relation --action create ... [--worktree <새 linked 경로>]`: 승인한 부모의 현재 commit에서 별도 작업 공간 생성. 경로를 생략하면 프로젝트 저장 폴더와 branch 이름으로 계산해 승인 전에 표시한다. 기능은 sy-main에서, 독립 하위 작업은 기능 branch에서 분기한다. 새 요청마다 생성하지 않는다.
- `relation --action rename --name <기존> --new-name <새 이름>`: UUID를 유지한 이름 변경.
- `relation --action reparent --name <자식> --parent <새 부모> --fork <commit>`: 승인한 부모 변경. 순환은 차단한다.
- `relation --action cancel --name <branch>`: commit·미커밋 변경을 보존하고 의존성에서 제외한다. branch/worktree와 접근 권한은 유지한다. 이후 변경이 추가되면 다시 미처리 작업이 된다.
- `relation --action retire --name <branch>`: 완료·취소된 branch의 외부 삭제를 확인하고 이름을 퇴역 처리한다. 이후 같은 이름은 새 UUID로 등록한다.
- `graph`: UUID와 직접 부모를 조회한다. 필요하면 이 데이터로 관계도를 보여준다.

부모를 모르는 기존 branch도 세션 시작·조회·일반 수정·commit은 가능하다. 완료에 필요한 관계만 확인해 등록한다. 외부에서 이름·ref를 바꾸거나 reflog를 정리해 식별이 불명확해지면 완료·정리 시 명시적으로 재확인한다. 다른 계열 접근을 차단하는 근거로 쓰지 않는다.

외부 삭제 후 관계 기록이 남았다는 보고는 `git branch --list`, `git worktree list --porcelain`, `graph`를 함께 대조한다. 이미 `deleted: true`이면 다시 퇴역하지 않는다. ref가 없고 완료·취소 근거와 미처리 자식 부재가 확인된 활성 기록만 `relation --action retire`로 준비·승인·실행한다. 완료 근거가 없거나 같은 이름이 재생성됐다면 기존 UUID를 새 작업에 덮어씌우지 않고 실제 차이와 재조정 필요를 보고한다. 중앙 state JSON을 직접 편집하지 않는다.

병렬 구현은 별도 linked worktree를 사용한다. branch만 다르고 worktree가 같으면 파일과 index는 격리되지 않는다. 세션은 workdir로 이동할 수 있다. sy-main의 직접 자식 아래를 한 기능 계열로 보며, 다른 계열로 이동하면 적절한 작업 위치와 별도 세션 선택지를 한 번 안내한다. 새 세션이나 소유권 인계는 의무가 아니다.

## 완료 검토와 통합

완료는 자식에서 **직접 부모**로 수행한다. 미처리 자식이 있으면 부모 완료를 차단한다. HEAD가 같거나 부모에 포함됐다는 사실만으로 작업을 완료 처리하지 않는다. 명시적인 완료 요청, 최종 commit, 미커밋 작업, 하위 작업을 함께 확인한다. 형제 계열의 진행 중인 작업은 그 자체로 차단하지 않는다.

1. `review --source <자식> --target <직접 부모> --strategy ff-only|merge --verify-command "{{LINT_COMMAND}}" --verify-command "{{BUILD_COMMAND}}" [--cleanup]`으로 근거를 수집한다.
   출력은 요약이다. `report_template`, 텍스트 충돌 여부와 충돌 파일(`text_preview`), 미처리 형제(`pending_siblings`), 참여 branch별 diff 범위·변경 파일·미커밋 파일(`participants`)을 보여 준다. 전체 근거는 runtime의 `reviews/`에 저장되며 `show <review ID> --detail`로 볼 수 있다. `complete`·`execute`·`show`도 요약을 출력하고, 실행 기록 전체는 `show <ID> --detail`로 본다.
2. 같은 직접 부모의 형제, 삭제된 형제 이력, 형제의 하위 작업, 분기 이후 부모 변경, staged·unstaged·untracked 근거를 읽는다. 요약의 diff 범위와 파일로 필요한 부분을 `git diff <범위> -- <파일>`로 읽는다. diff 함수 문맥과 문자열 참조 후보를 활용해 함수·타입·props·호출부·상태·API 계약의 영향을 **에이전트가** 검토한다. 자동 수집은 의미적 호환성 판정이 아니다.
3. 검토 JSON 객체에 `evidence_digest`, `comparisons`, `text_conflicts`, `contract_risks`, `validation`, `unknowns`, `recommendation`을 작성한다. 각 값은 비어 있지 않은 문자열이며 목록·객체는 받지 않으므로 여러 항목은 한 문자열에 이어 쓴다. `review` 출력 맨 앞의 `report_template`에 `evidence_digest`를 채운 틀과 `complete` 명령이 있다. 틀의 설명(`<…>`)을 실제 내용으로 모두 바꾼다. 바꾸지 않은 항목은 거부된다. 예: `{"evidence_digest": "<review 출력 값>", "comparisons": "K(abc1234, clean)와 A(def5678, clean), 형제 L(1234abc) 비교", "text_conflicts": "merge-tree 결과 충돌 없음", "contract_risks": "Button props 변경 없음, 공용 hook 호출부 2곳 확인", "validation": "lint 통과, build 통과", "unknowns": "병합 결과의 화면 확인은 미실행", "recommendation": "L → A 병합 뒤 K → A"}` 비교 commit·dirty 상태, 실제 검증·미확인 범위, 권장 병합 순서를 구체적으로 쓴다. 위험 자체는 자동 차단하지 않는다. 미확인을 “충돌 없음”으로 쓰지 않는다.
4. `complete --review <id> --report-json <JSON 객체>`로 준비한다. JSON은 shell 치환 없이 하나의 인자로 안전하게 인용해 전달한다. 기존 프로젝트 내 보고 파일을 사용할 때는 대신 `--report <보고 경로>`를 지정할 수 있다. 검토 내용은 runtime 작업 기록에 보존되므로 commit·merge만 수행하는 요청에는 보고 파일을 만들지 않는다. 형제 검토와 `execute <id>` 승인을 하나의 보고로 묶는다. `--cleanup`은 검증 후 해당 source 로컬 branch·linked worktree 정리까지 승인에 포함한다. 원격 삭제는 포함하지 않는다.
5. 실행기는 승인한 source·target·관계·검토를 다시 확인하고 병합 → 결과 확인 → 승인한 검증 → 로그 보존 → 안전한 정리를 수행한다.

ff-only가 불가능한 분기는 Git 텍스트 충돌과 다르다. 형제를 먼저 병합하면 다른 파일만 바꿔도 이후 ff-only가 실패할 수 있다. 실패 후 임의로 전략을 바꾸지 않고 merge 전략의 새 검토·승인을 받는다. squash·rebase·cherry-pick·직접 ref 갱신은 초기 자동 완료 경로가 아니다. 이 경로를 완료 관계 우회에 사용하지 않는다. 일반 merge·fetch/pull/refspec 경로도 같은 검사를 적용한다.

부모를 자식으로 가져오는 직접 부모 동기화는 일반 Git 작업으로 승인하며 완료·삭제를 기록하지 않는다. 실제 미해결 Git 충돌은 통합 성공으로 기록하지 않는다.

`{{BASE_BRANCH}}`를 현재 작업에 동기화하기 **전에**, 현재 HEAD에 없는 기준 branch의 commit 목록과 diff를 조사한다. 변경 파일의 겹침뿐 아니라 사용 중인 공용 타입·API/DTO·controller 계약·호출부·의존성·빌드·테스트 설정을 비교하고, **가져오지 않았을 때 현재 작업에 생기는 영향**을 보고한다. 관련 commit·근거 경로·영향·미확인 범위를 현재 계획의 진행 기록 또는 Git 검토 보고에 남긴다. 영향이 없으면 merge를 준비·요청·실행하지 않는다. 영향이 있으면 필요한 변경과 병합 순서를 설명하고 기존 Git 승인 절차를 따른다. 판단이 불가능하면 미확인을 보고하고 사용자가 조사 지속·보류를 선택하게 한다. 파일명 겹침만으로 관련성을 확정하지 않는다. 이 의미 분석은 에이전트 검토 의무이며 hook이 자동으로 증명하지 않는다.

## 실패·정리·복구

사용자가 병합을 승인했어도 실행기가 해제하지 않는 조건으로 차단되면, 실제 오류와 해당 검사 기준, 기대값·현재값, 병합 명령의 실행 여부, 남아 있는 변경·완료 결과, 필요한 다음 조치를 사용자에게 보고한다. 직접 부모 불일치·미처리 자식·승인 대상 변경·미커밋 변경·미해결 충돌·결과 미확인 쓰기 등 실제 차단 원인을 구분하고, 같은 승인을 반복해서 받으면 해결되는 문제로 설명하지 않는다. 병합 뒤 검증·보존·정리만 실패했다면 이미 병합된 사실과 실패한 단계를 명시한다.

예를 들어 검토 이후 부모 HEAD가 바뀌었다면 이전/현재 SHA, 추가 commit과 관련 파일, 기존 보고에서 다시 검토할 계약·검증 항목을 제시한다. 사용자가 새 상태로 재검토·관련 작업 정리 후 재개·병합 보류 중 실제 가능한 조치를 선택하게 한다. 중앙 assignment·실행 예약 오류 또는 host sandbox 문제는 코드 충돌과 구분해 중앙 복구가 필요한 이유를 설명한다. 확인하지 않은 diff를 추정하거나 검사 자체를 생략하는 선택지는 제시하지 않는다.

기본 worktree와 현재 실행 위치·세션 시작 위치는 자동 삭제하지 않는다. 완료에 포함한 정리는 승인한 검증 성공을 요구한다. 이미 병합된 source의 별도 정리는 아래 사후 정리 경로를 사용한다. 로그가 dirty라면 임의로 commit·복원하거나 직접 force 삭제하지 않는다.

`.env.local` 등 ignored 로컬 파일도 확인하며 미보존 파일이 있으면 정리를 보류한다. 재설치·빌드로 생성하는 프로젝트 루트의 `node_modules/`와 `dist/`만 완료 승인 보고의 재생성 가능한 산출물 정리 범위에 명시한다. 이 범위를 다른 파일이나 디렉터리로 자동 확대하지 않는다.

검증·로그 보존·정리 실패 시 병합은 되돌리지 않는다. `show <id>`로 사실과 이유를 보고하고 안전한 같은 프로젝트 workdir에서 `recover <id>`로 **같은 승인 작업**의 결과를 대조·검증·정리한다. Git 병합은 반복하지 않으며 다른 source commit이나 worktree를 선택하지 않는다. 일반 Git/관계 명령의 중단은 기록·실제 refs/index를 비교한 뒤 다음 조치를 새로 준비한다.

### 이미 병합된 branch·worktree의 사후 정리

병합 승인과 삭제 승인은 범위를 구분한다. 완료 당시 `--cleanup`을 선택하지 않았거나, 로그·ignored 설정 보존 때문에 정리를 보류했거나, 중앙 완료 절차 밖에서 병합한 경우에는 **병합을 다시 준비하지 않는다.** 현재 bundle의 `git_operations.py cleanup --source <자식> --target <직접 부모>`로 정리 계획을 만들고 출력된 `execute <id>`를 승인받는다. source 밖의 안전한 workdir에서 준비·실행한다. 기존 완료의 `recover`를 반복해서 사후 정리 승인을 대체하지 않는다.

- 직접 부모 관계, source 최종 commit의 부모 포함, 추가 source 변경·미처리 자식·결과 미확인 쓰기 부재를 검사한다. 같은 commit이란 이유만으로 부모 관계를 추정하지 않는다.
- 승인 보고에 source/부모 SHA, 정확한 삭제 경로, 보존 파일 목록, 재생성 제외 폴더, 앱 검증 상태를 표시한다. 중앙 검증 기록이 없어도 부모 포함·파일 보존 확인을 근거로 정리를 승인할 수 있다. 앱 검증은 `unknown`(미확인), 기존 실패는 `failed`로 별도 표시하며 정리를 검증 성공으로 기록하지 않는다. 과거 통과 기록은 해당 검증 commit의 기록이다.
- 부모의 staged·unstaged·untracked 변경은 사후 정리를 막지 않는다. 부모 checkout·index·작업 파일을 수정하거나 stash하지 않고 병합·앱 검증도 재실행하지 않는다. 실제 병합 전의 미커밋 차단은 유지한다. 이때 실제 경로·파일과 실행 여부를 보고하고, 다른 작업의 stash·복원 등은 사용자가 구체적으로 승인한 범위에서만 한다.
- `.env`, MSW 로컬 설정, 모든 host의 세션 로그와 그 외 ignored 일반 파일을 중앙 state의 `branch-relations/v1/cleanup-archives/<operation-id>/`에 SHA-256·원래 mode와 함께 보존한다. 디렉터리는 0700, 파일 내용 객체는 0600이다. 설정 내용을 승인 출력·Git 추적 로그에 노출하지 않는다. 세션 로그는 기존 중앙 수집기로도 복사하며 중앙 로그를 삭제·stage·commit하지 않는다.
- 추적된 소스는 source commit 보존 ref로 유지한다. 재생성 제외는 보고한 루트 `node_modules/`, `dist/`에만 적용한다. 그 밖의 파일을 임의로 버리지 않는다. symlink·중첩 저장소·submodule·숨겨진 index 변경 표시·진행 중 Git 상태나 native lock·잠긴/기본/현재 worktree·미확인 쓰기·보존 실패는 정리를 차단한다.
- 승인한 파일 해시와 현재 상태를 보존 전후 대조한 뒤, 보호 실행기 내부에서만 정확한 source 경로의 `worktree remove --force`와 보존된 source의 branch 삭제를 수행한다. 이는 검증된 보존 자료와 commit ref가 있는 정리에 한정한 예외다. raw 삭제, native lock 제거, 보호 조건 우회는 허용하지 않는다.
- worktree·branch 삭제 직전 의도를 기록하고 실제 결과를 확인한다. 중단되면 `show <id>`로 단계·백업 위치를 보고한 뒤 `recover <id>`로 남은 단계만 이어간다. 같은 주체의 철회되지 않은 승인과 백업 무결성을 재확인한다. 다른 세션은 이전 실행 권한을 자동 상속하지 않는다. 대상·관계·파일 변경이나 다른 주체의 재개는 차이를 검토하고, source가 남아 있으면 새 정리 승인을 준비한다. 이미 삭제되고 관계만 남은 중단은 중앙에서 실제 결과·보존 근거를 대조해 조정한다. 삭제 뒤 이름이 재생성됐거나 경로가 남아 있으면 자동으로 완료 처리하지 않는다.

CLOSED를 요구하지 않는다. 통합·검증 실패 기록은 다음 형제 검토에 포함하며, 정리 보류가 다른 작업 시작이나 세션 이동을 막지 않는다. 결과 미확인 도구 쓰기는 해당 위치의 일반 Git 변경·병합·포맷·정리를 차단할 수 있다. 쓰기 예약은 도구 호출의 결과 확인용 기록이며 worktree의 소스 편집을 세션 하나에 독점시키는 잠금이 아니다. 같은 worktree의 동시 편집이 자동 차단된다고 가정하지 않는다.

미확인 쓰기·중단된 검증은 호스트 실행 기록과 실제 프로세스를 확인한다. 실행이 종료됐음을 확인한 뒤 `write-recovery --id <도구 기록 ID> --reason <종료 확인 근거>`를 준비하고 같은 Git 승인 경로로 기록을 해소한다. 시간 경과만으로 종료로 간주하거나 native Git lock을 제거하지 않는다. 이 복구는 파일을 복원·삭제하지 않는다.

기록 ID를 모르면 같은 bundle의 `git_operations.py writes`를 해당 worktree에서 실행해 ID·host·session·call을 조회한다. 중앙에서는 `bin/agent-policy writes --project <project> --assignment <id>`로 대상 경로까지 확인한다. Claude의 실행 전 안전 검사 거절은 `PermissionDenied`에서 실패한 호출의 예약만 해제한다. 후속 정상 쓰기나 포맷 성공으로 바꾸지 않는다. 구형 세션에 남은 classifier 거절은 중앙의 같은 `writes` 명령에 `--reconcile-denied`를 붙여 원본 native 대화의 session·call·거절 종류·원래 호출·대상 경로가 일치할 때만 정리한다. 일반 실패·진행 중·근거 없는 결과는 기존 명시적 복구 대상이다. lint·build 통과나 파일 존재는 호출 종료 근거가 아니다.

## 기존 bundle과 적용

V3 소유권·완료 workflow를 재활성화하지 않는다. 기존 bundle을 resume하면 원래 정책이 유지된다. 현재 bundle과 중앙 정책의 차이를 확인한 뒤 기존 작업을 handoff하고 새 inject assignment로 적용한다. 소비자 설정·정책 사본을 직접 수정하지 않는다. 중앙 로그를 자동 삭제하거나 stage·commit하지 않는다.

외부 터미널·원격 작업은 하네스의 실행 lock에 참여하지 않는다. 전후 refs·dirty·충돌 검사로 변경을 발견할 수 있지만 외부 동시 실행까지 통제한다고 주장하지 않는다.
