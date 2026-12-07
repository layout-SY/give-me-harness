---
name: policy-coding-convention
description: 모든 애플리케이션 코드 변경에 필수인 React 및 TypeScript 코딩 규약이다.
---

# 코딩 규약

- 엄격한 타입을 사용하고 `any`를 도입하지 않는다.
- 함수형 컴포넌트, 조기 반환 및 단일 책임 모듈을 우선한다.
- 생성·수정하는 page와 hook은 arrow function으로 작성한다.
- 상태를 가진 재사용 가능 동작은 사용자 정의 훅에 두고, 렌더링 보조 함수에는 부수 효과를 두지 않는다.
- UI 기본 요소를 만들기 전에 `{{PATH:common:shared.ui.dir}}`를 검색한다.
- 대상에서 확인한 기존 가져오기 별칭과 폴더 경계를 따른다.
- 추측에 근거한 추상화와 관련 없는 정리를 피한다.
