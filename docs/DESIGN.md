# YEONSIK 프로필 디자인 노트

GitHub 프로필 README(`Yeon-sik/Yeon-sik`)의 브랜드·애니메이션·생성 구조를 설명한다. 생태계 제품 정보는 [`registry/products.json`](../registry/products.json), 그 밖의 프로필 정보는 [`data/profile.json`](../data/profile.json), 시각 표현은 [`scripts/generate-profile.py`](../scripts/generate-profile.py)가 소유한다. README와 SVG를 손으로 고치지 않고 데이터를 고친 뒤 다시 생성한다.

## 1. 방향

- **그림 두 장으로 끝나는 프로필.** README는 위에서부터 다음 두 그림과 저장소 링크 한 줄만 둔다. 설명 문단·표·배지·통계 카드는 두지 않는다.
  1. LED 히어로: 진돗개 마스코트와 `YEONSIK` 로고가 한 줄로 놓인 LED 보드 하나 + 짧은 터미널 로그
  2. SOMA 생태계 아키텍처 다이어그램 (SOMA → COTEK → 분야별 앱, 공개 여부·개발 상태 표시)
- **Retro-futuristic terminal × LED dot matrix.**
  - 마스코트와 로고는 같은 격자 간격·같은 점 크기를 쓰는 하나의 큰 도트판이다. GitHub 컨트리뷰션 그래프처럼 꺼진 점이 보드 전체를 채우고, 켜진 점이 그림과 글자를 만든다.
  - 왼쪽의 진돗개(원본 앱 아이콘에서 변환)가 무작위 점등과 스캔 웨이브를 거쳐 먼저 나타난다.
  - 그 뒤 오른쪽의 `YEONSIK` 로고가 왼쪽에서 오른쪽으로 한 번 켜진다.
  - 같은 SVG 안의 터미널이 두 줄을 출력한 뒤 멈춘다.
- **절제.** 네온 glow·그라데이션·이모지를 쓰지 않는다. 강조색은 마젠타 하나다.
- **근거 우선.** 다이어그램의 계층·역할은 SOMA 제품 레지스트리(정책 v2)를, 공개 여부는 GitHub 저장소 목록을, 앱 사이 관계의 방향·구현 여부는 각 저장소 코드를 따른다(근거 링크는 공개 저장소만). 열린 PR은 "in review"로만 표시한다.

## 2. 파일 구조

```text
README.md                  profile:* 마커 안의 생성 블록 (hero, ecosystem)
registry/products.json     SOMA 생태계 제품·계층·공개 여부·개발 상태·노출 여부·앱 사이 관계 (다이어그램과 README 링크의 단일 소스)
data/profile.json          마스코트 격자 경로·터미널 문구·디자인 토큰·다이어그램 레이아웃·모션 타이밍
data/pixel-font.json       LED 로고 비트맵 폰트 (16행)
scripts/generate-profile.py  결정적 생성기 (Python 표준 라이브러리만 사용)
assets/hero-{dark,light}.svg          데스크톱 히어로 (애니메이션)
assets/hero-mobile-{dark,light}.svg   600px 이하 화면용 히어로 (애니메이션)
assets/hero-static.svg                애니메이션 없는 최종 프레임 (img 기본값)
assets/ecosystem-{dark,light}.svg     SOMA 생태계 아키텍처 다이어그램 (정적, 10장)
assets/mascot/                        원본 진돗개 이미지, LED 도트 매트릭스 변환본(SVG), 히어로 보드가 읽는 격자 데이터 led-grid-{64,96,128}.json (9장 참고)
scripts/generate-mascot.py            마스코트 변환기 (Pillow·NumPy, scripts/requirements-mascot.txt)
previews/                             마스코트 비교 이미지·애니메이션 GIF
```

외부 폰트·아이콘·CDN·API·GitHub Actions에 의존하지 않는다. 텍스트는 시스템 monospace 폰트를 쓰며 각 텍스트 조각에 `textLength`를 지정해 어떤 폰트에서도 0.6em 격자에 맞춘다.

## 3. 컬러 토큰

| 토큰 | Dark | Light | 용도 |
| --- | --- | --- | --- |
| `primary` | `#FF00FF` | `#E000E0` | 커서, 다이어그램 SOMA 프레임 |
| `accent_text` | `#FF00FF` | `#C000C0` | 작은 강조 텍스트 (밝은 배경에서 4.5:1 이상) |
| `bg` | `#0D1117` | `#FFFFFF` | 페이지 배경 |
| `surface` | `#161B22` | `#F6F8FA` | 터미널 창, 다이어그램 프레임 |
| `text` | `#E6EDF3` | `#1F2328` | 본문 |
| `muted` | `#8B949E` | `#59636E` | 보조 텍스트 |
| `border` | `#30363D` | `#D1D9E0` | 테두리 |

Dark 값은 브랜드 지정 팔레트를 그대로 쓴다. Light 값은 같은 역할을 GitHub light 배경에 맞춰 파생했다. `#FF00FF`는 흰 배경에서 대비가 약 3:1이라, 밝은 테마의 작은 글자는 `#C000C0`(약 5:1)를 쓴다.

