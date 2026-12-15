# Yeon-sik | Project Detail

2026-12-16 (Asia/Seoul) 갱신. 기준은 프로필 전면 개편 PR(`feat/yeonsik-profile-redesign`)이며 병합 후 main revision으로 대체된다. source 설명과 실제 검증 결과를 구분한다. [빠른 소개](./Project_Intro.md)와 [디자인 노트](./DESIGN.md)를 참고한다.

## 1. 문서 목적과 범위

YEONSIK GitHub 프로필 README 저장소의 구조·결정·검증 방법을 설명한다. 프로필이 소개하는 제품의 기능과 검증은 각 제품 저장소의 문서가 원본이다.

- 조사 범위: 계정 `Yeon-sik`의 공개 저장소와 기본 브랜치, 그리고 명시한 열린 PR.
- 비공개 저장소는 이름·존재·설명·링크·상태를 프로필에 넣지 않는다. 공개 문서에 언급되더라도 비공개 저장소에만 있는 서비스·정책 저장소는 다루지 않는다.
- 미병합 branch, 사용자 미커밋 작업과 명시하지 않은 운영 검증은 기능 완료 근거에 포함하지 않는다.

## 2. 시스템 아키텍처

```text
assets/mascot/original.png ─> scripts/generate-mascot.py ─> assets/mascot/*.svg (LED 진돗개, 시드 고정)
                              (Pillow·NumPy, 로컬 실행)          │ 경로만 참조
data/profile.json ──┐                                            v
data/pixel-font.json ┴─> scripts/generate-profile.py ─┬─> assets/hero-*.svg (LED 로고 보드 + 터미널, 한 타임라인)
                         (무작위 없음, 표준 라이브러리) ├─> assets/ecosystem-*.svg (소속 프레임 + 데이터 계약 화살표)
                                                       └─> README.md의 profile:mascot / hero / ecosystem 블록
README.md ── <img> 마스코트 + <picture> 히어로·다이어그램 ─> GitHub가 테마·화면 폭에 맞는 SVG 선택
docs Intro / Detail ─> tracked validator / dry run ─> canonical main + guarded dispatch ─> Notion mirror
```

README에는 위에서부터 다음 세 그림과 저장소 링크 한 줄만 있다. 설명 문단과 표는 두지 않는다.

1. 진돗개 마스코트 LED 패널
2. 히어로
3. 생태계 다이어그램

마스코트 변환기 `scripts/generate-mascot.py`는 `assets/mascot/original.png`(COTEK 앱 아이콘 원본)를 LED 도트 매트릭스 SVG 시안과 `previews/` 비교 이미지로 바꾼다. Pillow·NumPy가 필요해 프로필 생성기와 분리했다. 프로필 생성기는 `profile.json`의 `mascot.src` 경로만 README에 넣는다. 자세한 내용은 [디자인 노트](./DESIGN.md) 9장에 있다.

## 3. 데이터 모델과 불변식

- 제품 항목은 브랜드명·분류·저장소·플랫폼과, SOMA 제품이면 소속 상태와 근거 링크, 독립 제품이면 연동 근거 링크를 가진다.
- 소속 상태는 `confirmed`(main 문서에 명시) 또는 `pending`(열린 PR에만 있음)이다. `pending`은 다이어그램에서 점선 카드와 "rebrand in review"로 그린다.
- 연동(`integrations`)은 출발·도착 제품, 계약 이름, 근거 링크를 가진다.
- 터미널 문구(`terminal.blocks`)는 데스크톱·모바일이 같은 줄을 쓰며, 한 줄이 모바일 45열을 넘으면 생성이 실패한다.
- 저장소 링크는 현재 이름을 쓰고 리다이렉트에 의존하지 않는다. 기술 식별자·계약 이름은 브랜드명으로 바꾸지 않는다.
- 사용자 수·성능·정확도·수익을 근거 없이 추가하지 않는다. 개인 연락처·credential·local path를 넣지 않는다.

## 4. 핵심 기술 의사결정

### 결정 1. 히어로와 터미널을 한 SVG에 통합

별도 이미지는 로딩·캐시 시점이 달라 연출이 어긋난다. 한 SVG의 CSS 애니메이션은 같은 문서 타임라인을 공유한다. 클릭할 저장소 링크는 다이어그램 아래 Markdown 한 줄로 둔다.

### 결정 2. 기본 상태를 최종 상태로

애니메이션은 시작 전만 숨기고(`fill-mode: both`) 속성값 자체는 완성 화면이다. 애니메이션 미지원·reduced motion 환경도 최종 화면을 본다. 단계형 애니메이션은 `steps(n, start)`로 활성 구간 안에서 최종 값에 도달시켜, `<img>` 렌더링에서 마지막 프레임이 다시 그려지지 않는 문제를 피한다.

### 결정 3. 데이터와 표현 분리, 결정적 생성

