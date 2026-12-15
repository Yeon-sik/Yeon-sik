# YEONSIK 프로필 디자인 노트

GitHub 프로필 README(`Yeon-sik/Yeon-sik`)의 브랜드·애니메이션·생성 구조를 설명한다. 사실 정보는 [`data/profile.json`](../data/profile.json), 시각 표현은 [`scripts/generate-profile.py`](../scripts/generate-profile.py)가 소유한다. README와 SVG를 손으로 고치지 않고 데이터를 고친 뒤 다시 생성한다.

## 1. 방향

- **그림 세 장으로 끝나는 프로필.** README는 위에서부터 다음 세 그림과 저장소 링크 한 줄만 둔다. 설명 문단·표·배지·통계 카드는 두지 않는다.
  1. 진돗개 마스코트 LED 패널
  2. LED 히어로(로고 + 짧은 터미널 로그)
  3. SOMA 생태계 다이어그램
- **Retro-futuristic terminal × LED dot matrix.**
  - 맨 위 패널에서 원본 앱 아이콘의 진돗개가 무작위 점등과 스캔 웨이브를 거쳐 나타난다.
  - 그 아래 LED 보드가 왼쪽에서 오른쪽으로 한 번 켜지며 `YEONSIK` 로고를 띄운다.
  - 같은 SVG 안의 터미널이 두 줄을 출력한 뒤 멈춘다.
- **절제.** 네온 glow·그라데이션·이모지를 쓰지 않는다. 강조색은 마젠타 하나다.
- **근거 우선.** 다이어그램의 소속·연동은 `profile.json`의 공개 근거 링크를 따른다. 열린 PR은 "in review"로만 표시한다.

## 2. 파일 구조

```text
README.md                  profile:* 마커 안의 생성 블록 (mascot, hero, ecosystem)
data/profile.json          마스코트 이미지 경로·터미널 문구·제품·연동·근거 링크·디자인 토큰·모션 타이밍 (유일한 편집 지점)
data/pixel-font.json       LED 로고 비트맵 폰트 (16행)
scripts/generate-profile.py  결정적 생성기 (Python 표준 라이브러리만 사용)
assets/hero-{dark,light}.svg          데스크톱 히어로 (애니메이션)
assets/hero-mobile-{dark,light}.svg   600px 이하 화면용 히어로 (애니메이션)
assets/hero-static.svg                애니메이션 없는 최종 프레임 (img 기본값)
assets/ecosystem-{dark,light}.svg     SOMA 소속·데이터 연동 다이어그램 (정적)
assets/mascot/                        원본 진돗개 이미지와 LED 도트 매트릭스 변환본. README 맨 위 이미지 (9장 참고)
scripts/generate-mascot.py            마스코트 변환기 (Pillow·NumPy, scripts/requirements-mascot.txt)
previews/                             마스코트 비교 이미지·애니메이션 GIF
```

외부 폰트·아이콘·CDN·API·GitHub Actions에 의존하지 않는다. 텍스트는 시스템 monospace 폰트를 쓰며 각 텍스트 조각에 `textLength`를 지정해 어떤 폰트에서도 0.6em 격자에 맞춘다.

## 3. 컬러 토큰

| 토큰 | Dark | Light | 용도 |
| --- | --- | --- | --- |
| `primary` | `#FF00FF` | `#E000E0` | LED 로고, 커서, 다이어그램 SOMA 프레임 |
| `accent_text` | `#FF00FF` | `#C000C0` | 작은 강조 텍스트 (밝은 배경에서 4.5:1 이상) |
| `bg` | `#0D1117` | `#FFFFFF` | 페이지 배경 |
| `surface` | `#161B22` | `#F6F8FA` | 터미널 창, 다이어그램 프레임 |
| `text` | `#E6EDF3` | `#1F2328` | 본문 |
| `muted` | `#8B949E` | `#59636E` | 보조 텍스트 |
| `border` | `#30363D` | `#D1D9E0` | 테두리 |
| `led_off` | `#161B22` | `#DFE4EA` | 꺼진 LED 도트 |

Dark 값은 브랜드 지정 팔레트를 그대로 쓴다. Light 값은 같은 역할을 GitHub light 배경에 맞춰 파생했다. `#FF00FF`는 흰 배경에서 대비가 약 3:1이라, 밝은 테마의 작은 글자는 `#C000C0`(약 5:1)를 쓴다.