LED 보드는 두 테마에서 같은 어두운 전광판이다(흰 진돗개는 밝은 패널에서 보이지 않는다). 보드 색은 테마 토큰이 아니라 다음 값을 쓴다.

| 값 | 색 | 출처 |
| --- | --- | --- |
| 패널 | `#050608` | 마스코트 격자 JSON의 `panel` (`generate-mascot.py` `CONFIG["svg"]`) |
| 꺼진 점 | `#15181E` | 마스코트 격자 JSON의 `off`. 마스코트 밝기 단계가 이 색에서 출발하므로 같은 값을 써야 한다 |
| 로고 | `#FF00FF` | `profile.json` → `design.board.logo` |

## 4. LED 보드: 마스코트 + 로고

히어로 보드는 마스코트와 로고를 한 격자에 그린 236 x 68 셀 도트판이다.

```text
| 2 | 마스코트 52 x 64 | 8 | 로고 170 x 32 (세로 가운데) | 2 + 2 |   ← 셀 단위, 위아래 여백 2셀
```

- **격자 하나.** 마스코트와 로고는 같은 셀 간격(8)과 점 크기(7)를 쓴다. 꺼진 점은 `<pattern>` 한 장으로 보드 전체에 깔고, 켜진 점만 밝기·색이 같은 것끼리 하나의 `<path>`에 독립된 정사각형 sub-path로 모은다.
- **마스코트.** `profile.json`의 `mascot.grid`가 가리키는 `assets/mascot/led-grid-64.json`을 읽는다. 마스코트 생성기가 원본 앱 아이콘에서 만든 hybrid 시안의 52 x 64 격자이며, 점마다 밝기(24단계)와 색조(3단계)를 담고 각 단계의 색 팔레트도 함께 들어 있다. 프로필 생성기는 이 값을 그대로 칠하므로 Pillow·NumPy 없이 동작한다.
- **로고.** `YEONSIK`를 `pixel-font.json`의 글꼴(획 3셀, 높이 16셀, 폭 85셀)로 래스터화한 뒤 `logo_scale` 2배(글꼴 1픽셀 = 2 x 2 셀)로 키운다. 그래서 획 6셀, 높이 32셀(마스코트 높이의 절반), 폭 170셀이고, 보드 세로 가운데에 놓인다.
- **여백.** 마스코트 크롭에는 개 왼쪽에 꺼진 열이 2개 있다. 같은 수의 열을 로고 오른쪽에 더해 개와 로고가 보드 좌우 끝에서 같은 거리에 놓인다.
- **해상도 선택.** 한 줄에 놓으면 보드가 README 폭(약 830px)에 맞춰 줄어든다. 236열이면 화면상 셀 간격이 약 3.3px라 격자가 또렷하다. 96행(262열, 약 3.1px)은 개가 더 정밀하지만 로고가 보드 높이의 1/3로 작아지고, 128행은 격자가 질감으로 뭉개진다. 32행은 컨트리뷰션 그래프처럼 굵지만 개를 알아보기 어렵다. 그래서 64행을 골랐다. `mascot.grid`를 `led-grid-96.json`으로 바꾸면 바로 96행 보드가 된다.
- **좌표.** 보드는 자기 단위(셀 간격 8)로 그리고 `<g transform="scale(…)">`로 레이아웃 폭(데스크톱 1152, 모바일 584)에 맞춘다.
- 예전 히어로의 로고 전용 140 x 24 보드와, README 맨 위에 따로 있던 마스코트 이미지(`assets/mascot/dot-matrix-animated.svg`, 폭 400)는 이 보드 하나로 합쳤다. 마스코트 SVG 파일들은 단독 에셋으로 계속 생성한다.
- 예전 히어로 왼쪽의 30 x 36 손그림 픽셀 마스코트(`data/mascot.txt`)는 지웠다. 커밋 `4282ad9`까지의 Git 이력에 남아 있다.

## 5. 애니메이션 타임라인

하나의 SVG 안에서 마스코트·로고·터미널이 같은 문서 타임라인을 공유하므로 로딩·캐시 시점이 달라도 순서가 어긋나지 않는다. 마스코트가 먼저, 로고가 그다음, 터미널이 마지막이다.

| 시간 (s) | 단계 | 구현 |
| --- | --- | --- |
| 0.00–0.20 | 전원 | 패널과 꺼진 도트 격자가 나타난다(`in`) |
| 0.20–1.30 | 마스코트 불규칙 점등 | 마스코트 영역 안에서만 무작위 점 묶음 48개가 각자 0.22초씩 깜빡인다(`nz`). 로고 쪽은 어둡게 남는다 |
| 0.62–1.20 | 마스코트 스캔 웨이브 | 개의 점이 왼쪽→오른쪽(약간 아래로 기운) 파면을 따라 0.08초에 켜진다. 점마다 0–0.14초 무작위 지연과 무작위 시작 밝기(최대·75%·50%·30%)가 있다 |
| 1.20–1.80 | 마스코트 수렴 | 모든 점의 색이 시작 밝기에서 원본 명암의 최종 밝기로 선형 보간된다 |
| 1.70–2.46 | 로고 스윕 | 로고 셀이 자기 열에 스윕이 닿는 순간(1.7–2.3초) 0.16초 동안 켜진다. 열 위치만으로 지연이 정해진다 |
| 2.30–3.66 | 터미널 | 창이 나타나고(2.3초) 명령 2개는 글자 단위로 타이핑(`ty`, ≤0.4s), 출력은 줄 단위로 한 번에 인쇄(`p`) |
| 3.66– | 정지 | 모든 내용 유지. 마지막 프롬프트의 커서만 깜빡인다 |

