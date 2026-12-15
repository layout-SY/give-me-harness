---
name: hook-event-admin
description: {{PROJECT_NAME}}의 이벤트 관리 widget hook useEventInfo·useEventConfigs(src/widgets/event-admin/hook)의 저장 요청과 성공 결과 팝업 계약, useEventConfigs의 텍스트 설정 저장·설정 이미지 교체 사용 및 수정 가이드. 출석·룰렛 이벤트 상세의 저장 성공 팝업, 설정 탭, 요청 중복·화면 이탈 처리를 다룰 때 사용.
---

# useEventInfo · useEventConfigs

2026-12-15 admin-ui `sy-main` `30bb23a`에서 확인했다. admin-ui에서만 확인했으며 user-ui에는 적용하지 않는다. 사용 전 현재 worktree의 파일·계약을 다시 확인한다.

출석(`event-attendance`)과 룰렛(`event-roulette`) 두 도메인의 상세 controller가 함께 쓰는 widget hook이다.

## 경로와 공개 import

| 구분 | 경로 | 이름 |
| --- | --- | --- |
| hook | `{{PATH:admin-ui:widgets.event-admin.hook.use-event-info}}` | `useEventInfo` |
| hook | `{{PATH:admin-ui:widgets.event-admin.hook.use-event-configs}}` | `useEventConfigs` |
| 결과 팝업 문구 | `{{PATH:admin-ui:widgets.event-admin.model.event-admin-config}}` | `EVENT_ADMIN_RESULT_MESSAGES`(widget 내부 상수) |
| 반환 타입 | `{{PATH:admin-ui:widgets.event-admin.model.event-admin-types}}` | `EventSaveController`, `EventConfigTabController` |
| 요청 생명주기 | `{{PATH:admin-ui:widgets.event-admin.hook.use-event-request}}`, `{{PATH:admin-ui:widgets.event-admin.lib.event-request}}` | `useEventRequest`, `createEventRequest` |
| 설정 처리 | `{{PATH:admin-ui:widgets.event-admin.lib.event-config}}` | `EventConfigActions`, `replaceEventConfigImage`, `eventConfigPayload`, `readEventConfigs` |

두 hook은 widget 배럴(`{{PATH:admin-ui:widgets.event-admin.index}}`)에 없다. 파일 경로로 직접 가져온다. 반환 타입 `EventSaveController`·`EventConfigTabController`는 배럴에서도 내보낸다.

```ts
import { useEventInfo } from "~/widgets/event-admin/hook/use-event-info";
import { useEventConfigs } from "~/widgets/event-admin/hook/use-event-configs";
```

## 계약

### useEventInfo

```ts
useEventInfo(
  kind: EventKind,
  server: EventListItemResponseDto | null | undefined,
  ready: boolean,
  update: (payload: PatchEventRequestDto, signal: AbortSignal) => Promise<unknown>,
  periodLimit?: EventPeriodLimit,
) => { fields; save: EventSaveController }
```

- `fields`는 `useEventBasicFields`가 만든 기본 정보 입력 controller다. 기본 정보 검증, 진행 기간 상한(`periodLimit`)과 안내(`periodHint`), `canSave` 조건과 payload는 같은 overlay의 이벤트 기본 정보 문서(`hook-event-basic-fields`)가 정본이다. 이 문서는 저장 결과 팝업과 요청 생명주기만 다룬다.
- `save.label`은 `"기본 정보 저장"`으로 고정이다. `save.onSave`는 조건을 다시 확인한 뒤 `update(payload, signal)`을 실행한다.
- 성공하면 `basic.reset()` 뒤 `Dialog.result({ status: "success", message: EVENT_ADMIN_RESULT_MESSAGES.infoSaved })`("기본 정보가 저장되었습니다.").
- `save.onReset`은 요청 중이 아닐 때 초안을 서버 값으로 되돌리고 오류를 지운다.
- 실패하면 `save.errorMessage`에 문구가 들어간다(`eventErrorMessage`). 팝업은 띄우지 않는다.

