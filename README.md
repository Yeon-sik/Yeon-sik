<!--
  Blocks between profile:* markers are generated from data/profile.json.
  Edit the data, then run: python scripts/generate-profile.py
-->

<!-- profile:hero:start -->
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="./assets/hero-mobile-dark.svg">
  <source media="(max-width: 600px) and (prefers-color-scheme: light)" srcset="./assets/hero-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.svg">
  <img src="./assets/hero-static.svg" width="100%" alt="YEONSIK: LED dot-matrix logo with a white Jindo dog mascot, followed by a terminal boot log summarizing the SOMA ecosystem and connected tools">
</picture>

<p align="center"><strong>Computer Science student building software around problems I actually run into.</strong><br>
<sub>Local-first software · Mobile & desktop applications · Personal data systems · Cross-platform engineering · Data extraction & integration</sub></p>
<!-- profile:hero:end -->

## 02 · About

<!-- profile:about:start -->
I build local-first apps and personal data systems: records stay on the device first, sync is an explicit boundary, and every shared value has a versioned contract and a single owner.

Most of that work now lives under **SOMA**, a personal software ecosystem, plus two independent tools that connect to it.

| Focus | Where it shows up |
| --- | --- |
| **Local-first software** | Local snapshot or on-device database first; sync is opt-in. <sub>[COTEK](https://github.com/Yeon-sik/COTEK), [TERON](https://github.com/Yeon-sik/TERON), [ChartReminder](https://github.com/Yeon-sik/ChartReminder)</sub> |
| **Mobile & desktop applications** | Android, iOS host and Windows desktop apps. <sub>[TERON](https://github.com/Yeon-sik/TERON), [PARSE](https://github.com/Yeon-sik/PARSE), [COTEK](https://github.com/Yeon-sik/COTEK)</sub> |
| **Personal data systems** | Workout, meal, body, note, task and price records. <sub>[TERON](https://github.com/Yeon-sik/TERON), [COTEK](https://github.com/Yeon-sik/COTEK), [PRIC](https://github.com/Yeon-sik/PRIC)</sub> |
| **Cross-platform engineering** | Kotlin Multiplatform core shared with a SwiftUI host; Tauri desktop shell. <sub>[TERON](https://github.com/Yeon-sik/TERON), [COTEK](https://github.com/Yeon-sik/COTEK)</sub> |
| **Data extraction & integration** | Korean OCR with human review, versioned JSON hand-off. <sub>[PARSE](https://github.com/Yeon-sik/PARSE), [PRIC](https://github.com/Yeon-sik/PRIC)</sub> |
| **Evidence-driven development** | READMEs separate implemented, tested, device-verified and deployed. <sub>[TERON](https://github.com/Yeon-sik/TERON), [PARSE](https://github.com/Yeon-sik/PARSE), [notion-project-docs](https://github.com/Yeon-sik/notion-project-docs)</sub> |
| **AI-assisted software engineering** | Repository-level agent instructions and review gates. <sub>[TERON](https://github.com/Yeon-sik/TERON), [PRIC](https://github.com/Yeon-sik/PRIC), [PARSE](https://github.com/Yeon-sik/PARSE), [notion-project-docs](https://github.com/Yeon-sik/notion-project-docs)</sub> |

> I use AI actively to implement and review. Generated code and AI inferences are where verification starts, not a substitute for it: source evidence, tests and observed behavior decide what I claim.

**Currently learning**

- Making local-first data, account sync and cross-app data contracts reliable.
- Verifying OCR and mobile workflows with real documents, real devices and remote services.
<!-- profile:about:end -->

## 03 · SOMA Personal Ecosystem

<!-- profile:ecosystem:start -->
SOMA is the umbrella for my personal products. Each product owns its own records and contracts; what connects them today is explicit and versioned, not a single shared platform.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/ecosystem-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/ecosystem-light.svg">
  <img src="./assets/ecosystem-dark.svg" width="760" alt="SOMA ecosystem map: TERON, COTEK inside SOMA; PRIC, PARSE connect through data contracts">
</picture>

### [TERON](https://github.com/Yeon-sik/TERON) · 테론 — Fitness

<sub>Android · iOS · formerly FitnessApp · <a href="https://github.com/Yeon-sik/TERON">Yeon-sik/TERON</a></sub>

**Problem** — Detailed workout and meal records should not depend on a network connection or on another app's schema.  
**Role** — Logs strength and cardio sessions, meals, supplements and body progress, local-first, with canonical exercise and product identities.  
**Platforms** — Android (Compose, Room) · iOS SwiftUI host on a Kotlin Multiplatform core  
**Membership** — SOMA product. Declared in the main-branch README. [Source](https://github.com/Yeon-sik/TERON#readme)  
**Status** — Android tests, emulator instrumentation and iOS Simulator checks run in CI; an iPhone sideload build was confirmed by the owner. Release signing and cross-device sync are not verified yet. [Evidence](https://github.com/Yeon-sik/TERON#current-verification)

### [COTEK](https://github.com/Yeon-sik/COTEK) · 코텍 — Personal OS

<sub>Windows · formerly Personal OS · <a href="https://github.com/Yeon-sik/COTEK">Yeon-sik/COTEK</a></sub>

**Problem** — Notes, tasks and records scattered across apps, and sync that can overwrite local edits.  
**Role** — Local-first personal OS for notes, tasks, schedules and fitness summaries: local snapshot storage with optional Supabase sync.  
**Platforms** — Windows desktop (Tauri v2 + Rust shell, React + TypeScript UI)  
**Membership** — SOMA membership in review. The SOMA/COTEK rebrand is an open pull request; the main branch still uses the Personal OS name. [Source](https://github.com/Yeon-sik/COTEK/pull/53)  
**Status** — Type check, tests, web build and cargo check/test pass in CI on main. Installed-binary desktop behavior and multi-device sync still need manual verification. [Evidence](https://github.com/Yeon-sik/COTEK/blob/main/docs/RELEASE_READINESS.md)
<!-- profile:ecosystem:end -->

## 04 · Connected Products & Tools

<!-- profile:connected:start -->
Independent, general-purpose products. They stand on their own and exchange data with SOMA products through named contracts.

### [PRIC](https://github.com/Yeon-sik/PRIC) · 프릭 — Price tracking

<sub>Web · Android · formerly PriceTrace · <a href="https://github.com/Yeon-sik/PRIC">Yeon-sik/PRIC</a></sub>

**Problem** — Similar product names get merged into one identity, which breaks price comparison and every app that links to it.  
**Role** — Explores prices observed on receipts and official channel listings, each with its source, observation date and identity evidence.  
**Platforms** — Web (Next.js static export on GitHub Pages) · Android shell (Capacitor)  
**Relation** — Independent, general-purpose service that integrates with SOMA. [Source](https://github.com/Yeon-sik/PRIC#readme)  
**Live** — https://yeon-sik.github.io/PRIC/  
**Status** — Static site deployed to GitHub Pages from main. Receipt prices are past observations, not live store prices; remote auth, RPC and admin flows are verified separately. [Evidence](https://github.com/Yeon-sik/PRIC#배포와-검증-범위)

### [PARSE](https://github.com/Yeon-sik/PARSE) · 파스 — Data extraction

<sub>Android · Desktop · formerly OCR-App · <a href="https://github.com/Yeon-sik/PARSE">Yeon-sik/PARSE</a></sub>

**Problem** — OCR text or an AI correction alone cannot establish a purchase or a nutrition fact.  
**Role** — Capture, Korean OCR and field-by-field review against the source page, then a versioned JSON hand-off to the app that owns the data.  
**Platforms** — Android (Compose, Room, ML Kit) · desktop review console (Compose Desktop)  
**Relation** — Independent extraction and review app that integrates with SOMA products and PRIC. [Source](https://github.com/Yeon-sik/PARSE#readme)  
**Status** — JVM CI passes on main; unit tests, lint and APK builds are recorded. Real-receipt accuracy and live remote saves are not verified yet. [Evidence](https://github.com/Yeon-sik/PARSE#현재-증거-경계)

**Data contracts in public source**

| From | To | Contract | What moves | Verified state |
| --- | --- | --- | --- | --- |
| TERON | COTEK | `workout summary v2` | TERON publishes only completed-workout summaries (Fitness Summary Projection v2); COTEK reads them. Detailed sets, meals and routes stay in TERON. | Contract in source; cross-device behavior needs project-level verification. [Source](https://github.com/Yeon-sik/TERON#three-external-connection-boundaries) |
| PRIC | TERON | `product identity` | TERON reads exact PRIC product identities for nutrition linking and never replaces them with name guesses. | Read/configuration boundary; PRIC migrations are not owned by TERON. [Source](https://github.com/Yeon-sik/TERON#three-external-connection-boundaries) |
| PARSE | PRIC | `receipt.v2 · purchase v4` | Reviewed receipts are exported as receipt.v2 JSON; a separate purchase v4 adapter targets PRIC's RPC. | receipt.v2 is local export/share; live RPC and RLS are not verified. [Source](https://github.com/Yeon-sik/PARSE#현재-증거-경계) |
| PARSE | TERON | `nutrition label` | Reviewed nutrition labels are saved as the user's private foods in TERON's nutrition database. | Implemented with fake-HTTP tests; the live connection is not verified. [Source](https://github.com/Yeon-sik/PARSE#현재-증거-경계) |
<!-- profile:connected:end -->

## 05 · Technology Stack

<!-- profile:stack:start -->
Grouped by area. Each entry links to the public repositories where it is used.

| Area | Technologies |
| --- | --- |
| **Languages** | Kotlin <sub>[TERON](https://github.com/Yeon-sik/TERON), [PARSE](https://github.com/Yeon-sik/PARSE)</sub> · TypeScript <sub>[COTEK](https://github.com/Yeon-sik/COTEK), [PRIC](https://github.com/Yeon-sik/PRIC), [ChartReminder](https://github.com/Yeon-sik/ChartReminder)</sub> · Rust <sub>[COTEK](https://github.com/Yeon-sik/COTEK), [ChartReminder](https://github.com/Yeon-sik/ChartReminder)</sub> · Java <sub>[The-Binding-of-Boogi](https://github.com/Yeon-sik/The-Binding-of-Boogi), [TERON](https://github.com/Yeon-sik/TERON)</sub> · Swift <sub>[TERON](https://github.com/Yeon-sik/TERON)</sub> · Python <sub>[yeonsam_bot](https://github.com/Yeon-sik/yeonsam_bot), [steam-discord-patch-alerts](https://github.com/Yeon-sik/steam-discord-patch-alerts)</sub> · JavaScript <sub>[Tool-Page](https://github.com/Yeon-sik/Tool-Page), [notion-project-docs](https://github.com/Yeon-sik/notion-project-docs)</sub> · SQL <sub>[COTEK](https://github.com/Yeon-sik/COTEK), [TERON](https://github.com/Yeon-sik/TERON), [PRIC](https://github.com/Yeon-sik/PRIC)</sub> |
| **Mobile** | Jetpack Compose <sub>[TERON](https://github.com/Yeon-sik/TERON), [PARSE](https://github.com/Yeon-sik/PARSE)</sub> · Room <sub>[TERON](https://github.com/Yeon-sik/TERON), [PARSE](https://github.com/Yeon-sik/PARSE)</sub> · Kotlin Multiplatform <sub>[TERON](https://github.com/Yeon-sik/TERON)</sub> · SwiftUI <sub>[TERON](https://github.com/Yeon-sik/TERON)</sub> · ML Kit (document scanner, Korean text) <sub>[PARSE](https://github.com/Yeon-sik/PARSE)</sub> · Capacitor <sub>[PRIC](https://github.com/Yeon-sik/PRIC)</sub> |
| **Desktop** | Tauri v2 <sub>[COTEK](https://github.com/Yeon-sik/COTEK), [ChartReminder](https://github.com/Yeon-sik/ChartReminder)</sub> · Compose Desktop <sub>[PARSE](https://github.com/Yeon-sik/PARSE)</sub> · Java Swing / AWT <sub>[The-Binding-of-Boogi](https://github.com/Yeon-sik/The-Binding-of-Boogi)</sub> |
| **Web** | React <sub>[COTEK](https://github.com/Yeon-sik/COTEK), [PRIC](https://github.com/Yeon-sik/PRIC), [ChartReminder](https://github.com/Yeon-sik/ChartReminder)</sub> · Next.js (static export) <sub>[PRIC](https://github.com/Yeon-sik/PRIC)</sub> · Vite <sub>[COTEK](https://github.com/Yeon-sik/COTEK), [ChartReminder](https://github.com/Yeon-sik/ChartReminder)</sub> · Tailwind CSS <sub>[COTEK](https://github.com/Yeon-sik/COTEK)</sub> · Canvas, Web Audio, Web Workers <sub>[Tool-Page](https://github.com/Yeon-sik/Tool-Page)</sub> |
| **Backend & Data** | Supabase (Auth, Postgres, Realtime, RLS, RPC) <sub>[COTEK](https://github.com/Yeon-sik/COTEK), [TERON](https://github.com/Yeon-sik/TERON), [PRIC](https://github.com/Yeon-sik/PRIC)</sub> · SQLite <sub>[ChartReminder](https://github.com/Yeon-sik/ChartReminder), [The-Binding-of-Boogi](https://github.com/Yeon-sik/The-Binding-of-Boogi), [yeonsam_bot](https://github.com/Yeon-sik/yeonsam_bot)</sub> · Versioned JSON data contracts <sub>[PARSE](https://github.com/Yeon-sik/PARSE), [PRIC](https://github.com/Yeon-sik/PRIC), [TERON](https://github.com/Yeon-sik/TERON)</sub> · Zod <sub>[PRIC](https://github.com/Yeon-sik/PRIC)</sub> |
| **Infrastructure & Tooling** | GitHub Actions (CI, Pages deploys) <sub>[TERON](https://github.com/Yeon-sik/TERON), [PARSE](https://github.com/Yeon-sik/PARSE), [PRIC](https://github.com/Yeon-sik/PRIC), [COTEK](https://github.com/Yeon-sik/COTEK)</sub> · Gradle <sub>[TERON](https://github.com/Yeon-sik/TERON), [PARSE](https://github.com/Yeon-sik/PARSE)</sub> · Vitest <sub>[COTEK](https://github.com/Yeon-sik/COTEK), [PRIC](https://github.com/Yeon-sik/PRIC)</sub> · Playwright <sub>[PRIC](https://github.com/Yeon-sik/PRIC), [Tool-Page](https://github.com/Yeon-sik/Tool-Page)</sub> · Docker <sub>[yeonsam_bot](https://github.com/Yeon-sik/yeonsam_bot), [The-Binding-of-Boogi](https://github.com/Yeon-sik/The-Binding-of-Boogi)</sub> · Coding agents with repo-level instructions <sub>[TERON](https://github.com/Yeon-sik/TERON), [PRIC](https://github.com/Yeon-sik/PRIC), [PARSE](https://github.com/Yeon-sik/PARSE), [notion-project-docs](https://github.com/Yeon-sik/notion-project-docs)</sub> |
<!-- profile:stack:end -->

## 06 · Engineering Principles

<!-- profile:principles:start -->
```text
Problem → Requirements → Domain Model → System Boundaries → Implementation → Verification → Documentation
```

> **AI output is where verification starts, not where it ends.**

- **Local data first.** Records are written on the device before any network call; sync is a separate, explicit boundary. <sub>[COTEK](https://github.com/Yeon-sik/COTEK), [TERON](https://github.com/Yeon-sik/TERON)</sub>
- **Identity is never guessed.** Products, exercises and brands link by exact IDs. Ambiguity fails closed instead of merging by name. <sub>[PRIC](https://github.com/Yeon-sik/PRIC), [TERON](https://github.com/Yeon-sik/TERON), [PARSE](https://github.com/Yeon-sik/PARSE)</sub>
- **People confirm what machines extract.** OCR and AI suggestions are applied one by one by the user; nothing is marked verified automatically. <sub>[PARSE](https://github.com/Yeon-sik/PARSE)</sub>
- **Contracts are versioned and owned.** Shared data moves through named, versioned contracts with a single owning product. <sub>[PARSE](https://github.com/Yeon-sik/PARSE), [PRIC](https://github.com/Yeon-sik/PRIC), [TERON](https://github.com/Yeon-sik/TERON)</sub>
- **Claims follow evidence.** Docs keep implemented, tested, device-verified and deployed apart, and say what is still unverified. <sub>[TERON](https://github.com/Yeon-sik/TERON), [PARSE](https://github.com/Yeon-sik/PARSE), [notion-project-docs](https://github.com/Yeon-sik/notion-project-docs)</sub>
<!-- profile:principles:end -->

## 07 · Selected Projects

Other public work, picked for what it shows rather than listed exhaustively.

<!-- profile:projects:start -->
| Project | What it is | Stack | Status |
| --- | --- | --- | --- |
| [The Binding of Boogi](https://github.com/Yeon-sik/The-Binding-of-Boogi) | Two-player online co-op dungeon game. Client–server over TLS 1.3 with server certificate pinning, a protocol-version handshake and a 45-second reconnect grace. | Java · Swing/AWT · SQLite | [Windows build v1.0.2 released](https://github.com/Yeon-sik/The-Binding-of-Boogi/releases/latest) |
| [ChartReminder](https://github.com/Yeon-sik/ChartReminder) | Windows app that replays how an investment rule would have played out, day by day, across up to three assets on a normalized market calendar. | Tauri 2 · React 19 · Rust · SQLite | Source and docs; no packaged release |
| [Tool Page](https://github.com/Yeon-sik/Tool-Page) | Image, GIF, PDF, PPTX and MP3 tools that run entirely in the browser. Files are never uploaded; libraries and fonts are vendored, with no third-party CDN. | JavaScript · Canvas · Web Audio · Web Workers | [Live on GitHub Pages](https://yeon-sik.github.io/Tool-Page/) |
| [yeonsam_bot](https://github.com/Yeon-sik/yeonsam_bot) | Discord bot for server onboarding, game guides and Steam patch / free-game alerts, sharing its game data with a static guide site. Patch polling is extracted into the reusable MIT package steam-discord-patch-alerts. | Python · discord.py · SQLite | [Guide site live on GitHub Pages](https://yeon-sik.github.io/yeonsam_bot/) |
| [notion-project-docs](https://github.com/Yeon-sik/notion-project-docs) | Codex plugin that turns repository evidence into reviewable project docs and mirrors approved Markdown to Notion through guarded GitHub Actions. | Node.js · GitHub Actions | v0.2.0 · MIT |
<!-- profile:projects:end -->

---

<!-- profile:footer:start -->
<p align="center">
  <img src="./assets/mascot.svg" width="48" alt="YEONSIK Jindo mascot"><br>
  <sub>Facts audited 2026-12-16 against public default branches. Assets are generated from <a href="./data/profile.json"><code>data/profile.json</code></a> by <a href="./scripts/generate-profile.py"><code>scripts/generate-profile.py</code></a>, with no external services. Design notes: <a href="./docs/DESIGN.md">docs/DESIGN.md</a>.</sub>
</p>
<!-- profile:footer:end -->