## 4. LED 보드와 마스코트

- 히어로 보드는 140 x 24 셀 격자다. 꺼진 도트는 `<pattern>` 한 장으로 그리고, 켜지는 셀만 개별 `<rect>`로 둔다.
- 로고 `YEONSIK`는 `pixel-font.json`의 글꼴(획 3셀, 높이 16셀, 폭 85셀)로 래스터화해 보드 한가운데에 둔다. 위아래에 4셀씩 꺼진 줄이 남는다.
- 마스코트는 히어로 보드에서 빼고 README 맨 위의 별도 이미지로 옮겼다.
  - 이미지는 `assets/mascot/dot-matrix-animated.svg`이고, 원본 앱 아이콘에서 직접 변환한 104 x 128 LED 패널이다(9장).
  - 히어로 생성기는 이 파일을 그리지 않는다. `profile.json`의 `mascot.src`에 적힌 파일이 있는지 확인하고 README 블록만 만든다.
- 예전 히어로 왼쪽의 30 x 36 손그림 픽셀 마스코트(`data/mascot.txt`)는 지웠다. 커밋 `4282ad9`까지의 Git 이력에 남아 있다.

## 5. 애니메이션 타임라인

하나의 SVG 안에서 보드와 터미널이 같은 문서 타임라인을 공유하므로 로딩·캐시 시점이 달라도 어긋나지 않는다.

| 시간 (s) | 단계 | 구현 |
| --- | --- | --- |
| 0.00–0.40 | 전원 | 패널과 꺼진 도트 격자가 나타난다(`in`) |
| 0.30–1.20 | 점등 스윕 | 스윕은 보드 전체 폭을 0.3–1.2초에 지난다. 로고 셀은 자기 열에 스윕이 닿는 순간(0.48–1.02초) 0.16초 동안 켜진다. 열 위치만으로 지연이 정해지고 무작위 요소는 없다 |
| 1.30–2.74 | 터미널 | 명령 2개는 글자 단위로 타이핑(`ty`, ≤0.4s), 출력은 줄 단위로 한 번에 인쇄(`p`) |
| 2.74– | 정지 | 모든 내용 유지. 마지막 프롬프트의 커서만 깜빡인다 |

프로필 전체가 사라졌다 다시 나타나는 반복은 없다.

맨 위 마스코트는 별도 SVG라 같은 시각에 따로 재생된다. 0–1.8초에 점등하고 멈추며 단계는 9장에 있다. 마스코트가 1.8초에 완성되고, 그 아래 로고는 1.2초에, 터미널은 2.74초에 끝난다.

## 6. 견고성 규칙

- **기본 상태가 최종 상태다.** 모든 요소의 속성값은 완성 화면이고, 애니메이션은 `animation-fill-mode: both`로 시작 전만 숨긴다. CSS 애니메이션을 지원하지 않는 환경은 최종 화면을 그대로 본다.
- **reduced motion.** SVG 내부 `@media (prefers-reduced-motion: reduce)`가 모든 애니메이션을 끄므로 첫 프레임부터 최종 화면이다.
- **정적 fallback.** `hero-static.svg`는 스타일·애니메이션이 없는 최종 프레임이며 `<picture>`의 `<img>` 기본값이다.
- **after-phase에 기대지 않는다.** 단계형 애니메이션은 `steps(n, start)`를 써서 활성 구간 안에서 최종 값에 도달한다. Chrome의 `<img>` SVG 렌더링에서 `steps(n, end)`의 마지막 프레임이 다시 그려지지 않아 명령의 마지막 글자가 잘리던 문제를 이렇게 막았다.
- **금지 요소.** `<script>`, `foreignObject`, 외부 URL 참조, `@import`를 생성기 검사가 거부한다.

## 7. 테마·화면 크기 전달

마스코트는 `<p align="center">` 안의 `<img>` 하나(폭 400)이며 `<picture>`를 쓰지 않는다. 이유는 다음과 같다.
- LED 패널(`#050608`)은 라이트 모드에서도 어두운 전광판으로 보이는 것이 의도다. 흰 진돗개는 밝은 패널 위에서 보이지 않는다.
- reduced motion은 SVG 안에서 처리한다.