프로필 전체가 사라졌다 다시 나타나는 반복은 없다. 마스코트 단계의 무작위 값은 seed `20261216`의 `random.Random`으로 고정해 같은 입력이면 같은 SVG가 나온다. 시간 값은 모두 `profile.json` → `design.motion`에 있다(마스코트 단계는 `motion.mascot`).

## 6. 견고성 규칙

- **기본 상태가 최종 상태다.** 모든 요소의 속성값은 완성 화면이고, 애니메이션은 `animation-fill-mode: both`로 시작 전만 숨긴다. CSS 애니메이션을 지원하지 않는 환경은 최종 화면을 그대로 본다. 마스코트의 깜빡이는 점은 `opacity="0"` 속성을 가져 CSS가 없으면 보이지 않는다.
- **reduced motion.** SVG 내부 `@media (prefers-reduced-motion: reduce)`가 모든 애니메이션을 끄므로 첫 프레임부터 최종 화면이다.
- **정적 fallback.** `hero-static.svg`는 스타일·애니메이션이 없는 최종 프레임이며 `<picture>`의 `<img>` 기본값이다.
- **after-phase에 기대지 않는다.** 단계형 애니메이션은 `steps(n, start)`를 써서 활성 구간 안에서 최종 값에 도달한다. Chrome의 `<img>` SVG 렌더링에서 `steps(n, end)`의 마지막 프레임이 다시 그려지지 않아 명령의 마지막 글자가 잘리던 문제를 이렇게 막았다.
- **금지 요소.** `<script>`, `foreignObject`, 외부 URL 참조, `@import`를 생성기 검사가 거부한다.

## 7. 테마·화면 크기 전달

README는 `<picture>`로 네 가지 히어로 중 하나를 고른다. 네 파일의 LED 보드는 같고, 테마는 터미널 창 색만 바꾼다. LED 패널(`#050608`)은 라이트 모드에서도 어두운 전광판으로 보이는 것이 의도다.

```html
<source media="(max-width: 600px) and (prefers-color-scheme: dark)"  srcset="./assets/hero-mobile-dark.svg">
<source media="(max-width: 600px) and (prefers-color-scheme: light)" srcset="./assets/hero-mobile-light.svg">
<source media="(prefers-color-scheme: dark)"  srcset="./assets/hero-dark.svg">
<source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.svg">
<img src="./assets/hero-static.svg" ...>
```

데스크톱 히어로(1200px 폭)는 터미널 글자를 26px로 그려 README 폭(약 800px)에서 다이어그램 글자와 비슷한 약 17px로 보인다. 모바일 히어로(616px 폭)는 같은 터미널을 390px 화면에서 약 11px로 보여 준다. 두 레이아웃의 LED 보드는 같은 236 x 68 격자를 폭에 맞춰 줄인 것이라, 모바일에서는 셀 간격이 약 1.3px로 작아져 격자보다 그림으로 읽힌다. 터미널 한 줄은 모바일 기준 45열을 넘으면 생성이 실패한다. 다이어그램은 1000px 폭 하나이며 README 폭에 맞춰 줄어든다(약 830px에서 카드 역할 글자가 약 12.5px).

## 8. 수정 방법

| 바꾸려는 것 | 수정 위치 |
| --- | --- |
| 터미널 문구 | `profile.json` → `terminal.blocks` (모바일 45열 초과 시 생성 실패) |
| 생태계 제품 추가·상태 변경 | `registry/products.json` → `products` (10장). 좌표는 필요 없다 |
| 앱 사이 관계 | `registry/products.json` → `relations` (선 종류·경로는 자동 계산, 10장) |
| 다이어그램 크기·간격 | `profile.json` → `design.diagram` |
| 색 | `profile.json` → `design.themes` |
| 속도·타이밍 | `profile.json` → `design.motion` |
| 로고 | `identity.brand` (필요한 글리프가 `pixel-font.json`에 없으면 생성 실패). 크기·색은 `design.board.logo_scale`, `logo` |
| 보드 배치 | `profile.json` → `design.board` (`margin`, `gap`, 셀 간격 `pitch`, 점 크기 `dot`) |
| 마스코트 | 해상도는 `profile.json` → `mascot.grid` (`led-grid-64/96/128.json`). 그림 자체는 `scripts/generate-mascot.py`로 다시 만든다(9장) |

수정 후:

```powershell
python scripts/generate-profile.py
python scripts/generate-profile.py --check
```

