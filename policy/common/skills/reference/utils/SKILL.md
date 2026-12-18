---
name: reference-utils
description: 화면 표시와 값 변환에 쓰는 공용 유틸 함수의 프로젝트별 경로와 사용 계약을 탐색한다.
---

# 공용 유틸 참고 자료

- [날짜 표시 포맷](date-format/SKILL.md): 서버 응답의 날짜·일시를 화면에 표시할 때 쓰는 user-ui·admin-ui의 공용 포맷 함수와 형식. admin-ui는 표시 일시를 날짜·시간 조각으로 나누는 `splitKstDateTimeDisplay`도 다룬다.
- [응답 schema 검증](response-schema-parse/SKILL.md): admin-ui의 API 응답 parser가 `schema.parse` 대신 쓰는 검증 helper. 개발 모드·테스트는 엄격, 운영 빌드는 실패해도 받은 값을 넘긴다. user-ui에는 없다.
- [목록 응답 envelope](api-page-response/SKILL.md): admin-ui 목록 API의 `items/total/page/size` 응답 schema factory(페이지 목록·페이지 없는 전체 목록)와 parser 반환 형태. user-ui에는 없다.
- [작성자 이름 표시](author-name/SKILL.md): user-ui에서 응답의 작성자·보낸 사람·예약자 이름이 없을 때(null·빈 값·공백) "미식별 작성자"를 보이는 공용 문구 상수와 판정 함수. admin-ui에는 없다.
- [빈 제목·본문 표시](empty-text/SKILL.md): user-ui에서 응답의 제목·본문이 없을 때(null·빈 값·공백) "제목 미등록"·"등록된 내용이 없습니다."를 보이는 공용 문구 상수와 변환 함수. admin-ui에는 없다.
- [목록 조회 계약](list-query/SKILL.md): admin-ui 목록 controller의 정렬 선택지·정렬 방향·페이지 크기·툴바 초기화 계약과 표 카드 툴바 widget `ListToolbar`. user-ui에는 없다.
- [관리자 EC 표시 매핑](ec-admin-display/SKILL.md): admin-ui 관리자 EC 화면의 응답 코드 → 라벨·StatusBadge 색 매핑(`ecAdmin*Status`), 필터·페이지 크기 선택지, 카테고리 알약 색, 미지원 안내 문구. user-ui에는 없다.
- [필수 필드 파생](required-fields/SKILL.md): user-ui에서 zod object schema의 최상위 필드마다 필수 여부를 파생하는 `getRequiredFields`와 schema 모듈의 필수 맵(`*_REQUIRED`) 관례. 라벨의 필수 `*`·`aria-required` 값은 이 맵에서 가져온다. admin-ui에는 없다.
- [회의 참여 상태](meeting-participant-status/SKILL.md): user-ui 회의 참여 상태 값의 정본(`MEETING_RESERVATION_MY_STATUS`)·복제 상수와 화면 라벨 함수 `meetingStatusLabel`, 값을 바꿀 때 함께 고칠 곳. admin-ui에는 없다.

현재 작업에서 쓸 유틸의 하위 스킬을 찾고, 문서의 적용 프로젝트·경로·형식을 실제 코드와 대조한다. 공통 카탈로그에 있다는 사실만으로 모든 소비자 프로젝트에 같은 함수와 규칙이 있다고 가정하지 않는다.

실제 경로와 사용처를 확인한 유틸만 문서로 추가한다.

공용 자산을 추가·수정·삭제하면 변경 범위가 작아도 이 카탈로그의 문서를 갱신한다. 소비자 세션은 `unknown/shared-asset-skills/<asset>/SKILL.md`에 초안을 쓰고 중앙 등록·갱신을 인계한다. 절차는 `policy/ui-library`의 "공용 자산 변경과 스킬 문서화"를 따른다.
