# 공용 Prettier 자동 포맷과 검증 전 포맷 게이트 (2026-09-28)

## 0. 요약

- 커밋: `f8f1c2f feat: 공용 Prettier 포맷 실행과 검증 게이트 추가` (21개 파일, +1197/-72)
- 작업일과 커밋일이 다르다.
  - 주 작업: 2026-09-15 20:54~22:11 Codex 중앙 세션(아래 "9/10 기록")
  - 보강 작업: 2026-09-18 Codex 중앙 세션 `01a0ae61`. 대화 기록 파일이 남아 있지 않다(8절).
  - 커밋: 2026-09-28 다른 Codex 중앙 세션(아래 "9/28 기록")이 미커밋 변경을 작업 단위로 나눠 커밋했다(9/28 기록 L659의 사용자 지시).
- 계기: 사용자 요청. 세션들이 쓴 코드의 줄바꿈·띄어쓰기가 읽기 어렵다는 문제였다.
- 사용자 결정
  - 2026-09-15 20:54 (9/10 기록 L3931): 
    > 그래서 어떤 페이지 작업이 마무리 되고 나면 .prettier를 자동으로 적용하는 걸 추가하고 싶어. 단, 본인이 .prettier를 확인해서 그거에 맞게 직접 수동으로 작업하는 게 아닌 지금 cursor 설정에 보면 저장 시 자동으로 .prettier 플러그인으로 검증하여 .prettier 설정에 맞게 자동 편집하는 기능을 사용하고 있거든. 이런 식으로 각 세션에서 어떤 트리거만 발동하면 알아서 해당 파일이 .prettier에 맞게 자동으로 코드가 편집되는 방식이 됐으면 좋겠어.
    >
    > 이게 가능한 지/복잡하진 않은 지 확인해봐.
  - 2026-09-15 20:59 (L3993): "이렇게 작업해봐" — 에이전트가 L3986에 제시한 흐름의 승인이다.
  - 2026-09-18 11:54~11:56 (`~/.codex/history.jsonl`, 세션 `01a0ae61`): 소비자 세션의 보고를 붙여 넣고 "진행". 보고 내용은 1절.
- 자료
  - 9/10 기록: `~/.codex/sessions/2026/09/10/rollout-2026-09-10T12-10-44-01a0894b-da80-7cc0-a2af-ff2148efa9d8.jsonl`
  - 9/28 기록: `~/.codex/sessions/2026/09/28/rollout-2026-09-28T10-17-36-01a0e596-bcba-7072-9759-8e18126f33ce.jsonl`
  - 소비자 기록: `logs/projects/admin-ui/claude/sessions/item-관리-UI/final-summary.md`
  - L은 JSONL의 0부터 센 줄 번호다. 시각은 KST다.
- 표시 규칙: 근거가 있는 내용은 출처를 적는다. 근거 없이 추측한 내용은 **[추측]** 으로 표시한다.
- 작성: 2026-12-11, 커밋 diff와 남은 기록으로 사후 작성

## 1. 목적과 발생한 문제

### 1.1 목적(9월 15일)

- 코드 작업이 끝나면 실제 Prettier가 프로젝트 설정대로 파일을 고치게 한다. 모델이 `.prettierrc`를 읽고 손으로 흉내 내지 않게 한다.
- 에이전트가 확인한 당시 상태(9/10 기록 L3961, L3986)
  - 두 소비자 프로젝트에 `.prettierrc`와 `.prettierignore`는 있다.
  - 프로젝트에 Prettier 패키지는 등록·설치돼 있지 않다.
  - Cursor 확장에 Prettier 3.7.4가 들어 있다. 이 엔진으로 두 프로젝트 설정의 샘플 TSX를 포맷했고, 다시 실행해도 결과가 같았다.
  - 하네스에는 파일 수정 후 훅이 있지만 8초 제한과 저장소 잠금을 함께 쓴다.

### 1.2 linked worktree에서 포맷할 수 없던 문제(9월 18일)

- 소비자 세션이 보고하고 사용자가 중앙 세션에 붙여 넣은 내용(`~/.codex/history.jsonl` 2026-09-18 11:54:27):
  > hook이 포맷 기록을 갱신하지 못하는 이유: 안내된 포맷 명령을 worktree 안에서 실행하면 PreToolUse hook이 "다른 저장소 대상"이라며 막습니다. 원본 checkout에서 실행하면 {"formatted": [], "ignored": []}로 끝나 worktree 파일을 기록하지 않습니다.
  >
  > 1. 중앙 정책 수정(권장): 포맷 명령을 linked worktree(/private/tmp/asan-metaverse-admin-ui-item-ui) 안에서 실행할 수 있게 허용하도록 중앙 정책 저장소에서 고칩니다.
