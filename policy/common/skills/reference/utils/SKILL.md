---
name: reference-utils
description: 화면 표시와 값 변환에 쓰는 공용 유틸 함수의 프로젝트별 경로와 사용 계약을 탐색한다.
---

# 공용 유틸 참고 자료

- [날짜 표시 포맷](date-format/SKILL.md): 서버 응답의 날짜·일시를 화면에 표시할 때 쓰는 user-ui·admin-ui의 공용 포맷 함수와 형식.
- [응답 schema 검증](response-schema-parse/SKILL.md): admin-ui의 API 응답 parser가 `schema.parse` 대신 쓰는 검증 helper. 개발 모드·테스트는 엄격, 운영 빌드는 실패해도 받은 값을 넘긴다. user-ui에는 없다.
- [작성자 이름 표시](author-name/SKILL.md): user-ui에서 응답의 작성자·보낸 사람·예약자 이름이 없을 때(null·빈 값·공백) "미식별 작성자"를 보이는 공용 문구 상수와 판정 함수. admin-ui에는 없다.

현재 작업에서 쓸 유틸의 하위 스킬을 찾고, 문서의 적용 프로젝트·경로·형식을 실제 코드와 대조한다. 공통 카탈로그에 있다는 사실만으로 모든 소비자 프로젝트에 같은 함수와 규칙이 있다고 가정하지 않는다.

실제 경로와 사용처를 확인한 유틸만 문서로 추가한다.

공용 자산을 추가·수정·삭제하면 변경 범위가 작아도 이 카탈로그의 문서를 갱신한다. 소비자 세션은 `unknown/shared-asset-skills/<asset>/SKILL.md`에 초안을 쓰고 중앙 등록·갱신을 인계한다. 절차는 `policy/ui-library`의 "공용 자산 변경과 스킬 문서화"를 따른다.
