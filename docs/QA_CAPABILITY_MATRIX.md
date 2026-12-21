# Rishu QA capability matrix (pre-Play-upload audit, 2026-12-21)

Honest status: what works now, what is a local demo, what needs a backend.
No fake claims — if it says demo, nothing leaves the device.

## How it was tested
- Python unit tests: **252 pass, 1 skipped** (FastAPI endpoint test; FastAPI not installed here), including 12 Play-hardening policy tests (`tests/test_play_hardening.py`).
- **1,000,000-iteration stress/fuzz** (`scripts/stress_1m.py`, 2026-12-21): calculator valid+hostile inputs, secret redaction, 16-language detection, safety policy — 0 crashes, 0 secret leaks, 48s.
- Automated DOM QA (jsdom): all **14 views** switch, **342 buttons** clicked with **0 JS errors**, **13 forms** submitted, chat intents (plan/remember/remind/approval/hello/thanks/goal/fallback), approval approve flow, connector search, command palette, plans monthly/yearly + demo upgrade, drawer, XSS input escaped.
- Language detection sampled in all **16 languages**.
- Static scan: 171 unique HTML IDs, no duplicates, every JS ID reference resolves.
- Not tested here: real device, real microphone/speech services, WebGL rendering quality, Play Billing, any live OAuth connector account (backend tested with mocked providers; none connected yet).

## Works now (real, on-device)
| Area | Status |
|---|---|
| Chat (rule-based intents, quick prompts, reactions, options) | Works — local rules, **not a real LLM** |
| Memory / People (add, search, forget) | Works — localStorage only |
| Tasks / Today / mood check-in / progress | Works — local |
| Goals (CRUD, ±10%, categories) | Works — local |
| Reminders list | Works as a list — **no alarm/notification fires yet** |
| Feed (generated from your tasks/goals, like/discuss/do/dismiss) | Works — local generation, no news source |
| Ideas / Spaces (create, log entries) | Works — local counters, no mini-app inside |
| Library (add/delete, attach file name, media tab) | Works — file contents are **not** stored |
| Voice input (SpeechRecognition) + spoken reply (TTS) | Works where the browser supports it; typed fallback otherwise |
| Voice notes (MediaRecorder) | Works where supported; demo note otherwise; audio not persisted |
| 16-language detect + reply + RTL | Works (Tanglish, Tamil, English, Hindi, Hinglish, Telugu, Malayalam, Kannada, Bengali, Marathi, Gujarati, Punjabi, Urdu, Spanish, French, Arabic) |
| 3D character (Three.js, outfits, accessories, states) | Works with network for CDN; SVG fallback offline/data-saver |
| Live-work presence (thinking/browsing/working/approval/done) | Works — simulated steps |
| Command palette (Ctrl/Cmd+K), drawer, More sheet, onboarding | Works |
| Theme (dark default / warm light), settings toggles | Works — persisted |
| Export / reset demo data | Works — JSON export, full local reset |
| PWA install + offline shell (service worker) | Works — cached shell, offline page |
| Python core (planner, memory ranking, scheduler, tools, permissions, subscriptions logic, language, parity, safety) | Works — unit-tested, offline mock provider |

## Demo only (simulated, clearly labelled in-app)
- **5 real connectors** (Gmail, Calendar, Drive, GitHub, Spotify): OAuth 2.0 + PKCE backend, encrypted token vault, read actions, approval-gated writes — activates when owner creates free OAuth apps + deploys backend (docs/CONNECTORS.md). Not yet connected to any live account.
- **31 remaining connectors**: honest previews, permission-state simulation only.
- **26 "Do anything" workflows** (docs/WORKFLOWS.md): email/calendar/files/music run real reads via connector backend when connected, writes approval-gated; documents/research-lite/learning/finance/health/notifications/groceries/travel/audio/image/video do real local work saved on device; shopping/flights/hotels/restaurants/food/messaging/calls/wallet/browser/social/home are prepare-only briefs — no booking/order/payment/call/post faked. Run history + error states recorded. Rating 3/10 → 6.5/10 (real local+connector code, mocked tests; commerce/telephony still briefs, connectors not yet live-connected).
- **Subscriptions** Free (tight: 30 messages, 50 memories, 10 voice min, 1 proactive task, connector previews only, standard speed) / Plus ₹299 / Pro ₹699: Play Billing Library 9.2.1 Android plugin + web bridge + server verification/acknowledge/RTDN/restore code built and mocked-tested (tests/test_billing.py); web paywall is honest preview, demo upgrade removed. Not yet live: Play identity approval, Console products `rishu_plus`/`rishu_pro` (monthly/yearly base plans), service account, license-test purchase. Rating 4/10 -> 7/10 (real code, activation pending).
- **Wallet / payments / notifications / quiet hours**: demo rows and toggles.
- **Secure vault**: labels only; passwords are never typed into the app.
- **Approval cards**: approving sends nothing.
- **Background/delegation tasks**: simulated progress on-device.
- **Rating prompt**: toast only until Play launch. Restore purchases is wired to Play owned-purchase query + server verification on Android.