`--check`는 아무것도 쓰지 않고 SVG XML 유효성, 금지 요소, 결과물이 데이터와 일치하는지를 검사한다. 같은 입력은 항상 같은 바이트를 만든다(무작위·시계·네트워크 미사용).

이전의 긴 README(About·연동 제품 상세·기술 스택·개발 원칙·선별 프로젝트)와 그 데이터는 커밋 `5ee607d`의 Git 이력에 남아 있다.

## 9. 마스코트 LED 도트 매트릭스

히어로 보드 왼쪽의 진돗개는 원본 앱 아이콘을 LED 도트 매트릭스로 직접 변환한 것이다. 예전에는 히어로 보드 안에 손으로 다시 그린 30 x 36 픽셀 맵을 썼다.

### 원본

- `assets/mascot/original.png`는 공개 저장소 `Yeon-sik/COTEK`의 `app-icon.png`(커밋 `d315f7e`, 1024 x 1024)를 바이트 그대로 복사한 것이다. 이 파일의 유일한 버전이며 메타데이터 청크가 없다.
- GitHub 프로필 avatar(460 x 460)는 같은 그림의 축소본이다. 프로필 저장소의 Git 이력에는 래스터 진돗개 이미지가 없었다.

### 변환 파이프라인

`scripts/generate-mascot.py`가 원본 픽셀만으로 변환한다. 마스코트를 새로 그리거나 도형으로 바꾸지 않는다.

1. 원본 로드
2. 배경 분리
   - 마젠타 하늘·구름·반짝이는 R−G > 45이고 R ≥ B−12다. 이미지 테두리에서 이 색만 따라 flood fill해 배경을 찾는다.
   - 털(흰색·라벤더, B ≥ R)과 검은 외곽선에서 멈춘다.
   - 이마가 포함된 연결 영역만 개로 남겨 떨어진 반짝이를 지운다.
3. 개의 경계 상자에 3% 여백을 둔 크롭. 비율을 유지하므로 열 수는 행 수 x 0.81이다.
4. 휘도 추출(Rec.709)
5. 톤 조정
   - 개 영역의 1–99.6 백분위로 늘인 뒤 감마 1.8을 적용해 밝은 털의 음영을 벌린다.
   - 격자에서 3 x 3 언샤프(0.6)를 적용한다.
6. 박스 평균 리샘플링
   - 배경을 0으로 두고 평균해 윤곽이 실제 투영처럼 부드럽게 끊긴다.
   - 행 수는 64, 96, 128이고 열 수는 52, 78, 104다.
7. 밝기 양자화: 꺼짐 + 23단계(24레벨)
8. LED 셀
   - 셀 간격 8, 점 7(간격 12.5%)의 정사각형이다. 꺼진 점은 `<pattern>` 한 장으로 깐다.
   - 켜진 점은 밝기·색이 같은 것끼리 하나의 `<path>`에 독립된 정사각형 sub-path로 모은다.
9. SVG

### 색상 시안

| 시안 | 표현 |
| --- | --- |
| magenta | `#FF00FF` 한 색의 23단계 밝기 |
| white | 흰색 LED 23단계. 원래의 흰 진돗개 |
| hybrid | 흰색 LED 위에, 원본에서 채도가 높은 분홍·마젠타 부분(귀 안쪽, 눈, 이름표)만 흰색–마젠타 3단계 색조로 남긴다. 색조가 있는 점은 휘도 대신 최대 채널 값으로 밝기를 정해 마젠타 눈이 회색으로 죽지 않는다 |

9개 시안은 `assets/mascot/variants/dot-matrix-{magenta,white,hybrid}-{64,96,128}.svg`에 모두 보존한다. `previews/mascot-comparison.png`에서 원본·배경 분리·휘도 단계와 함께 비교할 수 있다.

### 선정

색은 **hybrid**를 골랐다. 단독 마스코트 SVG(`assets/mascot/dot-matrix-static.svg`, `dot-matrix-animated.svg`)는 hybrid · 104 x 128이다. 히어로 보드는 로고와 한 줄에 놓기 위해 같은 hybrid의 52 x 64 격자(`led-grid-64.json`)를 쓴다(4장).

- 원본의 색 정체성(흰 털, 분홍 귀, 마젠타 눈·이름표)을 가장 많이 유지한다.
- 128행은 눈매, 눈 옆 선, 코 형태, 입선이 원본과 가장 가깝다.
- 64행은 작은 크기에서 8-bit 스프라이트처럼 보인다.

표시 크기에 따른 차이:
- 약 320px 이하에서는 128행의 도트 결이 거의 사라져 사진처럼 보인다. 도트감을 우선하면 96행이 낫다.
- 460px 이상에서는 128행이 고밀도 전광판처럼 보인다.

선정 조건은 `CONFIG["selected"]` 한 줄로 바꾼다.

### 조정 기록

