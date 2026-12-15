# YEONSIK 프로필 디자인 노트

GitHub 프로필 README(`Yeon-sik/Yeon-sik`)의 브랜드·애니메이션·생성 구조를 설명한다. 사실 정보는 [`data/profile.json`](../data/profile.json), 시각 표현은 [`scripts/generate-profile.py`](../scripts/generate-profile.py)가 소유한다. README와 SVG를 손으로 고치지 않고 데이터를 고친 뒤 다시 생성한다.

## 1. 방향

- **Retro-futuristic terminal × LED dot matrix.** 상단은 꺼져 있던 LED 보드가 켜지며 로고와 마스코트로 수렴하고, 하단은 같은 SVG 안의 터미널 부팅 로그가 이어서 출력된다.
- **정돈된 엔지니어링 포트폴리오.** 네온 glow·그라데이션·이모지·배지 나열·GitHub 통계 카드를 쓰지 않는다. 강조색은 마젠타 하나다.
- **근거 우선.** 그림 안의 문구도 `profile.json`의 공개 근거를 그대로 쓴다. 열린 PR은 "in review"로만 표시한다.

## 2. 파일 구조

```text
README.md                  손으로 쓴 제목·설명 + profile:* 마커 안의 생성 블록
data/profile.json          제품·연동·스택·원칙·문구·디자인 토큰·모션 타이밍 (유일한 편집 지점)
data/pixel-font.json       LED 비트맵 폰트 (display 16행, small 5행)
data/mascot.txt            진돗개 마스코트 픽셀 맵 (30 x 36)
scripts/generate-profile.py  결정적 생성기 (Python 표준 라이브러리만 사용)
assets/hero-{dark,light}.svg          데스크톱 히어로 (애니메이션)
assets/hero-mobile-{dark,light}.svg   600px 이하 화면용 히어로 (애니메이션)
assets/hero-static.svg                애니메이션 없는 최종 프레임 (img 기본값)
assets/ecosystem-{dark,light}.svg     SOMA 소속·데이터 연동 다이어그램 (정적)
assets/mascot.svg                     마스코트 단독 픽셀아트
```

외부 폰트·아이콘·CDN·API·GitHub Actions에 의존하지 않는다. 텍스트는 시스템 monospace 폰트를 쓰며 각 텍스트 조각에 `textLength`를 지정해 어떤 폰트에서도 0.6em 격자에 맞춘다.

## 3. 컬러 토큰

| 토큰 | Dark | Light | 용도 |
| --- | --- | --- | --- |
| `primary` | `#FF00FF` | `#E000E0` | LED 로고, 커서, 스캔라인 |
| `accent_text` | `#FF00FF` | `#C000C0` | 작은 강조 텍스트 (밝은 배경에서 4.5:1 이상) |
| `bg` | `#0D1117` | `#FFFFFF` | 페이지 배경 |
| `surface` | `#161B22` | `#F6F8FA` | 터미널 창, 다이어그램 프레임 |
| `text` | `#E6EDF3` | `#1F2328` | 본문 |
| `muted` | `#8B949E` | `#59636E` | 보조 텍스트 |
| `border` | `#30363D` | `#D1D9E0` | 테두리 |
| `led_off` | `#161B22` | `#DFE4EA` | 꺼진 LED 도트 |

Dark 값은 브랜드 지정 팔레트를 그대로 쓴다. Light 값은 같은 역할을 GitHub light 배경에 맞춰 파생했다. `#FF00FF`는 흰 배경에서 대비가 약 3:1이라, 밝은 테마의 작은 글자는 `#C000C0`(약 5:1)를 쓴다.

## 4. LED 보드와 마스코트

- 보드는 140 x 40 셀 격자이며 셀마다 독립된 `<rect>`다. 꺼진 도트는 `<pattern>` 한 장으로 그리고, 켜지는 셀만 개별 요소로 둔다.
- 로고 `YEONSIK`는 `pixel-font.json`의 display 글꼴(획 3셀, 높이 16셀)로, 태그라인은 small 글꼴(높이 5셀)로 래스터화한다.
- 마스코트는 공개 저장소 `Yeon-sik/COTEK`의 YEONSIK 앱 아이콘(`app-icon.png`, 흰색 진돗개 픽셀아트)을 30열 LED 격자에 맞게 손으로 다시 그렸다. 3/4 측면, 선 귀와 분홍 안쪽 귀, 쐐기형 주둥이와 코·혀, 마젠타 눈, 검은 목줄과 `Y` 이름표를 유지했다.
- 마스코트 팔레트 키(`W S P M N K`)의 실제 색은 테마별로 `design.themes.<theme>.mascot`에 있다.

## 5. 애니메이션 타임라인

하나의 SVG 안에서 히어로와 터미널이 같은 문서 타임라인을 공유하므로 로딩·캐시 시점이 달라도 어긋나지 않는다.