### useEventConfigs

```ts
useEventConfigs<TKey extends EventConfigKey>(
  server: readonly EventConfigResponseDto<TKey>[] | null | undefined,
  definitions: readonly EventConfigDefinition<TKey>[],
  ready: boolean,
  actions: EventConfigActions<TKey>, // { upload(file, signal), save(configs, signal) }
): EventConfigTabController
```

- 텍스트 설정 저장: `save.label`은 `"텍스트 설정 저장"`으로 고정이다. `save.onSave`는 TEXT 초안만 모아 `actions.save(eventConfigPayload(fields, draft), signal)`을 실행한다. 성공하면 `setDraft({})` 뒤 `Dialog.result(… configsSaved)`("텍스트 설정이 저장되었습니다.").
- 이미지 교체: `onImageReplace(key, file)`은 형식(`image/jpg`·`image/jpeg`·`image/png`)을 확인하고 `replaceEventConfigImage`로 `actions.upload` → `actions.save`를 이어서 실행한다. 뒤따르는 저장 버튼이 없는 단독 변경이다. 업로드 뒤의 설정 PATCH까지 끝나면 `setUploading(null)` 뒤 `Dialog.result(… imageChanged)`("이미지가 변경되었습니다.")를 한 번 띄운다. 형식 오류와 실패는 해당 필드의 `errorMessage`에 문구를 넣는다.
- **`actions.save`는 텍스트 저장과 이미지 교체가 함께 쓴다.** 호출부가 `actions.save`를 감싸 후속 동작을 넣으면 두 흐름에 모두 적용된다.
- `onImagePreview(url)`은 pub-sub `open-image`를 발행한다.
- `isBusy`는 `!ready`, 설정 읽기 오류, 요청 중일 때 `true`다.

### 공통 요청 동작(`useEventRequest`·`createEventRequest`)

- 한 hook 인스턴스에서 요청은 한 번에 하나만 실행된다. 실행 중의 재호출은 무시된다.
- 화면을 떠나면(`deactivate`) 진행 중 요청을 abort하고 성공·실패 callback을 실행하지 않는다.
- 성공 callback은 hook이 활성 상태이고 그 요청이 현재 요청일 때만 실행된다.
- 그래서 결과 팝업은 성공 callback이 실행될 때만 뜬다. 요청 실패, 취소(abort), 화면을 떠난 뒤의 응답, 사전 조건에 막힌 호출(`ready`·검증·변경 없음·요청 중, 이미지 형식 오류)에서는 뜨지 않는다.

## 사용처

- `{{PATH:admin-ui:pages.event-attendance.hook.use-event-attendance-detail-controller}}`: `useEventInfo("attendance", …, ATTENDANCE_PERIOD_LIMIT)`와 `useEventConfigs`
- `{{PATH:admin-ui:pages.event-roulette.hook.use-event-roulette-detail-controller}}`: `useEventInfo("roulette", …)`와 `useEventConfigs`
- 테스트 `{{PATH:admin-ui:tests.events-controller-test}}`가 `useEventConfigs`를 직접 호출한다.
- 확인 명령: `git grep -n "useEventInfo\|useEventConfigs" -- src tests`. 확인 기준에서 widget 밖 src 사용처는 위 상세 controller 2곳뿐이다.

```ts
const info = useEventInfo("roulette", query.data, state.ready, (payload, signal) => update.mutateAsync({ eventId, payload, signal }));
const configs = useEventConfigs(query.data?.configs, ROULETTE_CONFIG_FIELDS, state.ready, {
  upload, // (file, signal) => Promise<PostEventConfigImageResponseDto | null>
  save, // (configs, signal) => Promise<unknown>
});
```

## 사용 기준