| 바꾼 것 | 결과 | 결정 |
| --- | --- | --- |
| 감마 1.25 / 1.55 / 1.9 | 1.9에서 볼·얼굴 윤곽 음영이 가장 입체적 | 1.8 |
| 밝기 16 / 24 / 32 레벨 | 표시 크기에서 차이가 거의 없음 | 24 (요구 16 이상) |
| 언샤프 0 / 0.45 / 0.9 | 0.9는 코 주변에 밝은 테가 생김 | 0.6 |
| 점 7 / 6 (간격 12.5% / 25%) | 25%는 격자가 그림을 압도 | 7 |
| 패널 `#000` / `#0D1117` / `#050608` | GitHub 다크 배경색은 꺼진 점이 배경에 묻힘 (`previews/mascot-backgrounds.png`) | `#050608` |
| hybrid 귀 색조 | 원본 귀는 분홍(249,91,165). 전체 마젠타는 과함 | 채도 0.30–0.85 구간을 3단계로 |
| `shape-rendering: crispEdges` | 축소 표시에서 간격이 1px/0px로 불균일 | 기본 안티앨리어싱 |

### 애니메이션

아래는 단독 에셋 `dot-matrix-animated.svg`(104 x 128)의 기록이다. 히어로 보드는 같은 단계(불규칙 점등 → 스캔 웨이브 → 수렴)를 `generate-profile.py`가 64행 격자에 다시 적용하며, 시간 값은 `profile.json` → `design.motion.mascot`에 있다(5장).

`dot-matrix-animated.svg`는 CSS 애니메이션만 쓴다(JavaScript·SMIL 없음). 켜지는 점 7,386개를 870개 묶음으로 나눈다. 묶음마다 점등 시각·시작 밝기·최종 밝기가 따로 있다. 깜빡이는 점은 48묶음, 4,208개다. 전체 opacity만 바꾸지 않는다. 난수는 seed `20261216`으로 고정한다.

| 시간 (s) | 단계 | 구현 |
| --- | --- | --- |
| 0.00–0.20 | 꺼진 도트판 | 꺼진 점 격자만 보인다 |
| 0.20–0.60 | 불규칙 점등 | 보드 전체의 무작위 점 묶음이 0.24–1.29초 사이에 각자 0.22초씩 깜빡인다(`nz`). 뒤로 갈수록 잦아지고 수렴 단계 직후 사라진다 |
| 0.60–1.20 | 스캔 웨이브 + 무작위 점등 | 개의 점이 0.62–1.12초에 왼쪽→오른쪽(약간 아래로 기운) 파면을 따라 켜진다. 점마다 0–0.14초 무작위 지연이 있고, 처음에는 무작위 밝기(최대·75%·50%·30%)로 켜진다 |
| 1.20–1.80 | 수렴 | 모든 점의 색이 시작 밝기에서 원본 명암의 최종 밝기로 선형 보간된다 |
| 1.80– | 유지 | 최종 이미지. 무한 반복 없음 |

- **최종 상태:** 기본 속성값이 최종 이미지다. 깜빡이는 점은 `opacity="0"` 속성을 가져 CSS가 없는 환경에서도 보이지 않는다.
- **reduced motion:** `prefers-reduced-motion: reduce`에서는 애니메이션 없이 최종 이미지다.
- **크기와 부하:** 애니메이션 SVG는 229 KiB(gzip 34 KiB), 정적 SVG는 96 KiB(gzip 9 KiB)다. Chromium에서 애니메이션 1,788개, 2초 동안 약 105fps로 재생됐다.

### 검증 방법과 한계

- Chromium(Playwright)에서 `<img>`로 실제 재생하며 프레임을 캡처했다. 최종 프레임은 reduced-motion 최종 이미지와 4픽셀만 다르다.
- `document.getAnimations()`로 일시정지 후 시간을 바꾸는 방식은 이 파일에서 쓸 수 없다. Chrome이 `fill` 애니메이션 path를 다시 그리지 않아 화면이 실제와 다르게 남는다. 계산된 스타일은 정상이었다.
- `previews/animation-preview.gif`는 생성기가 같은 타임라인을 Python으로 시뮬레이션해 그린다. 실제 재생 프레임과 대조해 일치를 확인했다.
- Safari·Firefox, GitHub camo 경유 표시는 확인하지 않았다.

### 다시 만들기

```powershell
python -m pip install -r scripts/requirements-mascot.txt
python scripts/generate-mascot.py --previews
python scripts/generate-mascot.py --check
```

같은 원본·설정·라이브러리 버전이면 같은 SVG 바이트가 나온다. 이 생성기는 Pillow·NumPy가 필요해 프로필 생성기(표준 라이브러리만 사용)와 분리했다. 결과 SVG는 커밋해 두므로 GitHub 표시에는 Python이 필요 없다.

### 히어로 보드 연결

마스코트 생성기는 선택한 색 시안의 격자를 해상도별로 `assets/mascot/led-grid-{64,96,128}.json`에 쓴다. 각 파일에는 점마다 밝기(base-36 한 글자, 0 = 꺼짐)와 색조(한 글자), 그리고 `palette[색조][밝기]` 색표가 들어 있다. `generate-profile.py`는 `profile.json`의 `mascot.grid`가 가리키는 파일을 읽어 히어로 보드에 칠한다.

