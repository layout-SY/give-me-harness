---
name: reference-libraries
description: UI에 사용하는 외부 라이브러리의 프로젝트별 버전, 공용 어댑터 계약과 사용 스킬을 탐색한다.
---

# 외부 UI 라이브러리 참고 자료

- [lucide-react](lucide-react/SKILL.md): admin-ui·user-ui의 라인 아이콘 어댑터와 user-ui의 남은 직접 import 현황.
- [HeroUI](heroui/SKILL.md): admin-ui·user-ui의 v3 공용 UI 어댑터.
- [recharts](recharts/SKILL.md): admin-ui의 `{{PATH:admin-ui:shared.ui.chart.dir}}` 막대·도넛 어댑터. user-ui에는 없다.
- [dnd-kit](dnd-kit/SKILL.md): admin-ui의 세로 목록 정렬 어댑터 `SortableList`. user-ui에는 없다.
- [embla-carousel](embla-carousel/SKILL.md): user-ui의 이미지 캐러셀 어댑터 `ImageCarousel`과 전체 보기 `ImageGalleryModal`. admin-ui에는 없다.
- [react-daum-postcode](react-daum-postcode/SKILL.md): user-ui의 주소 검색 팝업 어댑터 `AddressSearchPopup`(카카오 우편번호 embed). admin-ui에는 없다.

현재 작업에서 사용할 라이브러리의 하위 `<library>/SKILL.md` 또는 기존 관련 스킬을 찾고, 문서의 적용 프로젝트·패키지 버전·어댑터 경로를 실제 코드와 대조한다. 공통 카탈로그에 있다는 사실만으로 모든 소비자 프로젝트에 해당 자산이 존재한다고 가정하지 않는다.

현재 계약과 일치하는 문서는 연결해 재사용한다. 문서가 없거나 달라졌다면 [자산 재사용 선정과 라이브러리 정책](../../policy/ui-library/SKILL.md)에 따라 세션 초안을 작성하고 중앙 등록·갱신으로 인계한다. 실제 라이브러리를 선정·확인하기 전에 빈 개별 스킬을 만들지 않는다.
