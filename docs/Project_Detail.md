# Yeon-sik | Project Detail

2026-12-19 (Asia/Seoul) 갱신. 기준은 SOMA 생태계 레지스트리·아키텍처 다이어그램 변경이며 병합 후 main revision으로 대체된다. source 설명과 실제 검증 결과를 구분한다. [빠른 소개](./Project_Intro.md)와 [디자인 노트](./DESIGN.md)를 참고한다.

## 1. 문서 목적과 범위

YEONSIK GitHub 프로필 README 저장소의 구조·결정·검증 방법을 설명한다. 프로필이 소개하는 제품의 기능과 검증은 각 제품 저장소의 문서가 원본이다.

- 조사 범위: 계정 `Yeon-sik`의 공개 저장소와 기본 브랜치, 그리고 명시한 열린 PR.
- 비공개 저장소는 제품 이름·역할·공개 여부·개발 상태만 프로필에 넣는다. 저장소 경로·링크·설명·코드·계약 상세는 넣지 않는다(2026-12-19부터; 이전에는 언급하지 않았다).
- 미병합 branch, 사용자 미커밋 작업과 명시하지 않은 운영 검증은 기능 완료 근거에 포함하지 않는다.

## 2. 시스템 아키텍처

```text
assets/mascot/original.png ─> scripts/generate-mascot.py ─┬─> assets/mascot/*.svg (단독 LED 진돗개 에셋)
                              (Pillow·NumPy, 로컬 실행)    └─> assets/mascot/led-grid-*.json (점별 밝기·색조 + 색표)
                                                                 │ mascot.grid로 읽음
registry/products.json ─┐ (생태계 제품·관계)                    v
data/profile.json ──────┤
data/pixel-font.json ───┴─> scripts/generate-profile.py ─┬─> assets/hero-*.svg (마스코트 + 로고 LED 보드 + 터미널, 한 타임라인)
                         (시드 고정, 표준 라이브러리)      ├─> assets/ecosystem-*.svg (SOMA → COTEK → 분야별 앱, 공개 여부·상태, 소속·파생·데이터 흐름 선)
                                                          └─> README.md의 profile:hero / ecosystem 블록 (공개 저장소만 링크)
README.md ── <picture> 히어로·다이어그램 ─> GitHub가 테마·화면 폭에 맞는 SVG 선택
docs Intro / Detail ─> tracked validator / dry run ─> canonical main + guarded dispatch ─> Notion mirror
```

README에는 위에서부터 다음 두 그림과 저장소 링크 한 줄만 있다. 설명 문단과 표는 두지 않는다.

1. 히어로: 왼쪽 진돗개 마스코트와 오른쪽 `YEONSIK` 로고가 한 격자로 놓인 LED 보드 + 터미널
2. SOMA 생태계 아키텍처 다이어그램 (SOMA → COTEK → 분야별 앱, 공개 여부·개발 상태 구분)

마스코트 변환기 `scripts/generate-mascot.py`는 `assets/mascot/original.png`(COTEK 앱 아이콘 원본)를 LED 도트 매트릭스 SVG 시안, 해상도별 격자 데이터(`led-grid-{64,96,128}.json`), `previews/` 비교 이미지로 바꾼다. Pillow·NumPy가 필요해 프로필 생성기와 분리했다. 프로필 생성기는 `profile.json`의 `mascot.grid`가 가리키는 격자 JSON을 읽어 로고와 같은 보드에 칠한다. 자세한 내용은 [디자인 노트](./DESIGN.md) 4장과 9장에 있다.

## 3. 데이터 모델과 불변식

