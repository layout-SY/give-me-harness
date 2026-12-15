---
name: reference-custom-hooks
description: 재사용 가능한 대상 훅을 탐색하고 분리 전에 공용 또는 기능 소유권을 결정합니다.
---


# 커스텀 훅 참고 자료

훅을 생성하기 전에 대상 프로젝트의 기존 훅을 조사합니다. 상태/효과 소유권, 입출력 계약, 취소 동작과 사용처를 기록합니다.

아래 자산은 대상 프로젝트에서 실제 경로와 사용처가 확인될 때만 재사용 후보로 취급합니다.

| 자산 | 경로 | 계약 |
| --- | --- | --- |
| `useApi` | `{{PATH:common:shared.lib.hooks.use-api}}` | `ApiResult` 또는 Promise API를 실행하고 로딩 상태를 노출하며 오래된 결과를 무시합니다. 요청한 경우 사용자에게 표시할 오류 처리를 Dialog에 위임합니다. |
| `useFetchAdapter` | `{{PATH:user-ui:shared.ui.table.hooks.useFetchAdapter}}` | `debounce`/`throttle`을 지원하며 페이지네이션 API 결과를 공용 Table 계약에 연결합니다. |
| 타입이 지정된 게시/구독 | `{{PATH:common:shared.lib.pub-sub.dir}}` | 분리된 오버레이 실행을 위한 타입 기반 게시/구독 구조이며 정리 과정에서 항상 구독을 해제합니다. |

`{{PATH:user-ui:features.meeting.hook.dir}}` 아래의 미팅 RTC 훅이 존재하면 기능 내부 생명주기를 소유하는지 확인하며, 확인된 경우 공용 훅으로 승격하지 않습니다.

같은 폴더의 하위 디렉터리에는 이 프로젝트 overlay의 훅별 참고 문서가 함께 있으므로 그 목록도 확인합니다. user-ui에는 `use-me-query`(로그인 사용자 `GET /me` 조회 `useMeQuery`와 응답 계약 `meSchema`·`MeDto`)와 `use-auth`(인증 세션 `authSession`과 로그인·토큰 보유·로그아웃 hook)가 있습니다. admin-ui의 `use-auth`는 이름만 같고 내용이 다릅니다.

## 프로젝트별 확인 (2026-11-10)

위 표의 자산이 프로젝트마다 있는지는 다음과 같습니다. 이 목록 밖의 프로젝트나 이후 변경은 실제 검색으로 다시 확인합니다.

- user-ui `sy-main` `ce0f151`: `useApi`, `useFetchAdapter`, 게시/구독이 모두 있습니다. 미팅 RTC 훅(`{{PATH:user-ui:features.meeting.hook.dir}}`, `agora/` 포함)도 있습니다.
- admin-ui `sy-main` `c30f265`: `useApi`와 게시/구독은 있습니다. `useFetchAdapter`는 `cd08d5e`에서 삭제되어 없으므로 admin-ui 재사용 후보로 쓰지 않습니다. `{{PATH:user-ui:features.meeting.dir}}`은 `d641bef`에서 제거되어 미팅 RTC 훅 확인은 해당하지 않습니다.

admin-ui에서만 확인한 공용 훅입니다. user-ui에도 `{{PATH:common:shared.ui.dialog.hook}}`가 있지만 계약은 대조하지 않았으므로 아래 계약을 user-ui에 적용하지 않습니다. user-ui의 `useDialog` 계약(`alert`·`confirm`, `result` 없음)은 user-ui의 `reference/components` 아래 dialog 문서(`component-dialog`, 2026-12-14 `sy-main` `7189328` 확인)를 봅니다.

| 자산 | 경로 | 계약 |
| --- | --- | --- |
| `useDialog`(admin-ui) | `{{PATH:common:shared.ui.dialog.hook}}`, 공개 import `~/shared/ui/dialog` | `alert({ header?, content, callback? })`, `confirm({ header?, content }) => Promise<boolean>`, `result({ status: "success" \| "failure", message, code?, callback? })`를 돌려줍니다. 상태는 zustand store(`dialog.store.ts`) 하나에 있고 `{{PATH:admin-ui:app.App}}`의 `<Dialog />` 한 곳이 렌더합니다. `result`는 ALERT 유형으로 열리며 제목은 "성공" 또는 "실패 (code)"입니다. HeroUI가 아닌 네이티브 `<dialog>`입니다. `result`는 2026-10-29 `c554c6e`에서 추가됐습니다. |
| `useListSelection`(admin-ui) | `{{PATH:admin-ui:shared.lib.hooks.use-list-selection}}` | `{ items, getId, canSelect? }`로 목록 다중 선택을 관리합니다. 고른 항목은 쪽 이동·재조회 뒤에도 고른 순서대로 누적되고, 토글·전체 토글은 지금 `items`만 바꿉니다. `canSelect`는 새 선택만 막습니다. 비우는 시점(`reset()`)과 차단 조건은 소비자가 정합니다. 공용 Table에는 `toTableSelection`(`{{PATH:admin-ui:shared.ui.table.utils.toTableSelection}}`)으로 연결합니다. 사용처는 EC 상품·주문·관리자 문의 목록, 아이템 목록 일괄 상태 변경, 이벤트 아이템 검색 팝업입니다. 2026-11-19 `sy-main` `4ee1c23`에서 확인했습니다. |
| `useEventBasicFields`·`useEventInfo`(admin-ui) | `{{PATH:admin-ui:widgets.event-admin.hook.use-event-basic-fields}}`, `{{PATH:admin-ui:widgets.event-admin.hook.use-event-info}}` | 출석·룰렛 이벤트 기본 정보(ID·코드·진행 기간·활성)의 입력 draft·검증·상세 저장입니다. 선택 인자 `periodLimit`(`EventPeriodLimit`)으로 도메인별 진행 기간 상한을 걸고, 상세에서 저장값과 같은 초과 기간은 오류 대신 `periodHint` 안내로 둡니다. 계약은 admin-ui overlay 문서 `hook-event-basic-fields`를 봅니다. 2026-12-15 `sy-main` `30bb23a`에서 확인했습니다. |

후보의 실제 경로와 사용처를 확인하고 다음을 추가로 기록합니다.

- 상태와 effect의 소유권
- 입력·출력 및 오류 계약
- 요청 취소와 오래된 결과 처리
- 구독 해제와 자원 정리 방식
- 공용 또는 기능 소유권으로 분류한 근거

특정 훅이나 기능 경로가 모든 소비자 프로젝트에 존재한다고 단정하지 않습니다. 실제 검색으로 확인한 자산만 재사용합니다.

공용 자산을 추가·수정·삭제하면 변경 범위가 작아도 이 카탈로그의 문서를 갱신한다. 소비자 세션은 `unknown/shared-asset-skills/<asset>/SKILL.md`에 초안을 쓰고 중앙 등록·갱신을 인계한다. 절차는 `policy/ui-library`의 "공용 자산 변경과 스킬 문서화"를 따른다.