- 같은 날 소비자 기록(`item-관리-UI/final-summary.md` 43·51행)
  - "`npm run lint`·`npm run build`는 format hook이 Logic이 수정한 `src/entities/items/index.ts`의 기록 불일치로 차단했다."
  - "커밋 전 format hook 기록을 맞추려고 `src/entities/items/index.ts`를 동일 내용으로 재기록함(내용 변경 없음, 사용자 \"무시하고 merge\" 지시 후)"
- 9월 15일부터 28일까지 이 기능은 중앙 작업 트리에만 있고 미커밋이었다. 그래도 새 inject 세션은 이를 사용했다. **[추측]** renderer가 커밋이 아니라 작업 트리의 파일로 bundle을 만들기 때문이다.

## 2. 이전 설계

- 포맷 기능이 없었다. 코드 형식은 세션의 수작업에 맡겨졌다.
- Stop hook은 로그 수집만 했다(`tests/test_injection.py`의 이전 이름 `test_all_host_stop_paths_are_nonblocking_log_collection_only`).

## 3. 검토한 방안과 선택

에이전트가 L3986(2026-09-15 20:58)에 제시하고 사용자가 L3993에서 승인했다.

| 방안 | 내용 | 판단(L3986) |
| --- | --- | --- |
| **작업 완료 트리거 + 검증 직전 (채택)** | 수정 후 훅은 대상 파일만 기록한다. 페이지·기능이 끝나면 트리거로 포맷하고, lint·test 직전에도 포맷한다 | "권장 트리거는 페이지·기능 작업이 끝난 뒤, lint·테스트를 실행하기 직전입니다." |
| 편집마다 즉시 포맷 | 쓰기 훅에서 바로 Prettier 실행 | "중간에 문법이 미완성이거나 포맷 때문에 후속 `Edit`의 검색 문자열이 달라지는 문제를 처리해야 합니다." |

같은 보고에서 함께 제시한 조건(L3986)

- 대상 제한: 이번 작업에서 수정한 파일만, `.prettierignore` 준수
- 변경 보호: 다른 세션이 수정한 파일을 오래된 내용으로 덮어쓰지 않기
- 실패 표시: 문법 오류·실행 실패를 포맷 완료로 처리하지 않기
- 버전 고정: Cursor와 같은 결과를 내도록 고정. 포맷터만 공용 설치해 worktree마다 `node_modules`를 설치하지 않기
- 한계: Prettier는 공백·줄바꿈만 정리한다. 함수 분리나 이름·로직 구조는 고치지 않는다. 두 프로젝트의 `printWidth: 160` 때문에 긴 줄은 남을 수 있다.

9월 18일 linked worktree 보강의 방안 비교는 소비자 세션이 제시한 "1. 중앙 정책 수정(권장)"만 남아 있다. 중앙 세션의 검토 기록은 없다.

## 4. 변경 내용

### 4.1 공용 엔진 설치

- `policy/common/contracts/prettier-package.json`, `prettier-package-lock.json`: Prettier 3.7.4와 배포 무결성 해시를 고정한다.
- `policy/common/contracts/runtime-policy.json`의 `formatting`: 엔진·버전과 대상 확장자(js·ts·tsx·css·json·html·vue·yaml 등 17개)
- `lib/agent_policy/formatter.py`의 `install()`, CLI `bin/agent-policy formatter-install`
  - 중앙 `state/tools/prettier/3.7.4/`에 한 번 설치한다. 소비자와 worktree의 `package.json`·`node_modules`는 건드리지 않는다.
  - `npm ci --ignore-scripts`로 설치 스크립트를 실행하지 않는다. 임시 폴더에 설치한 뒤 옮긴다. 이미 있으면 버전과 심볼릭 링크 여부를 확인한다.
  - 세션 실행 중에는 내려받지 않는다. 엔진이 없으면 설치가 필요하다고 보고한다.
- 9월 15일 설치는 샌드박스 네트워크 제한으로 먼저 실패했고, 실행 권한을 요청한 뒤 완료했다(L4082, L4121). 설치 크기는 약 8.3MB다(L4304).

### 4.2 포맷 실행기