- 이벤트 상세 화면의 기본 정보 탭과 설정 탭 controller를 만들 때 쓴다. 새 이벤트 종류의 상세 화면도 이 hook을 재사용한다.
- 호출부는 이 세 흐름의 성공 팝업을 다시 띄우지 않는다. hook이 띄우므로 호출부가 `update`·`actions.save`를 감싸 `Dialog.result`를 부르면 팝업이 겹쳐 payload가 덮어써진다.
- 이 hook을 쓰는 화면은 전역 `<Dialog />`가 마운트된 앱 안에 있어야 한다(`{{PATH:admin-ui:app.App}}`).
- 성공 문구를 도메인별로 다르게 할 수 없다. 출석과 룰렛이 같은 문구를 쓴다. 인자를 더하는 변경은 공개 계약 변경이므로 계획과 사용자 확인을 거친다.
- 보상 저장, 이벤트 등록 같은 다른 흐름의 팝업은 이 hook이 아니라 각 page controller가 띄운다.

## 수정 규칙

- 성공 팝업은 hook의 성공 callback에 둔다. `actions.save`나 `replaceEventConfigImage` 안에 두지 않는다. `actions.save`는 텍스트 저장과 이미지 교체가 함께 써서 문구를 구분할 수 없다.
- 성공 callback 밖(요청 직후 코드, `onEnd`)에서 팝업을 부르지 않는다. 화면을 떠난 뒤나 취소된 요청에서는 `createEventRequest`가 성공 callback을 실행하지 않는데, 이 보호를 벗어나게 된다.
- 기존 정리 동작(`basic.reset()`, `setDraft({})`, `setUploading(null)`)을 팝업 `callback`으로 옮기지 않는다. 같은 화면 안의 정리는 팝업과 함께 바로 실행하고, 이동이 없으므로 `callback`은 넣지 않는다.
- `useDialog()`는 hook 본문에서 조건 없이 부른다(callback 안에서 부르지 않는다).
- 문구는 `EVENT_ADMIN_RESULT_MESSAGES`(key `infoSaved`·`configsSaved`·`imageChanged`, `as const`)에만 둔다. hook에 문자열을 직접 쓰지 않는다. 문구를 바꾸면 테스트의 단언도 함께 고친다.
- 인자·반환 타입(`EventSaveController`, `EventConfigTabController`, `EventConfigActions`)을 바꾸면 상세 controller 2곳과 테스트의 직접 호출이 영향을 받는다.
- 공용 dialog(`~/shared/ui/dialog`)는 이 hook 때문에 고치지 않는다.

## 함께 고칠 테스트

`{{PATH:admin-ui:tests.events-controller-test}}`

- 결과 팝업 사례: "상세 저장은 출석만 바꾼 기간을 28일로 제한하고 막힌 저장은 요청하지 않으며 룰렛은 그대로다"(성공 시 `infoSaved`, 막힌 저장은 `null`), "기본 정보 저장이 실패하면 결과 팝업을 띄우지 않는다", "텍스트 설정 저장과 이미지 교체가 성공하면 각각 결과 팝업을 1회 띄우고 실패하면 띄우지 않는다".
- 팝업은 dialog store(`useDialogStore`)의 `payload`를 `assert.deepEqual(payload, { status: "success", message })`로 확인한다. 팝업을 단언하는 렌더 직전에 `resetDialog()`(store를 `{ isOpen: false, payload: null, confirmResolve: null }`로 되돌림)를 부른다.
- 요청 대역(`virtual:event-request-result`)의 `setResponse`·`setFailure`로 성공·실패를 정한다. 대역은 완료 결과만 주므로 `actions.upload`·`actions.save`는 불리지 않는다. 이 대역은 출석·룰렛 page controller의 `use-event-request` import에도 적용되므로, hook의 `use-event-request` import 경로를 바꾸면 대역 조건도 함께 고친다.
- 취소·화면 이탈은 "작업 생명주기는 중복 저장과 떠난 화면의 후속 PATCH·이동을 차단한다"가 성공 callback 미실행을 확인한다. 팝업 단언은 따로 없다.