폭 400에서 셀 간격이 화면상 약 3.7px라 LED 격자가 보인다. 그보다 좁은 모바일 화면에서는 README 폭에 맞춰 줄어든다.

README는 `<picture>`로 네 가지 히어로 중 하나를 고른다.

```html
<source media="(max-width: 600px) and (prefers-color-scheme: dark)"  srcset="./assets/hero-mobile-dark.svg">
<source media="(max-width: 600px) and (prefers-color-scheme: light)" srcset="./assets/hero-mobile-light.svg">
<source media="(prefers-color-scheme: dark)"  srcset="./assets/hero-dark.svg">
<source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.svg">
<img src="./assets/hero-static.svg" ...>
```

데스크톱 히어로(1200px 폭)는 터미널 글자를 26px로 그려 README 폭(약 800px)에서 다이어그램 글자와 비슷한 약 17px로 보인다. 모바일 히어로(616px 폭)는 같은 터미널을 390px 화면에서 약 11px로 보여 준다. 터미널 한 줄은 모바일 기준 45열을 넘으면 생성이 실패한다. 다이어그램은 760px 폭 하나이며 README 폭에 맞춰 늘거나 줄어든다.

## 8. 수정 방법

| 바꾸려는 것 | 수정 위치 |
| --- | --- |
| 터미널 문구 | `profile.json` → `terminal.blocks` (모바일 45열 초과 시 생성 실패) |
| 제품 이름·분류·플랫폼·소속 상태 | `profile.json` → `ecosystem.products`, `connected` |
| 연동 관계 | `profile.json` → `integrations` (다이어그램 경로는 `design.diagram.routes`) |
| 색 | `profile.json` → `design.themes` |
| 속도·타이밍 | `profile.json` → `design.motion` |
| 로고 | `identity.brand` (필요한 글리프가 `pixel-font.json`에 없으면 생성 실패) |
| 마스코트 | 이미지 경로·표시 폭·대체 텍스트는 `profile.json` → `mascot`. 그림 자체는 `scripts/generate-mascot.py`로 다시 만든다(9장) |

수정 후:

```powershell
python scripts/generate-profile.py
python scripts/generate-profile.py --check
```

`--check`는 아무것도 쓰지 않고 SVG XML 유효성, 금지 요소, 결과물이 데이터와 일치하는지를 검사한다. 같은 입력은 항상 같은 바이트를 만든다(무작위·시계·네트워크 미사용).

이전의 긴 README(About·연동 제품 상세·기술 스택·개발 원칙·선별 프로젝트)와 그 데이터는 커밋 `5ee607d`의 Git 이력에 남아 있다.

## 9. 마스코트 LED 도트 매트릭스

README 맨 위의 진돗개는 원본 앱 아이콘을 고밀도 LED 도트 매트릭스로 직접 변환한 것이다. 예전에는 히어로 보드 안에 손으로 다시 그린 30 x 36 픽셀 맵을 썼다.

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

**hybrid · 104 x 128**을 최종으로 골랐다. `assets/mascot/dot-matrix-static.svg`와 `dot-matrix-animated.svg`가 이 시안이다.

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

### README 연결

`profile.json`의 `mascot` 항목(`src`, `width`, `alt`)으로 `generate-profile.py`가 README 맨 위 `profile:mascot` 블록을 만든다. 다른 시안(예: 96행, 정적 SVG)으로 바꿀 때는 `src`만 바꾸고 프로필 생성기를 다시 실행한다.

마스코트 그림을 다시 만든 뒤에도 프로필 생성기는 다시 실행하지 않아도 된다. README는 파일 경로만 가리키기 때문이다.

## 10. 공개 정보 원칙

- 공개 저장소의 기본 브랜치만 근거로 쓴다. 비공개 저장소는 이름·존재·설명·링크를 모두 적지 않는다.
- 공개 문서에 있어도 비공개 저장소에만 존재하는 서비스·정책 저장소는 언급하지 않는다.
- 저장소 링크는 리다이렉트가 아니라 현재 이름(`TERON`, `COTEK`, `PRIC`, `PARSE`)을 쓴다. `receipt.v2` 같은 기술 식별자·계약 이름은 브랜드명으로 바꾸지 않는다.
- 구현·테스트·실기기 확인·배포·열린 PR을 구분한다.