- `policy/guards/prettier_runner.mjs`(Node): Prettier로 결과만 계산한다. 파일은 쓰지 않는다.
  - `.gitignore`·`.prettierignore`로 제외된 파일은 `ignored`
  - Prettier 설정 파일이 없거나 worktree 밖이면 실패
  - `.editorconfig`도 반영한다.
- `policy/guards/formatting.py`(Python): 기록·검사·반영을 맡는다.
  - `record_before`(PreTool): 대상 확장자 파일의 경로, 쓰기 전 해시, 작성자 token을 기록한다. `.git`·`.agent-policy`·`.codex`·`.claude`·`.opencode`·`node_modules`·`dist`·`build`는 제외한다.
  - `record_after`(PostTool): 성공한 쓰기는 `pending`, 결과를 알 수 없는데 내용이 바뀐 쓰기는 `unconfirmed`로 둔다. 실패하고 내용도 그대로면 작성자 기록을 되돌린다.
  - `pending_files`: 포맷이 필요한 파일. 이미 포맷했어도 내용이나 설정 해시가 바뀌면 다시 대상이 된다. 지워진 worktree, 지워진 파일, 다른 HEAD에서 끝난 기록은 대상에서 뺀다.
  - `apply`: 두 단계로 반영한다.
    1. events·Git 잠금 안에서 파일 내용과 설정 해시를 찍는다. 같은 worktree에 결과 미확인 쓰기가 있으면 멈춘다.
    2. 잠금 밖에서 Node로 계산한다(40초 제한).
    3. 다시 잠근 뒤 HEAD, 내용, 작성자 token, 설정, staged 여부를 다시 확인한다. 임시 파일에 쓰고 권한을 유지한 채 교체한다.
  - 여러 파일 중 하나라도 계산에 실패하면 아무 파일도 바꾸지 않는다.
  - stage된 파일, 심볼릭 링크, 2MB 초과 파일은 포맷하지 않는다.
  - `main`(직접 실행): `apply`·`check`. 이미 훅이 포맷을 마쳤으면 저장된 결과만 읽는다. 에이전트의 설명(L4389): 직접 실행이 중앙 상태에 쓰면 쓰기 권한이 더 필요해지므로, "실제 포맷은 기존 공통 훅에서 처리하고 명령은 결과를 확인하도록" 했다.
- `policy/guards/runtime_state.py`: 직접 실행이 상태 폴더를 만들지 않도록 `session_path(create=False)`, `bind_native_session(read_only=True)`를 더했다.
- `lib/agent_policy/core.py`: `.mjs` guard도 bundle에 렌더한다.

### 4.3 포맷이 실행되는 시점

- 명시 트리거: inject 프롬프트에 host별 `python3 -I <runtime>/formatting.py apply` 명령을 넣었다(`injection.py` `_injection_preamble`). PreTool이 이 명령을 알아보고 hook 안에서 포맷한다.
  - `cd <리터럴 경로> && python3 -I …/formatting.py apply` 형태를 받는다. 그 외 연결은 "포맷 실행은 리터럴 cd 경로 뒤에 &&로 공통 포맷 명령 하나만 연결하세요."로 거부한다.
  - 이 `cd` 형태는 9월 17일 테스트 기록에는 없다(`docs/operations/2026-09-17-api-pattern-unittest.log`의 `test_formatting` 19개에 `test_cd_trigger_*`가 없음). **[추측]** 1.2절의 linked worktree 문제를 고친 9월 18일 보강이다.
- 검증 직전: 런타임 계약의 `validation_commands`(lint·test·build)를 실행하기 전 PreTool이 포맷한다(`require_before_validation`).
- Git 직전: `shared_git.git_denial`이 `git add`·`commit`·`merge`·`rebase` 전에 포맷 미완료를 막는다. `merge`·`rebase`의 `--abort`·`--quit`은 막지 않는다. 9월 15일 테스트 중 이 복구 명령이 막히는 것을 재현해 고쳤다(L4655).
- 포맷이 필요하면 guard가 `FormattingRequired`를 던진다. `managed_policy_guard.main`이 잠금을 풀고 제한 시간을 50초로 늘려 `apply`한 뒤 다시 판정한다. 최대 3번 시도한다.
- 종료: 새 hook 모드 `format-stop`
  - Codex·Claude: 미완료 파일이 있으면 Stop을 한 번 막는다. `stop_hook_active`이면 메시지만 남기고 다시 막지 않는다.
  - OpenCode: `session.idle`에서 실행하고 실패하면 "Prettier 미완료" 알림을 띄운다.
  - 이 커밋의 Stop은 누락만 검사하고 포맷하지는 않는다(7절).
