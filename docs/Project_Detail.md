# Yeon-sik | Project Detail

2026-12-16 (Asia/Seoul) 갱신. 기준은 프로필 전면 개편 PR(`feat/yeonsik-profile-redesign`)이며 병합 후 main revision으로 대체된다. source 설명과 실제 검증 결과를 구분한다. [빠른 소개](./Project_Intro.md)와 [디자인 노트](./DESIGN.md)를 참고한다.

## 1. 문서 목적과 범위

YEONSIK GitHub 프로필 README 저장소의 구조·결정·검증 방법을 설명한다. 프로필이 소개하는 제품의 기능과 검증은 각 제품 저장소의 문서가 원본이다.

- 조사 범위: 계정 `Yeon-sik`의 공개 저장소와 기본 브랜치, 그리고 명시한 열린 PR.
- 비공개 저장소는 이름·존재·설명·링크·상태를 프로필에 넣지 않는다. 공개 문서에 언급되더라도 비공개 저장소에만 있는 서비스·정책 저장소는 다루지 않는다.
- 미병합 branch, 사용자 미커밋 작업과 명시하지 않은 운영 검증은 기능 완료 근거에 포함하지 않는다.

## 2. 시스템 아키텍처

```text
data/profile.json ─┐
data/pixel-font.json ─┼─> scripts/generate-profile.py ─┬─> assets/hero-*.svg (LED 보드 + 터미널, 한 타임라인)
data/mascot.txt ───┘      (seed 고정, 표준 라이브러리)    ├─> assets/ecosystem-*.svg (소속 프레임 + 데이터 계약 화살표)
                                                        ├─> assets/mascot.svg
                                                        └─> README.md의 profile:* 블록
README.md ── <picture> ─> GitHub가 테마·화면 폭에 맞는 SVG 선택
docs Intro / Detail ─> tracked validator / dry run ─> canonical main + guarded dispatch ─> Notion mirror
```

## 3. 데이터 모델과 불변식

- 제품 항목은 브랜드명·이전 이름·저장소·문제·역할·플랫폼·소속 상태·검증 상태·근거 링크를 가진다.
- 소속 상태는 `confirmed`(main 문서에 명시) 또는 `pending`(열린 PR에만 있음)이다. 독립 제품은 `relation`과 근거 링크로 연동 관계만 적는다.
- 연동(`integrations`)은 출발·도착 제품, 계약 이름, 이동하는 데이터, 검증 상태, 근거를 가진다.
- 저장소 링크는 현재 이름을 쓰고 리다이렉트에 의존하지 않는다. 기술 식별자·계약 이름은 브랜드명으로 바꾸지 않는다.
- 사용자 수·성능·정확도·수익을 근거 없이 추가하지 않는다. 개인 연락처·credential·local path를 넣지 않는다.

## 4. 핵심 기술 의사결정

### 결정 1. 히어로와 터미널을 한 SVG에 통합

별도 이미지는 로딩·캐시 시점이 달라 연출이 어긋난다. 한 SVG의 CSS 애니메이션은 같은 문서 타임라인을 공유한다. 클릭할 링크와 상세 설명은 접근성을 위해 Markdown에 둔다.

### 결정 2. 기본 상태를 최종 상태로

애니메이션은 시작 전만 숨기고(`fill-mode: both`) 속성값 자체는 완성 화면이다. 애니메이션 미지원·reduced motion 환경도 최종 화면을 본다. 단계형 애니메이션은 `steps(n, start)`로 활성 구간 안에서 최종 값에 도달시켜, `<img>` 렌더링에서 마지막 프레임이 다시 그려지지 않는 문제를 피한다.

### 결정 3. 데이터와 표현 분리, 결정적 생성

제품 설명을 바꿀 때 SVG 요소를 직접 고치지 않는다. 생성기는 seed 고정 난수만 쓰고 시계·네트워크·외부 폰트를 쓰지 않아 같은 입력에서 같은 바이트를 만든다. 동적 통계용 GitHub Actions·외부 서버는 두지 않는다.

### 결정 4. 기존 마스코트 재사용

공개 저장소 `Yeon-sik/COTEK`의 YEONSIK 앱 아이콘(흰색 진돗개 픽셀아트)을 30 x 36 LED 격자에 맞게 다시 그렸다. 자동 축소는 귀·주둥이가 뭉개져 손으로 정리한 픽셀 맵을 원본으로 둔다.

## 5. 테스트와 검증 전략

| 검사 | 결과 | 근거·환경과 한계 |
| --- | --- | --- |
| 재현성·유효성 | 통과 | `python scripts/generate-profile.py --check`: 9개 결과물 일치, SVG XML 파싱, `<script>`·`foreignObject`·외부 URL 없음. |
| 애니메이션 프레임 | 확인 | Chromium(Playwright)에서 `document.getAnimations()`를 멈춰 0.1–5초 프레임 캡처. 유한 애니메이션 종료 3.88초. |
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

- 프로필은 상태 소개이며 각 제품의 최신 release 보증이 아니다.
- COTEK의 SOMA 리브랜드 PR이 병합되면 소속 상태를 갱신한다. 제품 문서가 바뀌면 `profile.json`의 상태 문구와 감사 날짜를 함께 갱신한다.
- 생태계 다이어그램은 모바일에서 작다. 필요하면 세로형 변형을 추가한다.
- Safari·Firefox와 GitHub 모바일 앱 렌더링은 직접 확인하지 않았다.

## 8. 근거와 관련 문서

- [Project Intro](./Project_Intro.md)
- [디자인 노트](./DESIGN.md)
- [프로필 데이터](../data/profile.json)
- [README](../README.md)