제품 정보를 바꿀 때 SVG 요소를 직접 고치지 않는다. 생성기는 난수·시계·네트워크·외부 폰트를 쓰지 않아 같은 입력에서 같은 바이트를 만든다. 동적 통계용 GitHub Actions·외부 서버는 두지 않는다.

### 결정 4. 원본 마스코트를 별도 LED 패널로

공개 저장소 `Yeon-sik/COTEK`의 YEONSIK 앱 아이콘(흰색 진돗개 픽셀아트)을 마스코트로 쓴다.

- **처음:** 히어로 보드 안의 30 x 36 격자에 손으로 다시 그렸다. 그 크기로 자동 축소하면 귀·주둥이가 뭉개졌기 때문이다.
- **지금:** 원본을 104 x 128 LED 격자로 직접 변환해 README 맨 위 별도 패널로 옮겼다. 이 크기에서는 눈매·코·입선이 남아 손으로 다시 그릴 필요가 없다. 히어로 보드에는 로고만 남겨 진돗개가 두 번 나오지 않게 했다.

손그림 픽셀 맵은 커밋 `4282ad9`까지의 이력에 남아 있다.

### 결정 5. 글을 줄이고 그림만 남김

처음 개편본은 About·연동 제품 상세·기술 스택·개발 원칙·선별 프로젝트를 모두 Markdown으로 담고, 히어로도 노이즈·흩어진 픽셀 수렴·6개 명령 로그를 보여 줬다. 검토 결과 프로필이 너무 복잡하다는 판단에 따라 히어로는 점등 스윕 한 번과 2개 명령으로, 본문은 SOMA 다이어그램 하나로 줄였다. 이전 내용은 커밋 `5ee607d`의 Git 이력에 남아 있다.

## 5. 테스트와 검증 전략

| 검사 | 결과 | 근거·환경과 한계 |
| --- | --- | --- |
| 재현성·유효성 | 통과 | `python scripts/generate-profile.py --check`: 8개 결과물 일치, SVG XML 파싱, `<script>`·`foreignObject`·외부 URL 없음. |
| 애니메이션 프레임 | 확인 | Chromium(Playwright)에서 `document.getAnimations()`를 멈춰 0.1–5초 프레임 캡처. 유한 애니메이션 종료 2.74초. |
| `<img>` 렌더링 | 확인 | GitHub와 같은 `<img>`/`<picture>` 문맥에서 다크·라이트·모바일 최종 화면 확인. |
| reduced motion·fallback | 확인 | reduced motion에서 애니메이션 0개·첫 프레임 최종 화면, `hero-static.svg` 애니메이션 0개. |
| 링크·공개 여부 | 확인 | README의 외부 링크 HTTP 상태와 언급한 저장소의 공개 여부를 조회. |
| 미검증 | 남음 | Safari·Firefox, GitHub 모바일 앱, 실제 휴대폰 화면, 병합 후 프로필 페이지. |

이번 문서 변경의 순차 검증 명령은 다음과 같다.

```text
python scripts/generate-profile.py --check
node .github/project-docs/validate-project-docs.mjs --config project-docs.config.json --require-tracked
node .github/project-docs/sync-project-docs-to-notion.mjs --config project-docs.config.json
```

마지막 명령은 render-only dry run이며 Notion에 쓰지 않는다.

## 6. 배포·운영·복구

- README·에셋 변경은 branch·PR에서 diff·링크·privacy를 검토해 main에 반영한다. 프로필 페이지는 main의 README를 표시한다.
- 이전 README는 Git 이력에 남아 있어 revert로 복구할 수 있다.
- Notion은 dedicated Intro/Detail mirror로만 사용하고 다른 앱의 검증 기록을 프로필 기능으로 합치지 않는다.

**문서 발행**: main에 병합한 뒤 workflow_dispatch에서 operation=publish와 정확한 PUBLISH 확인으로 발행한다. GitHub Environment는 notion-production이고 canonical branch는 main이다. 발행용 token과 page map은 Environment secret으로 관리하고 Git에 넣지 않는다.

발행은 모든 페이지 preflight 뒤 configured Intro·Detail만 교체한다. 동일 source SHA·fingerprint면 skip하고 일부 실패는 같은 revision을 재실행해 수렴시킨다.

## 7. 한계, 기술 부채, 다음 단계

- 프로필은 제품 지도이며 각 제품의 최신 release 보증이 아니다.
- COTEK의 SOMA 리브랜드 PR이 병합되면 소속 상태를 갱신한다. 제품 이름·플랫폼·연동이 바뀌면 `profile.json`과 감사 날짜를 함께 갱신한다.
- 생태계 다이어그램은 모바일에서 글자가 작고, README에 같은 정보를 담은 본문이 없다. 필요하면 세로형 모바일 변형을 추가한다.
- Safari·Firefox와 GitHub 모바일 앱 렌더링은 직접 확인하지 않았다.

## 8. 근거와 관련 문서

- [Project Intro](./Project_Intro.md)
- [디자인 노트](./DESIGN.md)
- [프로필 데이터](../data/profile.json)
- [README](../README.md)