마스코트 그림을 다시 만들면(`generate-mascot.py`) 격자 JSON이 바뀌므로 프로필 생성기도 다시 실행해야 한다. `python scripts/generate-profile.py --check`가 히어로가 낡았는지 알려 준다.

## 10. SOMA 생태계 다이어그램

`registry/products.json`이 다이어그램과 README 저장소 링크의 단일 소스다. 생성기가 카드 위치와 선 경로를 계산하므로 제품을 추가하거나 상태를 바꿀 때 좌표를 고치지 않는다. utility 줄만 `profile.json`의 `design.diagram.utility_rows`에서 위 카드 기준의 상대 위치로 정한다.

### 계층

| 줄 | `tier` | 제품 | 의미 |
| --- | --- | --- | --- |
| 맨 위 | `hub` | SOMA | 아키텍처·디자인·데이터 표준을 관리하는 중앙 허브. 마젠타 프레임(생태계 범위)의 윗변에 걸친다 |
| 프레임 안 1 | `integration` | COTEK | L1 개인 OS·서비스 통합 |
| 프레임 안 2 (점선 상자) | `domain` | Nutrition, TERON, LATO, TALA, LUCA | L2 분야별 앱. 모두 COTEK 통합 계층(점선 상자)에 속하지만 각자 독립 실행된다 |
| 프레임 안 3 | `utility` | PRIC, PARSE | 데이터 유틸리티 줄. 두 카드는 같은 폭이다. PRIC(상품·가격 참조 지점)는 LATO 아래 가운데, PARSE(영수증·성분표 추출)는 LUCA 아래에 놓인다 |

- domain 줄의 순서는 레지스트리 순서다. 파생 앱을 부모 왼쪽에 붙여 `Nutrition ← TERON`, `LATO ← TALA` 두 쌍으로 두고, 구매·가격 쪽 LUCA를 오른쪽 끝에 둔다.
- 같은 줄의 이웃끼리 관계는 카드 사이를 곧게 잇고, 간격은 선과 라벨이 들어가도록 넓어진다. 이웃이 아닌 관계(TERON → TALA, Nutrition → TALA)는 카드 위로 넘어가는 아치로 그리며, 감싸는 아치가 더 높다. 아치가 서로 일부만 겹치면 교차하므로 생성이 실패한다.
- utility 카드는 `{"id", "from": [위 카드 id, 폭 비율], "to": [...]}`로 양 끝을 정한다. 예: PRIC는 LATO 폭의 -15%~115%, PARSE는 LUCA 폭의 -30%~100%(둘 다 domain 카드 폭의 1.3배). 위아래 카드가 겹치고 사이에 다른 카드가 없으면 곧은 세로선으로 잇는다. 아니면 아래 카드 위쪽에서 올라가 통로(lane)를 따라 옆으로 간 뒤 대상 카드 아래로 들어간다. 선은 대상 순서대로 아래 카드를 떠나고, 같은 쪽에서는 먼 대상이 낮은 통로를 써서 서로 교차하지 않는다. 대상 카드에는 먼 쪽 끝으로 들어가되, 그 통로가 곧은 세로선을 가로지르거나 다른 화살촉과 28px 안으로 붙으면 다음 자리를 쓴다. 같은 줄 utility 카드가 겹치면 생성이 실패한다.
- 카드 폭은 domain 카드 5장이 1000px에 들어가는 크기라, domain 앱이 6개가 되면 "too wide" 오류가 난다. 그때는 `design.diagram.width`를 넓히거나 역할 문구를 줄인다.
- 프레임 캡션은 SOMA의 역할인 "shared architecture · design · data standards"다.

### COTEK은 실행 의존성이 아니다

- SOMA 정책은 "COTEK은 각 앱이 승인한 요약(projection)을 읽는다", "어느 앱도 다른 앱이 설치되어 있어야 핵심 기능이 동작하는 구조가 아니다"이다.
- 그래서 COTEK과 L2 앱의 소속은 L2 앱을 감싸는 흐린 점선 상자("COTEK layer")와 COTEK에서 내려오는 점선으로만 그리고, 화살표를 쓰지 않는다. 범례는 "COTEK layer · apps run on their own"이다. 소속은 `tier: domain`에서 자동으로 나오며 `relations`에 적지 않는다.
- PRIC·PARSE는 상자 밖에 둔다. 앱 사이 선이 상자 테두리를 지나는 것은 교차로 보지 않지만, 라벨은 테두리에 닿지 않게 놓는다.

### 관계 선

| 종류 | `relations` 값 | 선 | 뜻 |
| --- | --- | --- | --- |
| 소속 | (자동, `tier: domain`) | 흐린 점선 상자, 화살표 없음 | COTEK 통합 계층에 속한다. 실행 의존성이 아니다 |
| 파생 | `kind: derived` | 흐린 실선 + 속이 빈 삼각형 | `to` 앱이 `from` 앱에서 분리되었다 |
| 데이터 흐름 | `kind: data`, `direction: forward` | 마젠타 점선 + 채운 화살표 | `from` → `to`로 데이터가 간다 |
| 양방향 연계 | `kind: data`, `direction: both` | 마젠타 점선 + 양끝 화살표 | 두 앱이 서로의 데이터를 쓴다 |
| 미구현 | `status: planned` | 같은 선을 흐리게 + 라벨 끝 `PLANNED` | 계획만 있고 코드가 없다. 범례에 `PLANNED link`가 생긴다 |
| 일부 미구현 | `planned_label` | 구현된 선 그대로, 라벨 뒤에 흐린 굵은 글씨로 `· <범위> PLANNED` | 구현된 데이터 흐름 중 아직 없는 범위 |

