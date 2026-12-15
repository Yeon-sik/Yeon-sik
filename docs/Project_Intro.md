# Yeon-sik | YEONSIK GitHub 프로필

YEONSIK 브랜드의 GitHub 프로필 README 저장소다. 공개 저장소에서 확인한 제품·연동 근거를 데이터 파일 하나에 모으고, 결정적 생성기로 LED 도트 매트릭스 히어로와 SOMA 생태계 다이어그램을 만든다. README는 원본 앱 아이콘을 LED로 변환한 진돗개 마스코트, 이 그림 두 장, 저장소 링크 한 줄로 이루어진다.

| 항목 | 내용 |
| --- | --- |
| 문서 갱신 | 2026-12-16 (Asia/Seoul) |
| 기준 소스 | `main` 브랜치. 마스코트 상단 배치 PR(`feat/mascot-led-top`)을 병합한 뒤의 revision이 기준이다. |
| 저장소 | [Yeon-sik/Yeon-sik](https://github.com/Yeon-sik/Yeon-sik) |
| 범위 | 공개 저장소의 기본 브랜치와 명시한 열린 PR. 비공개 저장소·미커밋 작업은 제외. |

## 1. 30초 요약

- 맨 위는 흰색 진돗개 LED 패널이다. 원본 앱 아이콘을 104 x 128 도트로 변환했고, 무작위 점등과 스캔 웨이브를 거쳐 1.8초에 완성된다.
- 그 아래 히어로는 꺼진 LED 보드가 왼쪽에서 오른쪽으로 켜지며 `YEONSIK` 로고를 띄우고, 같은 SVG 안의 터미널이 두 줄(`whoami`, `cat ~/focus`)을 출력한다. 약 2.7초에 끝나고 최종 화면을 유지한다.
- 아래는 SOMA Personal Ecosystem 다이어그램 하나다. TERON·COTEK은 SOMA 프레임 안에, PRIC·PARSE는 독립 도구로 두고 데이터 계약 4개를 점선 화살표로 잇는다.
- 모든 사실은 [`data/profile.json`](../data/profile.json)에 근거 링크와 함께 있고, [`scripts/generate-profile.py`](../scripts/generate-profile.py)가 SVG와 README 블록을 다시 만든다.

## 2. 문제와 해결

**문제**: 글이 많은 프로필은 처음 보는 사람이 핵심을 찾기 어렵고, 제품 정보를 SVG와 README에 중복해 두면 갱신할 때 서로 어긋난다. 별도 이미지로 나눈 애니메이션은 로딩 시점 차이로 동기화가 깨진다.

**해결**: README를 마스코트와 그림 두 장으로 줄이고, 공개 근거를 데이터 한 곳에 두어 표현은 생성기가 만든다. 히어로와 터미널은 한 SVG의 같은 타임라인을 쓴다. 제품 상세는 각 저장소 README가 원본이다.

## 3. 핵심 기능과 결과

| 영역 | 현재 source에서 확인한 범위 |
| --- | --- |
| 마스코트 | 원본 앱 아이콘을 104 x 128 LED 도트로 변환한 SVG. CSS 애니메이션 1.8초, 시드 고정, 시안 9종 보존. |
| 히어로 | 140 x 24 셀 LED 로고 보드, 열 방향 점등 스윕 한 번, 터미널 2개 명령. 데스크톱·모바일 x 다크·라이트 4종과 정적 fallback. |
| 생태계 | TERON은 SOMA 제품, COTEK은 SOMA 리브랜드 PR 검토 중으로 구분. PRIC·PARSE는 독립 제품으로 두고 데이터 계약 4개를 점선 화살표로 표시. |
| 데이터 | 마스코트 이미지 경로·터미널 문구·제품·연동·근거 링크·색·모션 타이밍을 `profile.json`에서 관리. 로고 폰트는 텍스트 픽셀 맵. |
| 접근성 | 이미지 alt·SVG title/desc, reduced-motion 시 즉시 최종 화면, 다이어그램 아래 저장소 링크. |

## 4. 검증 현황

| 항목 | 상태 | 근거와 한계 |
| --- | --- | --- |
| 생성 재현성 | 확인 | `generate-profile.py --check`가 결과물 일치·XML 유효성·금지 요소를 검사. |
| 로컬 렌더링 | 확인 | Chromium(Playwright)에서 시작·중간·완료 프레임, `<img>` 최종 상태, reduced motion, 정적 fallback을 캡처. |
| GitHub 렌더링 | PR에서 확인 | GitHub가 반환한 README HTML의 `<picture>`·이미지 경로를 PR에서 확인한다. 프로필 페이지 반영은 main 병합 후다. |
| 미검증 | 남음 | Safari·Firefox, GitHub 모바일 앱, 실제 기기 화면은 직접 확인하지 않았다. |

## 5. 현재 한계와 다음 단계

- 프로필은 제품 지도이며 각 제품의 release 보증이 아니다. 제품 상세는 각 저장소 문서를 원본으로 읽는다.
- COTEK의 SOMA 리브랜드 PR이 병합되면 `membership.status`를 `confirmed`로 바꾸고 다시 생성한다.
- 생태계 다이어그램은 모바일 화면에서 글자가 작다. 필요하면 세로형 모바일 변형을 추가한다.

## 6. 관련 문서

- [프로젝트 상세](./Project_Detail.md)
- [디자인 노트](./DESIGN.md)
- [README](../README.md)

Git Markdown이 원본이며 Notion은 생성 미러다. main에 병합한 뒤 workflow_dispatch에서 operation=publish와 정확한 PUBLISH 확인으로 발행한다. 개인 원본과 인증 정보는 게시하지 않는다.