- 생태계 제품은 `registry/products.json` 하나에만 있다. 항목은 `tier`(hub/integration/domain/utility), `visibility`(public/private, 계획 단계는 null), `status`(active/in_development/planned), `showcase`를 가진다. 공개 여부와 개발 상태는 독립된 필드다.
- 공개 제품만 `repo`·`evidence`·`platforms`를 가질 수 있다. 비공개·계획 제품에 넣으면 생성이 실패한다. 관계의 근거 링크도 공개로 등록된 저장소 안이어야 하며, 비공개 코드에서만 확인한 관계는 링크 없이 둔다.
- 열린 PR에만 있는 사실(COTEK 리브랜드)은 `note`로 "rebrand in review"를 표시한다.
- COTEK과 L2 앱의 관계는 소속(통합 계층)이며 실행 의존성으로 그리지 않는다. 소속은 `tier`에서 자동으로 나오고 화살표 없는 점선으로 그린다.
- 앱 사이 관계(`relations`)는 종류(`data`/`derived`), 방향(`forward`/`both`), 구현 여부(`implemented`/`planned`), 짧은 라벨, 일부 미구현 범위(`planned_label`), 선택적 공개 근거를 가진다. 같은 줄의 이웃이 아닌 관계는 카드 위 아치로, 줄이 다른 관계는 곧은 세로선이나 통로를 따라 꺾인 선으로 그린다. utility 카드의 가로 범위는 `design.diagram.utility_rows`에서 정한다. 종류마다 선 모양이 다르고 범례에 나온다.
- 관계의 방향과 구현 여부는 각 저장소 기본 브랜치 코드로 확인한다. 2026-12-19 확인 결과와 근거는 [디자인 노트](./DESIGN.md) 10장에 있다.
- 터미널 문구(`terminal.blocks`)는 데스크톱·모바일이 같은 줄을 쓰며, 한 줄이 모바일 45열을 넘으면 생성이 실패한다.
- 저장소 링크는 현재 이름을 쓰고 리다이렉트에 의존하지 않는다. 기술 식별자·계약 이름은 브랜드명으로 바꾸지 않는다.
- 사용자 수·성능·정확도·수익을 근거 없이 추가하지 않는다. 개인 연락처·credential·local path를 넣지 않는다.

## 4. 핵심 기술 의사결정

### 결정 1. 히어로와 터미널을 한 SVG에 통합

별도 이미지는 로딩·캐시 시점이 달라 연출이 어긋난다. 한 SVG의 CSS 애니메이션은 같은 문서 타임라인을 공유한다. 클릭할 저장소 링크는 다이어그램 아래 Markdown 한 줄로 둔다.

### 결정 2. 기본 상태를 최종 상태로

애니메이션은 시작 전만 숨기고(`fill-mode: both`) 속성값 자체는 완성 화면이다. 애니메이션 미지원·reduced motion 환경도 최종 화면을 본다. 단계형 애니메이션은 `steps(n, start)`로 활성 구간 안에서 최종 값에 도달시켜, `<img>` 렌더링에서 마지막 프레임이 다시 그려지지 않는 문제를 피한다.

### 결정 3. 데이터와 표현 분리, 결정적 생성

제품 정보를 바꿀 때 SVG 요소를 직접 고치지 않는다. 생성기는 시계·네트워크·외부 폰트를 쓰지 않고, 마스코트 점등의 난수는 seed를 고정해 같은 입력에서 같은 바이트를 만든다. 동적 통계용 GitHub Actions·외부 서버는 두지 않는다.

### 결정 4. 원본 마스코트와 로고를 한 LED 보드로

공개 저장소 `Yeon-sik/COTEK`의 YEONSIK 앱 아이콘(흰색 진돗개 픽셀아트)을 마스코트로 쓴다.

- **처음:** 히어로 보드 안의 30 x 36 격자에 손으로 다시 그렸다. 그 크기로 자동 축소하면 귀·주둥이가 뭉개졌기 때문이다.
- **다음:** 원본을 104 x 128 LED 격자로 직접 변환해 README 맨 위 별도 패널로 옮겼다. 그 아래 히어로 보드에는 로고만 남겼다. 두 그림의 격자 간격이 달라(화면상 약 3.7px와 5.5px) 서로 다른 판처럼 보였다.
- **지금:** 원본에서 변환한 52 x 64 격자를 로고와 같은 236 x 68 보드에 놓았다. 왼쪽이 마스코트, 오른쪽이 2배 크기 로고(높이 32셀)이고, 셀 간격과 점 크기가 같아 GitHub 컨트리뷰션 그래프처럼 하나의 도트판으로 보인다. 마스코트가 먼저 켜지고 로고가 뒤따른다. 한 줄에 놓으면 보드가 README 폭에 맞춰 줄어드므로, 64행은 격자가 또렷하면서 개의 눈·코·입선이 남는 절충이다. 96·128행 격자도 함께 생성해 `mascot.grid`만 바꾸면 된다.

