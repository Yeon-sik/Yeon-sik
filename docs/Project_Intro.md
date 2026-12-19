# Yeon-sik | YEONSIK GitHub 프로필

YEONSIK 브랜드의 GitHub 프로필 README 저장소다. SOMA 생태계 제품을 레지스트리 하나(`registry/products.json`)에 모으고, 결정적 생성기로 LED 도트 매트릭스 히어로와 SOMA 생태계 아키텍처 다이어그램을 만든다. README는 원본 앱 아이콘을 LED로 변환한 진돗개 마스코트와 `YEONSIK` 로고가 한 보드에 놓인 히어로, 다이어그램, 저장소 링크 한 줄로 이루어진다.

| 항목 | 내용 |
| --- | --- |
| 문서 갱신 | 2026-12-19 (Asia/Seoul) |
| 기준 소스 | `main` 브랜치. 마스코트와 로고를 한 LED 보드로 합친 변경을 병합한 뒤의 revision이 기준이다. |
| 저장소 | [Yeon-sik/Yeon-sik](https://github.com/Yeon-sik/Yeon-sik) |
| 범위 | 공개 저장소의 기본 브랜치와 명시한 열린 PR. 비공개 저장소는 제품 이름·역할·공개 여부·개발 상태만 표시하고 경로·링크·코드·상세는 제외. 미커밋 작업은 제외. |

## 1. 30초 요약

- 맨 위 히어로는 GitHub 컨트리뷰션 그래프처럼 생긴 LED 도트판 하나다. 왼쪽에 원본 앱 아이콘을 52 x 64 도트로 변환한 흰색 진돗개, 오른쪽에 `YEONSIK` 로고가 같은 격자로 놓인다.
- 진돗개가 무작위 점등과 스캔 웨이브를 거쳐 먼저 나타나고(1.8초), 로고가 왼쪽에서 오른쪽으로 켜진 뒤, 같은 SVG 안의 터미널이 두 줄(`whoami`, `cat ~/focus`)을 출력한다. 약 3.7초에 끝나고 최종 화면을 유지한다.
- 아래는 SOMA Personal Ecosystem 아키텍처 다이어그램이다. 중앙 허브 SOMA → L1 COTEK → L2 분야별 앱(Nutrition·TERON·LATO·TALA·LUCA, 점선 상자인 COTEK 계층 안) → 데이터 유틸리티(PRIC·PARSE, 상자 밖 한 줄, 같은 카드 폭) 구조를 그린다. 파생 앱은 부모 옆에 붙인다(TERON → 계획 중인 Nutrition, TALA → LATO). 공개는 실선+링크, 비공개는 점선+자물쇠, 계획은 흐린 점선+PLANNED이며, 개발 상태는 카드 아래 줄에 따로 표시한다. 소속은 화살표 없는 흐린 점선 상자(실행 의존성 아님), 파생은 속 빈 화살표 실선, 런타임 데이터 흐름은 마젠타 점선 화살표다. PRIC는 상품·가격 참조 지점으로 TERON·TALA·LUCA(구현)와 Nutrition(계획)에 상품 정보를 준다. 모든 관계는 각 저장소 코드와 SOMA 설계 문서로 확인했고, 미구현 관계·범위는 흐린 선과 PLANNED로 구분한다.
- 생태계 제품은 [`registry/products.json`](../registry/products.json), 히어로·디자인 값은 [`data/profile.json`](../data/profile.json)에 있고, [`scripts/generate-profile.py`](../scripts/generate-profile.py)가 SVG와 README 블록을 다시 만든다.

## 2. 문제와 해결

**문제**: 글이 많은 프로필은 처음 보는 사람이 핵심을 찾기 어렵고, 제품 정보를 SVG와 README에 중복해 두면 갱신할 때 서로 어긋난다. 별도 이미지로 나눈 애니메이션은 로딩 시점 차이로 동기화가 깨진다.

**해결**: README를 그림 두 장으로 줄이고, 공개 근거를 데이터 한 곳에 두어 표현은 생성기가 만든다. 히어로와 터미널은 한 SVG의 같은 타임라인을 쓴다. 제품 상세는 각 저장소 README가 원본이다.

## 3. 핵심 기능과 결과

| 영역 | 현재 source에서 확인한 범위 |
| --- | --- |
| 마스코트 | 원본 앱 아이콘을 LED 도트로 변환. 히어로 보드는 52 x 64 격자를 쓰고, 단독 104 x 128 SVG와 시안 9종도 보존. 시드 고정. |
| 히어로 | 236 x 68 셀 LED 보드 하나에 마스코트(왼쪽)와 2배 로고(오른쪽). 마스코트 점등 → 로고 스윕 → 터미널 2개 명령. 데스크톱·모바일 x 다크·라이트 4종과 정적 fallback. |
| 생태계 | 레지스트리의 `visibility`(public/private)·`status`(active/in_development/planned)·`showcase`로 9개 제품을 표시. 카드 위치·선 경로는 자동 계산하며 선 교차와 라벨 겹침이 있으면 생성 실패. 비공개 항목에 링크·저장소 경로가 있으면 생성 실패. COTEK 리브랜드 PR은 "rebrand in review". |
| 데이터 | 생태계 제품·관계는 `registry/products.json`, 마스코트 격자 경로·보드 배치·터미널 문구·색·모션 타이밍은 `profile.json`에서 관리. 로고 폰트는 텍스트 픽셀 맵. |
| 접근성 | 이미지 alt·SVG title/desc, reduced-motion 시 즉시 최종 화면, 다이어그램 아래 저장소 링크. |

## 4. 검증 현황

| 항목 | 상태 | 근거와 한계 |
| --- | --- | --- |
| 생성 재현성 | 확인 | `generate-profile.py --check`가 결과물 일치·XML 유효성·금지 요소를 검사. |
| 로컬 렌더링 | 확인 | Chromium에서 README 폭 `<img>`의 0–4초 프레임(마스코트 → 로고 → 터미널 순서), 다크·라이트·모바일 최종 화면, 정적 fallback을 캡처. reduced motion은 이번 변경에서 다시 확인하지 않았다. |
| GitHub 렌더링 | PR에서 확인 | GitHub가 반환한 README HTML의 `<picture>`·이미지 경로를 PR에서 확인한다. 프로필 페이지 반영은 main 병합 후다. |
| 미검증 | 남음 | Safari·Firefox, GitHub 모바일 앱, 실제 기기 화면은 직접 확인하지 않았다. |

## 5. 현재 한계와 다음 단계

- 프로필은 제품 지도이며 각 제품의 release 보증이 아니다. 제품 상세는 각 저장소 문서를 원본으로 읽는다.
- COTEK의 SOMA 리브랜드 PR이 병합되면 레지스트리 COTEK 항목의 `note`를 지우고 다시 생성한다.
- 생태계 다이어그램(1000px 폭)은 모바일 화면에서 글자가 작다. domain 앱이 6개 이상이면 한 줄에 들어가지 않아 폭이나 배치를 바꿔야 한다. 필요하면 세로형 모바일 변형을 추가한다.

## 6. 관련 문서

- [프로젝트 상세](./Project_Detail.md)
- [디자인 노트](./DESIGN.md)
- [README](../README.md)

Git Markdown이 원본이며 Notion은 생성 미러다. main에 병합한 뒤 workflow_dispatch에서 operation=publish와 정확한 PUBLISH 확인으로 발행한다. 개인 원본과 인증 정보는 게시하지 않는다.
