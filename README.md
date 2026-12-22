<div align="center">

<img src="web/icons/icon.svg" alt="Rishu unique logo" width="180" />

# Rishu

### 💻 Live-work presence

Watch Rishu work: a small laptop character types while thinking, inspecting files or browsing; the status pill under the avatar updates live (Thinking → Inspecting files → Browsing → Needs approval → Waiting for you → Done), with background task cards, progress steps, approval cards and a work activity feed.

## 🌐 Multilingual — Rishu speaks your language

Auto-detects the language/script you type or speak — **Tanglish**, Tamil, English, Hindi, Hinglish, Telugu, Malayalam, Kannada, Bengali, Marathi, Gujarati, Punjabi, Urdu, Spanish, French and Arabic — and replies in the same language and style. Voice recognition and speech follow the detected language, your preference is remembered, and Settings offers Auto mode or a fixed language. See [docs/LANGUAGES.md](docs/LANGUAGES.md).

## Your personal AI agent — with memory, tools, and a character of its own.

**Rishu** is an original, premium personal AI agent platform by
[Rishi Jaishankar Jayapriya](https://github.com/rishijaishankarjayapriya).
It remembers what matters, plans multi-step work, uses tools only behind
permission gates, runs proactive scheduled tasks, and speaks with a
consistent character — **Rishu, an original ultra-cute cream-mint plush alien companion
(single gold star antenna, huge purple-brown eyes, pink blush, pastel
lavender-pink hoodie)** designed
from scratch for this project.

[![CI](https://github.com/rishijaishankarjayapriya/rishu/actions/workflows/ci.yml/badge.svg)](https://github.com/rishijaishankarjayapriya/rishu/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/)
[![Status](https://img.shields.io/badge/status-1.0.0--rc.1%20Play%20prep-blue.svg)](#status)
[![Platform](https://img.shields.io/badge/platform-Web%20PWA%20%C2%B7%20Android%20(Capacitor)-green.svg)](#roadmap-to-google-play)

**[▶ Live demo — try Rishu in your browser](https://rishijaishankarjayapriya.github.io/rishu/)**

[Quickstart](#quickstart) · [Architecture](#architecture) · [Safety & Privacy](#safety--privacy-model) ·
[Play Store Roadmap](docs/PLAY_STORE_ROADMAP.md) · [Monetization & Payouts](docs/MONETIZATION_PAYOUTS.md) · [Play Console Answers](docs/PLAY_CONSOLE_ANSWERS.md) · [Privacy](https://rishijaishankarjayapriya.github.io/rishu/web/privacy.html) · [Docs](docs/ARCHITECTURE.md) · [Contributing](#contributing)

</div>

---

## Status

> **v0.1 — foundation.** Rishu is under active development. The core agent
> runs fully **offline with a deterministic mock provider** — no API key, no
> network, no account required to try it. A web PWA, a CLI demo, and a local
> HTTP API are included. The long-term goal is a **Google Play Store launch**;
> the Android packaging path (Capacitor) is prepared in this repo, but the
> app is **not published yet**. Real LLM providers, accounts, and cloud sync
> are roadmap items, not current features.

## Why Rishu?

Most chatbots forget you the moment the tab closes, and most "agents" act
without asking. Rishu is built around the opposite defaults:

- **Memory with consent** — durable facts and preferences are stored locally,
  inspectable, and deletable. Nothing is remembered silently.
- **Tools behind permission gates** — every consequential action (sending,
  scheduling, writing) passes a safety check and, where configured, an
  explicit approval step.
- **Proactive, not just reactive** — a planner and scheduler turn goals into
  steps and recurring briefings, so Rishu can prepare work before you ask.
- **A character, not a text box** — Rishu is a living 3D ultra-cute cream-mint plush alien:
  blinking, breathing, head-tracking, talking, thinking, listening,
  celebrating and waving, with outfits and accessories, across web and
  (later) Android.
- **Offline-first foundation** — the whole loop is testable without a network
  or a paid model, which keeps development honest and CI fast.

## Feature matrix

| Capability | v0.1 (this repo) | Roadmap |
| --- | --- | --- |
| Conversational orchestrator | ✅ Offline mock provider, deterministic replies | Pluggable real LLM providers |
| Long-term memory | ✅ Local store, add / recall / forget | Encrypted sync, semantic retrieval |
| Planner | ✅ Goal → ordered steps | Re-planning on tool results |
| Tools | ✅ Registry with permission levels | Calendar, mail, files, web (gated) |
| Safety layer | ✅ Permission gates, action classification | Per-tool policies, audit export |
| Scheduler | ✅ Recurring / one-off tasks (local) | Push notifications on Android |
| Daily briefing | ✅ Generated from memory + tasks | Weather / calendar enrichment |
| Voice | 🧪 Interface designed, web speech hooks | Native Android speech in/out |
| Web app | ✅ Installable PWA in `web/` | Polished design system |
| Android app | 🧪 Capacitor-ready (`capacitor.config.json`) | Signed AAB, Play Store release |
| Accounts / cloud | ❌ Local-only by design | Optional, privacy-reviewed |
| Subscriptions | ✅ Free/Plus/Pro, INR pricing, paywall, quota + cost guard, Play Billing plugin + server verification/RTDN code | Activate products after Play identity approval; license-test purchase |
| 3D character | ✅ Animated alien (Three.js): moods, gestures, lip-sync, outfits, accessories | Native rigged model + AR |
| A–Z workflows | ✅ “Do anything”: shopping, travel, food, documents, research, media, messaging, wallet + 26 flows with approval gates | Real provider integrations (see [docs/PARITY.md](docs/PARITY.md)) |
| Companion surfaces (demo/preview) | 🧪 Feed, connectors hub, vault/approvals, library, spaces, ideas, people, background tasks, voice notes, reactions, options | Gmail/Calendar/Drive/GitHub/Spotify OAuth backend built — owner activates free (see [docs/CONNECTORS.md](docs/CONNECTORS.md)) |

Legend: ✅ included · 🧪 scaffolded / in progress · ❌ not yet.

## Screenshots & artwork

Original artwork created for this project (no third-party branding). The
cream-mint alien design — gold star antenna, pastel lavender-pink hoodie — is used everywhere Rishu appears — icon, avatar,
onboarding, chat, paywall, feed and store assets:

| Character | App mockup | Architecture |
| --- | --- | --- |
| ![Rishu character](assets/character.svg) | ![Rishu app mockup](assets/app-mockup.svg) | ![Rishu architecture](assets/architecture.svg) |

> These are design assets for the v0.1 foundation. Store screenshots will be
> captured from the real app before any Play Store submission — see the shot
> list in [docs/PLAY_STORE_LISTING.md](docs/PLAY_STORE_LISTING.md).

## Architecture

```mermaid
flowchart TB
    subgraph Clients
        WEB["Web PWA<br/>web/"]
        CLI["CLI demo<br/>rishu cli"]
        AND["Android app<br/>Capacitor shell"]
    end
    subgraph Core["Rishu core (Python package: rishu/)"]
        API["API layer<br/>rishu api"]
        ORC["Orchestrator<br/>rishu orchestrator"]
        PLN["Planner<br/>rishu planner"]
        MEM["Memory<br/>rishu memory"]
        TLS["Tools<br/>rishu tools"]
        SAF["Safety & permission gates<br/>rishu safety"]
        SCH["Scheduler<br/>rishu scheduler"]
        BRF["Briefing<br/>rishu briefing"]
        PRV["Providers<br/>rishu providers<br/>(mock offline by default)"]
    end
    WEB --> API
    CLI --> ORC
    AND --> WEB
    API --> ORC
    ORC --> PLN
    ORC --> MEM
    ORC --> PRV
    PLN --> TLS
    TLS --> SAF
    SCH --> BRF
    BRF --> MEM
    SCH --> ORC
```

A single turn, end to end:

```mermaid
sequenceDiagram
    actor User
    participant UI as Web / CLI
    participant ORC as Orchestrator
    participant MEM as Memory
    participant PLN as Planner
    participant SAF as Safety gate
    participant TLS as Tools
    participant PRV as Provider (mock)
    User->>UI: "Remind me about my interview prep every morning"
    UI->>ORC: message
    ORC->>MEM: recall relevant context
    ORC->>PLN: plan steps
    PLN-->>ORC: [store preference, create recurring task]
    ORC->>SAF: classify actions
    SAF-->>ORC: approval required for scheduling
    ORC-->>UI: "Shall I create a daily 8:00 briefing?"
    User->>UI: approve
    ORC->>TLS: execute approved steps
    ORC->>PRV: compose reply
    ORC-->>UI: confirmation + summary
```

Deeper detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) ·
[docs/API.md](docs/API.md) · [docs/PRODUCT.md](docs/PRODUCT.md)

## Quickstart

Requirements: Python 3.11+ (standard library only for the core demo).
Node.js is needed only for the optional Capacitor/Android step.

### 1. Run the tests

```bash
git clone https://github.com/rishijaishankarjayapriya/rishu.git
cd rishu
python3 -m unittest discover -s tests -v
# or: make test
```

### 2. CLI demo (offline, no API key)

```bash
python3 -m rishu.cli
# or: make demo
```

Try: `remember that I prefer morning briefings`, then `what do you remember?`,
then `briefing`.

### 3. Web demo (PWA)

```bash
make serve
# then open http://localhost:8000
```

The PWA in `web/` is a static, installable front end. In v0.1 it talks to the
local API when available and degrades gracefully offline.

### 4. Local API

```bash
make api
# health check:
curl http://localhost:8765/health
```

See [docs/API.md](docs/API.md) for endpoints and examples. Port and host are
configurable; check the api module / `rishu cli --help` for the exact flags in
your checkout.

### 5. Docker (optional)

```bash
docker build -t rishu .
docker run --rm -p 8765:8765 rishu
curl http://localhost:8765/health
```

## Project structure

```text
rishu/
├── README.md                  # you are here
├── PRIVACY.md                 # privacy policy (also linked from docs/)
├── LICENSE                    # MIT
├── Makefile                   # test / demo / serve / api / lint
├── Dockerfile                 # slim Python image running the API
├── package.json               # web + Capacitor scripts
├── capacitor.config.json      # Android shell config (appId, webDir)
├── rishu/                     # Python core package: orchestrator (turn
│                              # loop), memory, planner, tools, safety
│                              # (permission gates), scheduler, briefing,
│                              # providers (offline mock), api, cli
├── tests/                     # unittest suite (offline, deterministic)
├── web/                       # installable PWA (Capacitor webDir)
│   └── icons/                 # app icons / splash source art
├── assets/                    # character.svg, app-mockup.svg, architecture.svg
├── android/                   # Capacitor Android notes (project generated locally)
├── docs/                      # architecture, API, product, security, Play Store
└── .github/workflows/ci.yml   # CI: Python tests on push / PR
```

## Safety & privacy model

Rishu's defaults are deliberately conservative:

1. **Local-first.** Memory and tasks live on the device / your machine in
   v0.1. There is no account, no telemetry, and no network call in the mock
   provider path.
2. **Permission gates.** Tools declare a permission level. Read-only actions
   may run directly; anything that writes, sends, schedules, or deletes is
   classified by the safety module and can require explicit approval.
3. **Inspectable memory.** Everything Rishu remembers can be listed and
   forgotten. Memory is a feature you control, not a profile built about you.
4. **Least privilege on Android.** The planned app requests only the
   permissions its features need (microphone for voice, notifications for
   briefings/reminders), each requested at the moment of use — see
   [android/README.md](android/README.md).
5. **Honest status.** Features that do not exist yet are labelled roadmap,
   in this README and in the Play Store draft. No capability is claimed
   before it ships.

Full policy: [PRIVACY.md](PRIVACY.md) · Threat model and reporting:
[docs/SECURITY.md](docs/SECURITY.md)

## Engineering decisions

- **Offline mock provider first.** The agent loop, planner, memory, and
  safety gates are fully testable without a network or a paid model. Real
  providers plug into the providers module behind the same interface.
- **Standard-library core.** The Python package avoids heavy dependencies so
  the demo, tests, and Docker image stay small and reproducible.
- **PWA → Capacitor.** One web codebase serves the browser demo today and the
  Android shell tomorrow (`webDir: "web"`), avoiding a rewrite for Play Store.
- **Deterministic tests.** `unittest` with the mock provider means CI is fast
  and flake-free; behaviour changes show up as explicit test diffs.
- **Original identity.** Rishu's name, character, and artwork are original to
  this project. The product is inspired by the personal-agent category, not
  derived from any existing product's branding or assets.

## Plans & pricing

Premium-agent tiers with India-first INR pricing — enforced in code
([`rishu/subscriptions.py`](rishu/subscriptions.py)), shown in the app's
paywall, and mapped to Play Billing products in
[docs/SUBSCRIPTIONS.md](docs/SUBSCRIPTIONS.md). Android uses the real
Play Billing flow (`rishu_plus` / `rishu_pro`, monthly/yearly base plans)
with server-side token verification and RTDN sync; web is preview-only
with no demo upgrade. Products activate after Play identity approval.

| | Free | Plus ⭐ | Pro |
| --- | --- | --- | --- |
| Price | ₹0 | ₹299/mo · ₹2,499/yr (save 30%) | ₹699/mo · ₹5,999/yr (save 28%) |
| Messages / month | 30 | 2,000 | Unlimited* |
| Memory | 50 items | 5,000 items | Unlimited |
| Voice | 10 min/mo | 600 min/mo | Unlimited* |
| Proactive tasks | 1 | 25 | Unlimited |
| Integrations | 0 (previews only) | 10 | All |
| Priority / speed | Standard speed | Priority | Highest + early access |

Cancel anytime; access runs to period end and **your memory is never
deleted on downgrade**.

## Experience

Built to feel effortless: a living 3D alien companion (idle breathing and
blinking, pointer head-tracking, talking lip movement, thinking/listening/
celebrate/wave gestures, happy/sad expressions, floating orb and particles,
plan-matched outfits and accessories), a 3-step onboarding, buttery
transitions, skeleton loading, haptic-style micro-interactions, full
keyboard/screen-reader accessibility, reduced-motion + SVG fallbacks,
adaptive quality for smooth mobile frame rates, and an honest rating prompt
that only appears after real positive use — no fake ratings, ever.

The full companion experience is in the demo: proactive **Feed** and morning
briefings, daily check-ins, a **Connectors** hub (mail, calendar, social,
music, dev) with permission states, **Secure Vault** labels and approval
cards, **Library** files, **Spaces** mini-apps, **Ideas**, people/relationship
memory, background task delegation with live status, voice notes,
attachments, message reactions and one-tap options. Honest demo-vs-roadmap
status for every surface: [docs/PARITY.md](docs/PARITY.md).

## Roadmap to Google Play

The final goal is a Google Play Store launch. It is a later milestone, gated
on the app being genuinely useful and policy-ready:

1. **v0.1 — Foundation (now):** core agent, memory, planner, safety gates,
   scheduler, briefing, PWA, CLI, API, tests, Capacitor scaffolding.
2. **v0.2 — Real provider + polish:** pluggable LLM provider with user-supplied
   key, design polish, voice in/out on web, accessibility pass.
3. **v0.3 — Android alpha:** generate the Capacitor Android project, native
   permissions flow, notifications, signed internal-testing build (AAB).
4. **v0.4 — Closed testing:** Play Console closed track, data-safety form,
   privacy policy hosted at a public URL, crash/ANR review.
5. **v1.0 — Play Store launch:** production release, store listing from
   [docs/PLAY_STORE_LISTING.md](docs/PLAY_STORE_LISTING.md), staged rollout.

Details, signing, and release checklists:
[docs/PLAY_STORE_ROADMAP.md](docs/PLAY_STORE_ROADMAP.md) ·
[android/README.md](android/README.md)

## Contributing

Contributions are welcome once the foundation settles. In the meantime:

- Open an issue describing the change before large PRs.
- Keep the core dependency-light and offline-testable; add `unittest` coverage
  for new behaviour (`make test` must pass).
- Never commit secrets, API keys, keystores, or personal data.
- New tools must declare a permission level and pass through the safety module.
- Match the existing style; run `make lint` before submitting.

## License

[MIT](LICENSE) © 2026 Rishi Jaishankar Jayapriya.

---

<div align="center">

Built by [Rishi Jaishankar Jayapriya](https://github.com/rishijaishankarjayapriya) ·
Repository: [github.com/rishijaishankarjayapriya/rishu](https://github.com/rishijaishankarjayapriya/rishu)

*Rishu is an original project. It is not affiliated with, endorsed by, or
derived from any other AI assistant product.*

</div>