| 시간 (s) | 단계 | 구현 |
| --- | --- | --- |
| 0.00–0.45 | 전원 인가 | 도트 격자 깜빡임(`pw`), 위에서 아래로 스캔라인(`scan`) |
| 0.22–1.46 | 무작위 점등 | 시드 기반 노이즈 셀 460개가 열 방향 스윕을 따라 짧게 점멸(`nz`) |
| 0.42–1.86 | 재배열·수렴 | 최종 셀이 스윕 순서 + 무작위 지연으로 흩어진 위치(24개 오프셋 클래스)에서 날아와 자리를 잡고, 흰색에서 최종 색으로 식는다(`o0`–`o23`) |
| 1.72–1.94 | 고정 | 점등 레이어 전체가 한 번 깜빡이며 확정(`lock`) |
| 1.62–3.88 | 터미널 출력 | 명령은 글자 단위로 빠르게 타이핑(`ty`, ≤0.2s), 출력은 줄 단위로 약 80–100ms 간격 인쇄(`p`). 한 줄 안에서는 트리 기호 → 제품명 → 설명 순서로 35ms씩 늦게 나타난다 |
| 3.88– | 정지 | 모든 내용 유지. 마지막 프롬프트의 커서만 깜빡인다 |

전체 길이가 3.8초 예산을 넘으면 생성기가 줄 간격을 비례 축소한다. 프로필 전체가 사라졌다 다시 나타나는 반복은 없다.

## 6. 견고성 규칙

- **기본 상태가 최종 상태다.** 모든 요소의 속성값은 완성 화면이고, 애니메이션은 `animation-fill-mode: both`로 시작 전만 숨긴다. CSS 애니메이션을 지원하지 않는 환경은 최종 화면을 그대로 본다. 노이즈·스캔라인처럼 일시적인 요소만 기본 `opacity: 0`이다.
- **reduced motion.** SVG 내부 `@media (prefers-reduced-motion: reduce)`가 모든 애니메이션을 끄므로 첫 프레임부터 최종 화면이다.
- **정적 fallback.** `hero-static.svg`는 스타일·애니메이션이 없는 최종 프레임이며 `<picture>`의 `<img>` 기본값이다.
- **after-phase에 기대지 않는다.** 단계형 애니메이션은 `steps(n, start)`를 써서 활성 구간 안에서 최종 값에 도달한다. Chrome의 `<img>` SVG 렌더링에서 `steps(n, end)`의 마지막 프레임이 다시 그려지지 않아 명령의 마지막 글자가 잘리던 문제를 이렇게 막았다.
- **금지 요소.** `<script>`, `foreignObject`, 외부 URL 참조, `@import`를 생성기 검사가 거부한다.

## 7. 테마·화면 크기 전달

README는 `<picture>`로 네 가지 히어로 중 하나를 고른다.

```html
<source media="(max-width: 600px) and (prefers-color-scheme: dark)"  srcset="./assets/hero-mobile-dark.svg">
<source media="(max-width: 600px) and (prefers-color-scheme: light)" srcset="./assets/hero-mobile-light.svg">
<source media="(prefers-color-scheme: dark)"  srcset="./assets/hero-dark.svg">
<source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.svg">
<img src="./assets/hero-static.svg" ...>
```

모바일 히어로(616px 폭)는 터미널을 45열로 다시 배치해 390px 화면에서 글자가 약 11px로 보인다. 다이어그램은 760px 폭 하나이며, 모바일에서 작아지는 세부 정보는 바로 아래 Markdown 본문과 표가 같은 내용을 제공한다.

## 8. 수정 방법

| 바꾸려는 것 | 수정 위치 |
| --- | --- |
| 제품 설명·상태·근거 링크 | `profile.json` → `ecosystem.products`, `connected` |
| 연동 관계 | `profile.json` → `integrations` (다이어그램 경로는 `design.diagram.routes`) |
| 기술 스택 | `profile.json` → `stack`, 터미널 한 줄 요약은 `terminal_stack*` |
| 터미널 문구 | `profile.json` → `terminal.blocks` (데스크톱 94열, 모바일 45열 초과 시 생성 실패) |
| 색 | `profile.json` → `design.themes` |
| 속도·타이밍 | `profile.json` → `design.motion` |
| 로고·태그라인 | `identity.brand`, `identity.led_tagline` (필요한 글리프가 없으면 생성 실패) |
| 마스코트 | `data/mascot.txt` |

수정 후:

```powershell
python scripts/generate-profile.py
python scripts/generate-profile.py --check
```

`--check`는 아무것도 쓰지 않고 SVG XML 유효성, 금지 요소, 결과물이 데이터와 일치하는지를 검사한다. 같은 입력은 항상 같은 바이트를 만든다(시드 고정, 시계·네트워크 미사용).

## 9. 공개 정보 원칙

- 공개 저장소의 기본 브랜치만 근거로 쓴다. 비공개 저장소는 이름·존재·설명·링크를 모두 적지 않는다.
- 공개 문서에 있어도 비공개 저장소에만 존재하는 서비스·정책 저장소는 언급하지 않는다.
- 저장소 링크는 리다이렉트가 아니라 현재 이름(`TERON`, `COTEK`, `PRIC`, `PARSE`)을 쓴다. 기존 이름은 "formerly"로만 표시하고, `receipt.v2` 같은 기술 식별자·계약 이름은 그대로 둔다.
- 구현·테스트·실기기 확인·배포·열린 PR을 구분해 적는다.