## Needs backend / OAuth / API before it can be real
- Real LLM chat (provider API + keys + server), real memory sync across devices.
- Owner creating free OAuth client IDs + deploying backend (₹0) to activate the 5 real connectors; remaining 31 connectors' OAuth; bookings/orders/payments.
- Push notifications + real reminder alarms (Android notification permission + scheduling).
- Play Billing products, server purchase verification (RTDN), payouts to bank.
- Account system / login / cloud backup.

## Bugs found in this audit and fixed
1. Plans page crashed after data reset / unknown plan value.
2. Marathi misdetected as Hindi (combining marks stripped in word counting) — JS + Python.
3. Clear English never reached the auto-switch confidence threshold.
4. Settings showed fake "18 of 100 messages" and never updated plan after upgrade — now real on-device counts.
5. "More" sheet unreachable (missing button) — More tab added to bottom nav.
6. Feed Like / "Let's do it" buttons were dead; dismissing all feed units resurrected them.
7. Typing indicator always visible and Library Media tab broken (`[hidden]` overridden by CSS).
8. Chat delegation cards never triggered (input cleared before handler read it).
9. Workflow "saved to Library" entry was overwritten/lost — now saved through the parity store.
10. Settings hub rows that went nowhere now explain themselves; hero chip corrected 27 → 36 connectors.
11. Speaking state had no 3D mouth pose; Wave button silent without 3D; feed instructions not persisted; export/reset missed parity data; background tasks stuck "running" after reload; chat intent false positives ("this"→hello, "birthday"→plan); icons script failure would have killed the whole app.
12. Tablet-width squeeze, small touch targets, composer crowding at 380px.

## Known limits to fix before production (not blockers for closed testing)
- Modal focus trapping / tab semantics / progressbar roles need an accessibility pass.
- Voice-note and attachment bubbles are session-only (not persisted as messages).
- Personality sliders (emoji/proactiveness) persist but don't change behaviour yet; tone setting likewise.
- Reminders don't notify; spaces have no real mini-app; library doesn't store file contents.
- Three.js loads from CDN (offline = SVG fallback); bundle it for the Android build.


## Play rejection-risk hardening (2026-12-21, second pass)
- **Target SDK 36 / Capacitor 8.7.1** (Play requires API 36 for new apps from 31 Aug 2026): minSdk 24, AGP 8.13.0, Gradle 8.14.3, CI JDK 21 / Node 22 / SDK 36. First CI run is the real build verification.
- Permissions pruned to INTERNET + RECORD_AUDIO (POST_NOTIFICATIONS/MODIFY_AUDIO_SETTINGS removed — unused); microphone feature optional.
- `allowBackup=false`, cleartext off, FileProvider narrowed to cache/images, release minify+shrink, signing fail-fast (no silent unsigned AAB).
- "Muse Mail" connector renamed **Rishu Mail** (trademark risk removed).
- Listing/privacy/console answers: Plus/Pro = **preview, not purchasable in v1**, in-app purchases = No until Play Billing ships; CDN (cdnjs) + browser speech-service disclosure added; support email in privacy policy.
- Service worker no longer registers inside native WebView (stale-shell risk); PWA manifest raster icons 192/512 + maskable added.
- Still cannot guarantee Google approval: identity review, signed AAB via CI secrets, closed testing (12 testers/14 days), real-device screenshots, and reviewer judgement remain.

## Zero-cost upgrade pass (2026-12-21, third pass)
- **Free-tier LLM router** (`rishu/free_llm.py`): Gemini/Groq/OpenRouter
  free models only (allowlist refuses paid ids), CostGuard-gated at ₹0,
  429 cooldown + fallthrough, local fallback, `GET /llm/status`.
  No key = local replies, honestly labelled. See `docs/FREE_LLM.md`.
- **Personality sliders real**: emoji level strips/limits/adds emoji,
  proactiveness appends next-step nudges, tone reshapes replies,
  voice-speed slider drives TTS rate.
- **Reminder notifications**: on-device Notification + service-worker
  showNotification + vibration while app open/installed; no server.
- **Library file content**: attachments ≤300KB stored on-device with
  Open/download; larger files honestly name-only.
- **Spaces mini-app templates**: habit/budget/study/workout/jobs/content
  with persisted entries and summaries (streak days, ₹ total, minutes).
- **Import** pairs with export (validated Rishu JSON, confirm first).
- **Accessibility**: modal focus trap + Escape close.
- **Feed** regenerates daily; ideas/feed/library persist on-device.
- DOM QA: 348 buttons clicked, 0 script load errors (jsdom limits:
  scrollIntoView/scrollTo not implemented there, fine in browsers).