- 같은 두 앱 사이에는 관계를 하나만 둔다(양방향은 `direction: both`). SOMA(hub)는 표준이라 관계의 끝이 될 수 없다.
- 계획 단계 앱이 끝에 있으면 관계도 `planned`여야 한다.
- 생성기는 모든 선의 교차와, 라벨이 카드·다른 라벨·다른 선(10px 이내)·상자 테두리·프레임과 겹치는지를 검사해 실패시킨다. 세로선 라벨은 선이 도착하는 위쪽 끝부터 아래로, 카드 바깥쪽 면을 먼저 시도해 빈자리에 놓는다.

### 관계 검증 (2026-12-19, 각 저장소 기본 브랜치 코드)

| 관계 | 그린 방향 | 코드에서 확인한 것 | 공개 근거 |
| --- | --- | --- | --- |
| TERON → Nutrition 파생 | PLANNED | Nutrition은 저장소가 없는 계획 앱. SOMA 정책이 TERON의 식단 기능(Diet Journal·영양 카탈로그)을 분리해 독립 앱으로 만들고, 검증된 전환 전까지 TERON이 식단 데이터의 주인이라고 정한다 | 없음(SOMA 비공개) |
| TERON → TALA `diet` | 단방향, 일부 PLANNED | TALA가 TERON 서버의 식사 기록을 읽기 전용으로 가져오고 TERON 백업 JSON도 읽는다. 상품 영양 정보도 TERON이 공개하는 영양 API에서 읽는다. 운동·신체 데이터를 TALA로 보내는 코드는 없어 `workouts · body PLANNED`로 표시했다. TALA가 TERON에 쓰는 코드는 없다 | 없음(TALA 비공개) |
| Nutrition → TALA `food intake` | PLANNED | Nutrition이 아직 없다 | — |
| PRIC → TERON `products · menus` | 단방향 | TERON이 PRIC의 상품 조회(product-read v1)와 식당 메뉴 조회 API를 읽기 전용으로 호출한다 | TERON `ProductReadV1Client.java` |
| PRIC → Nutrition `food products` | PLANNED | SOMA 정책상 Nutrition은 PRIC의 상품·식당·메뉴 ID를 참조할 예정. 구현 없음 | — |
| PRIC → TALA `supplements` | 단방향 | TALA가 영양제를 고를 때 PRIC 상품 조회 API로 검색하고 상품 이미지를 읽는다. PRIC가 TALA 데이터를 읽는 코드는 없다(PRIC 정보함은 수동 참조 링크만 둔다) | 없음(TALA 비공개) |
| TALA → LATO 파생 | 단방향 | LATO는 TALA 워크스페이스 안의 별도 앱으로, 수면 패키지를 공유하고 HealthTrace 수면 기록을 이전한다 | 없음(TALA 비공개) |
| PARSE → LUCA `receipts` | 단방향 | 사용자가 확인한 영수증만 CashOS 원장에 기록한다 | PARSE `CashOsReceiptGateway.kt` |
| PARSE → PRIC `purchases` | 단방향 | 영수증 품목을 가격 관측·상품 식별로 보낸다 | PARSE `PriceObservationGateway.kt` |
| PRIC ↔ LUCA `price · spend` | 양방향 | PRIC가 CashOS의 식당·메뉴·결제 금액을 읽기 전용으로 불러오고, LUCA는 영수증 품목·판매처를 PRIC 상품·판매처 화면으로 잇는다 | PRIC `cashos-client.ts` |

- PRIC의 실제 지원 범위: 상품·매장·식당·메뉴의 정체성(ID)과 가격, 영양제를 포함한 상품 검색, 병원·약국 장소. 상품 영양 성분 값은 PRIC가 아니라 TERON의 영양 API가 PRIC 상품 ID에 붙여 공개한다. 그래서 PRIC 카드 역할을 "Products · prices"로 적었다.
- 요청서와 다른 점: "TALA ↔ PRIC"는 코드상 PRIC → TALA 단방향이다. "TERON → TALA 운동·식단·신체" 중 운동·신체는 구현되지 않아 PLANNED로 표시했다.
- 코드에는 있지만 그리지 않은 연동: TERON → COTEK(운동 요약), PARSE → TERON(영양 성분표). 그리려면 `relations`에 추가한다.

### 카드 표현

| 상태 | 테두리 | 표시 | 링크 |
| --- | --- | --- | --- |
| `visibility: public` | 실선 | 오른쪽 위 바깥 링크 아이콘 | README 아래 링크 줄에 GitHub 링크 |
| `visibility: private` | 점선 | 오른쪽 위 자물쇠 | 없음 |
| `status: planned` | 흐린 점선(불투명도 0.6) | `PLANNED` | 없음 |