손그림 픽셀 맵은 커밋 `4282ad9`까지의 이력에 남아 있다.

### 결정 5. 글을 줄이고 그림만 남김

처음 개편본은 About·연동 제품 상세·기술 스택·개발 원칙·선별 프로젝트를 모두 Markdown으로 담고, 히어로도 노이즈·흩어진 픽셀 수렴·6개 명령 로그를 보여 줬다. 검토 결과 프로필이 너무 복잡하다는 판단에 따라 히어로는 점등 스윕 한 번과 2개 명령으로, 본문은 SOMA 다이어그램 하나로 줄였다. 이전 내용은 커밋 `5ee607d`의 Git 이력에 남아 있다.

## 5. 테스트와 검증 전략

| 검사 | 결과 | 근거·환경과 한계 |
| --- | --- | --- |
| 재현성·유효성 | 통과 | `python scripts/generate-profile.py --check`: 8개 결과물 일치, SVG XML 파싱, `<script>`·`foreignObject`·외부 URL 없음. `generate-mascot.py --check`: 마스코트 SVG·격자 JSON 17개 일치. |
| 애니메이션 순서 | 확인 | Chromium(Claude 앱 내장 브라우저)에서 README 폭 830px의 `<img>`를 다시 불러와 0–4초를 캡처. 마스코트 깜빡임 → 웨이브·수렴 → 로고 스윕 → 터미널 순서. 유한 애니메이션 종료 3.66초. |
| `<img>` 렌더링 | 확인 | `<img>` 문맥에서 다크·라이트·모바일(340px) 최종 화면과 `hero-static.svg`가 같은 그림임을 눈으로 확인. |
| reduced motion | 이번 변경에서 미확인 | 규칙(`prefers-reduced-motion`에서 모든 애니메이션 끔)은 이전과 같다. 이전 버전에서는 애니메이션 0개·첫 프레임 최종 화면을 확인했다. |
| 생태계 다이어그램 | 확인 | 2026-12-19 Chromium에서 README 폭 830px의 다크·라이트 렌더링 확인. 레지스트리 검증이 비공개 항목의 `repo`·`evidence`, 비공개 저장소를 가리키는 근거, 저장소 없는 공개 항목, 계획 항목의 저장소, 잘못된 상태 값을 거부하고, 새 비공개 앱 추가·`showcase: false`는 통과함을 확인. README 링크 4개와 근거 링크 7개가 비로그인 HTTP 200. 관계 검증(알 수 없는 종류, 양방향 파생, 라벨 없는 데이터 흐름, 비공개 근거, 계획 앱과의 구현 관계, 계획 관계의 `planned_label`, 중복 쌍, SOMA 끝점), 배치 검증(일부 겹치는 아치, `utility_rows` 누락, 겹치는 utility 카드, 선 교차)이 거부됨을 확인. domain 앱 6개는 카드 폭 부족으로 거부된다(알려진 한계). 비공개 저장소 3개는 비로그인 404라 링크하지 않음. |
| 링크·공개 여부 | 확인 | README의 외부 링크 HTTP 상태와 언급한 저장소의 공개 여부를 조회. |
| 미검증 | 남음 | Safari·Firefox, GitHub 모바일 앱, 실제 휴대폰 화면, 병합 후 프로필 페이지. |

이번 문서 변경의 순차 검증 명령은 다음과 같다.

```text
python scripts/generate-mascot.py --check      # Pillow·NumPy 필요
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
- COTEK의 SOMA 리브랜드 PR이 병합되면 `note`를 지운다. 제품 이름·공개 여부·상태·관계가 바뀌면 `registry/products.json`과 감사 날짜를 함께 갱신한다. 비공개 앱의 상태는 프로필 저장소에서 자동 확인되지 않으므로 사람이 갱신한다.
- 생태계 다이어그램은 모바일에서 글자가 작고, README에 같은 정보를 담은 본문이 없다. 필요하면 세로형 모바일 변형을 추가한다.
- Safari·Firefox와 GitHub 모바일 앱 렌더링은 직접 확인하지 않았다.

## 8. 근거와 관련 문서

- [Project Intro](./Project_Intro.md)
- [디자인 노트](./DESIGN.md)
- [생태계 레지스트리](../registry/products.json)
- [프로필 데이터](../data/profile.json)
- [README](../README.md)
