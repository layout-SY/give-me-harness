---
name: reference-components
description: 컴포넌트를 생성하거나 변경하기 전에 src/shared/ui에서 재사용 가능한 대상 UI를 탐색합니다.
---

# 컴포넌트 참고 자료

- [관리자 증감 뱃지](trend-badge/SKILL.md): admin-ui `sy-main`에서 확인한 자산. 사용 전 현재 worktree의 파일·계약을 확인한다.

위 링크는 공통 문서만 가리킵니다. 같은 폴더의 하위 디렉터리에는 이 프로젝트 overlay의 컴포넌트별 참고 문서가 함께 있으므로 검색과 함께 그 목록도 확인합니다.

먼저 `{{PATH:common:shared.ui.dir}}`를 검색합니다. 후보 경로, 계약, 접근성 동작과 재사용하거나 제외한 이유를 기록합니다. 공용 기본 요소는 `{{PATH:common:shared.ui.dir}}`에 두고, 기능/도메인 컴포넌트는 소유 기능 가까이에 둡니다. 이 카탈로그에는 원본 관리자 프로젝트의 컴포넌트가 존재한다는 주장을 의도적으로 포함하지 않습니다.

공용 자산을 추가·수정·삭제하면 변경 범위가 작아도 이 카탈로그의 문서를 갱신한다. 소비자 세션은 `unknown/shared-asset-skills/<asset>/SKILL.md`에 초안을 쓰고 중앙 등록·갱신을 인계한다. 절차는 `policy/ui-library`의 "공용 자산 변경과 스킬 문서화"를 따른다.