- 시간 제한: Claude·Codex의 PreToolUse hook 제한을 10초에서 60초로, OpenCode plugin의 pre-tool을 60초로 늘렸다. Stop의 `format-stop`은 15초다.
- 활성화: `ASAN_FORMATTER=prettier-v1`(공유 Git 접근 bundle). 그 밖은 `disabled`.

### 4.4 문서와 기타

- `README.md` "코드 자동 포맷" 절, `AGENT_POLICY.template.md` 7단계 "구현과 자동 포맷", `implementation-quality/SKILL.md` "코드 작업 후 자동 포맷 (필수)", `adapters/claude/CLAUDE.template.md`
- `adapters/opencode/files/.opencode/plugins/agent-policy.js`: diff의 대부분은 파일 전체가 Prettier 형식으로 바뀐 것이다(세미콜론·줄바꿈). 9월 15일에 이 파일과 `prettier_runner.mjs`에 `prettier --check`를 실행해 통과했다(L4755).
- 코드 변경 없는 commit·merge 요청에는 포맷 대상과 문서 의무를 새로 만들지 않는다(`29dcb08`의 예외와 연결).

## 5. 회귀 테스트

`tests/test_formatting.py`(21개). 임시 Git 저장소와 linked worktree에서 실제 렌더된 guard와 중앙에 설치된 Prettier 3.7.4를 쓴다.

| 묶음 | 테스트 | 고정하는 것 |
| --- | --- | --- |
| 대상 | `test_validation_trigger_formats_only_successfully_modified_files` | `npm run lint` 직전에 세션이 쓴 파일만 포맷한다 |
| | `test_codex_patch_move_and_delete_track_only_surviving_code` | apply_patch의 이동·삭제 뒤 남은 파일만 추적한다 |
| | `test_all_hosts_honor_ignore_and_format_again_after_an_edit` | 세 host가 ignore를 따르고, 다시 수정하면 다시 포맷한다 |
| | `test_configuration_change_invalidates_format_receipt` | 설정이 바뀌면 다시 포맷한다 |
| 트리거 | `test_explicit_trigger_uses_current_worktree_and_preserves_mode_and_index` | 명시 트리거가 현재 worktree만 처리하고 파일 권한과 index를 유지한다 |
| | `test_cd_trigger_formats_linked_worktree_and_updates_its_receipt_on_all_hosts` | `cd <worktree> && …apply`로 linked worktree를 포맷한다(1.2절) |
| | `test_cd_trigger_preserves_repository_session_and_shell_boundaries` | 다른 저장소·다른 세션·다른 shell 연결은 거부한다 |
| | `test_native_launcher_prompt_has_an_executable_formatter_trigger_for_each_host` | 세 host 프롬프트의 트리거가 실제로 실행된다 |
| 원본 보호 | `test_changed_file_is_not_overwritten_by_automatic_formatting` | 기록 뒤 바뀐 파일은 덮어쓰지 않는다 |
| | `test_syntax_error_preserves_all_files_and_keeps_pending_status` | 한 파일의 문법 오류로 모든 파일을 그대로 둔다 |
| | `test_staged_file_is_not_rewritten` | stage된 파일은 고치지 않는다 |
| | `test_another_session_write_with_same_bytes_prevents_adoption` | 같은 내용이라도 다른 세션이 쓴 파일은 가져오지 않는다 |
| | `test_concurrent_change_during_prettier_computation_is_preserved` | 계산 중 바뀐 내용을 보존한다 |
| | `test_symlink_replacement_is_not_followed` | 심볼릭 링크로 바뀐 파일을 따라가지 않는다 |
| 미확인 쓰기 | `test_unknown_write_is_not_formatted_as_success`, `test_failed_partial_write_is_not_formatted_as_success` | 결과를 알 수 없거나 실패한 쓰기를 포맷 완료로 보지 않는다 |
| | `test_recovered_unknown_write_can_be_finished_by_a_successful_edit` | 복구 뒤 정상 수정으로 마무리할 수 있다 |
| 세션 구속 방지 | `test_removed_worktree_does_not_block_session_stop` | 지운 worktree의 기록이 종료를 막지 않는다(L4304) |
| | `test_completed_format_receipt_does_not_bind_a_session_to_the_previous_branch` | 끝난 기록이 세션을 이전 branch에 묶지 않는다(L4683) |
| 기타 | `test_missing_formatter_does_not_download_or_silently_pass` | 엔진이 없으면 내려받지 않고 통과로 처리하지도 않는다 |
| | `test_no_code_commit_only_session_has_no_format_or_artifact_requirement` | 코드 변경 없는 commit 세션에 포맷·문서 요구가 없다 |