- 개발 상태는 카드 아래 줄에 따로 쓴다: `active`(채운 점), `in development`(빈 점), `PLANNED`(점선 원). 공개 여부(테두리)와 개발 상태(아래 줄)를 섞지 않는다.
- 각 카드에는 SVG `<title>`(이름·역할·공개 여부·상태)이 있고, 전체 `<desc>`와 README `alt`에도 같은 정보가 글로 들어간다.
- SVG가 `<img>`로 표시되므로 SVG 안의 링크는 GitHub에서 눌리지 않는다. 링크는 다이어그램 아래 Markdown 줄에 공개 저장소만 넣는다. 생성기의 금지 요소 검사도 SVG 안의 외부 `href`를 막는다.

### 필드

| 필드 | 값 | 비고 |
| --- | --- | --- |
| `id`, `name`, `role` | 문자열 | `aka`(옛 이름·가칭), `platforms`, `note`(카드 위 마젠타 메모)는 선택 |
| `tier` | `hub` / `integration` / `domain` / `utility` | `hub`는 정확히 1개, `integration`은 최대 1개 |
| `visibility` | `public` / `private` | `planned`이고 저장소가 없으면 `null` |
| `status` | `active` / `in_development` / `planned` | 개발 상태. 배포·릴리스 보증이 아니다 |
| `showcase` | `true` / `false` | `false`면 다이어그램과 README에서 뺀다 |
| `repo`, `evidence` | `Yeon-sik/<이름>`, 공개 URL | 공개 제품만. 비공개·계획 제품에 넣으면 생성이 실패한다 |

관계(`relations`)는 `from`, `to`, `kind`(`data`/`derived`), `direction`(`forward`/`both`, 기본 `forward`), `status`(`implemented`/`planned`), `label`(데이터 흐름은 필수), `planned_label`(구현된 데이터 흐름의 미구현 범위, 선택), `evidence`(선택)를 가진다. `evidence`는 레지스트리에 공개로 등록된 저장소 안이어야 하며, 비공개 코드에서만 확인한 관계는 링크 없이 둔다.

### 제품 추가·변경 예

```json
{"id": "NOVA", "name": "NOVA", "tier": "domain", "role": "Habits",
 "visibility": "private", "status": "in_development", "showcase": true}
```

1. `products`의 원하는 위치에 넣는다(같은 tier 안의 순서 = 화면 순서).
2. 공개로 바뀌면 `visibility`를 `public`으로 바꾸고 `repo`를 넣는다. 링크 줄에 자동으로 추가된다.
3. `python scripts/generate-profile.py`를 실행한다. 글자가 카드보다 길거나 비공개 항목에 링크가 있으면 이유와 함께 생성이 멈춘다.

### 현재 값의 근거 (2026-12-19)

| 제품 | 공개 여부 | 상태 | 근거 |
| --- | --- | --- | --- |
| SOMA | private | active | 정책·레지스트리·계약 저장소 |
| COTEK | public | active | 공개 저장소. 리브랜드 PR #53은 열린 상태라 "rebrand in review" |
| TERON | public | active | 공개 저장소 |
| TALA (HealthTrace) | private | active | 비공개 저장소, 기본 브랜치에 앱 기능 존재 |
| LATO | private | in development | TALA 저장소 안의 별도 앱. SOMA 로드맵의 LATO First 트랙 진행 중 |
| LUCA (CashOS) | private | active | 비공개 저장소, 기본 브랜치에 앱 기능 존재 |
| Nutrition | 저장소 없음 | planned | SOMA 정책 v2의 계획 제품(가칭, 공식 이름 미정) |
| PARSE | public | active | 공개 저장소 |
| PRIC (PriceTrace) | public | active | 공개 저장소, GitHub Pages 배포 |

## 11. 공개 정보 원칙

- 이 저장소는 공개다. 비공개 저장소는 제품 이름·역할·공개 여부·개발 상태만 적는다. 저장소 경로, 링크, 설명, 코드, 계약 상세, 인프라 정보는 적지 않는다. 생성기가 비공개 항목의 `repo`·`evidence`·`platforms`를 거부한다.
- 2026-12-19 이전에는 비공개 저장소를 아예 언급하지 않았다. SOMA 생태계 전체를 보여 주기 위해 위 범위로 바꿨다.
- 관계 라벨은 몇 단어의 일반 명칭(`meals`, `receipts`)만 쓴다. 계약 이름, 테이블, 파일 경로, 버전은 적지 않는다. 근거 링크는 공개 저장소 안만 허용한다.
- 저장소 링크는 리다이렉트가 아니라 현재 이름(`TERON`, `COTEK`, `PRIC`, `PARSE`)을 쓴다. `receipt.v2` 같은 기술 식별자·계약 이름은 브랜드명으로 바꾸지 않는다.
- 구현·테스트·실기기 확인·배포·열린 PR을 구분한다.