`tests/test_injection.py`: `test_all_host_stop_paths_check_formatting_without_documentation_gate`로 이름을 바꿨다. 세 host의 Stop/idle에 `format-stop`이 있고 `documentation-stop`이 없음을 고정한다.

## 6. 검증 결과

- 9월 15일(9/10 기록)
  - 세 host 모두 새 inject 세션의 포맷 명령으로 실제 파일이 정리됐다(L4245).
  - 중앙 상태 폴더를 읽기 전용으로 둔 테스트에서도 세 host의 포맷 명령이 끝났다(L4424).
  - 테스트 중 재현해 고친 것: 지운 worktree·복구된 편집 기록이 후속 작업을 막음(L4304), 포맷 미완료가 `merge`·`rebase --abort/--quit`을 막음(L4655).
  - 최종: 전체 343개 통과(1,512초), `test_formatting` 19개 통과, audit 통과(L4758, L4763, 22:11).
- 9월 18일 보강: 검증 기록을 찾지 못했다.
- 커밋 시점(9/28 기록 L826): 커밋 단계마다 CLI 실행, audit, 테스트 import(이 단계 346개)만 확인했다.

## 7. 이후 변경

- `b7c9d3a`(2026-09-30 "fix: 미확인 쓰기 포맷 복구와 종료 시 자동 포맷 보강"): Stop/idle이 누락 검사만 하지 않고 실제로 포맷한다. `docs/policy-execution-review-2026-09-29.md` 190행: "기존 Stop은 포맷 필요 여부만 검사했다."
- `5cfad5e`(2026-10-06 "fix: Claude 실행 전 쓰기 거절의 예약 복구"), `e9f9757`(2026-10-06 "fix: 프로젝트별 Codex 내장 세션 재개 복구")
- `95723a1`(2026-10-12 "fix: 충돌 병합 중에는 포맷을 병합 commit 뒤로 미룬다"): 충돌 병합 중 stage된 파일 때문에 검증·commit·Stop이 모두 막힌 교착. `docs/merge-format-deadlock-2026-10-12.md`
- `2bd24bf`(2026-10-22 "fix: 제한 시간을 넘긴 실행 후 검사가 남긴 쓰기 예약을 막고 해소한다"): `docs/write-reservation-timeout-2026-10-22.md`
- `9f58e3c`(2026-10-26 "fix: Stop 자동 포맷이 막은 쓰기 예약을 보여 주고 다른 worktree 포맷은 계속한다"): `docs/stop-format-blocking-reservation-2026-10-26.md`
- `d149601`(2026-10-29 "fix: 대화 기록이 없는 에이전트의 쓰기 예약을 진단 기록과 함께 자동 해소한다"): `docs/agent-without-transcript-reservation-2026-10-27.md`
- 현재 상태(2026-12-11 확인)
  - 공용 설치, 기록·검사·두 단계 반영, 검증 직전과 Git 직전 게이트, `cd` 트리거는 유지된다.
  - Prettier 버전은 여전히 3.7.4다. `prettier_runner.mjs`는 이 커밋 뒤로 바뀌지 않았다.
  - Stop은 이 커밋과 달리 실제 포맷을 시도한다(`b7c9d3a`).

## 8. 확인하지 못한 것

- 중앙 저장소의 이 작업 세션 산출물. `.codex/logs/sessions/`·`.claude/logs/sessions/`에는 2026-09-03·09-07·09-17(API 패턴) 세션과 오케스트레이션 현황판 기록만 있고 이 작업의 기록은 없다.
- 9월 18일 세션 `01a0ae61`의 대화 기록. `~/.codex/sessions/2026/09/17/`와 `09/22/` 폴더가 비어 있다. 그래서 `cd` 트리거의 설계 검토, 수정 전 실패, 검증 결과를 확인하지 못했다. 이 세션이 `cd` 트리거를 넣었다는 것도 추측이다.
- 9월 15일과 18일 사이에 이 기능을 쓴 소비자 세션의 전체 목록과 다른 차단 사례
- 커밋 `f8f1c2f`의 트리 그대로의 전체 테스트 결과
- 대상 확장자 17개, 2MB 한도, 40·50·60초 제한을 정한 근거
