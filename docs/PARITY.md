# Rishu — Companion Parity Checklist

Goal: every small thing a premium personal AI companion does, with Rishu's own
original ultra-cute cream-mint alien character (gold star antenna, pastel lavender-pink hoodie) and branding. Honest status per surface:
**Demo** = working in this repo (local/simulated), **Roadmap** = needs real
accounts, providers, or native Android work before it is real.

| Surface | Status | Notes |
| --- | --- | --- |
| 3D animated character (moods, gestures, lip-sync, head-tracking) | ✅ Demo | Three.js geometry alien; SVG fallback offline/reduced-motion |
| Character artwork everywhere (icon, avatar, onboarding, chat, paywall, feed, loading) | ✅ Demo | Exact cream-mint alien design; embedded data-URI + SVG |
| Outfits matched to plans + accessories (glasses, sunglasses, cap, headphones) | ✅ Demo | Pastel hoodie variants: royal-lavender Pro-gated, mint Plus-gated |
| Chat with typing/thinking/talking states | ✅ Demo | Local simulated replies; real LLM provider is roadmap |
| Voice input + voice notes (record/play/waveform) | ✅ Demo | Web Speech + MediaRecorder where available |
| Reactions, one-tap options, approval cards, attachments | ✅ Demo | Attachments save to Library |
| Proactive Feed + morning briefing + daily check-in | ✅ Demo | Generated locally from tasks/goals/memory |
| Goals + tracking, reminders/schedules | ✅ Demo | Local; push notifications roadmap (Android) |
| Memory + people/relationships | ✅ Demo | Local, inspectable, forgettable |
| Connectors hub (Gmail, Calendar, Drive, Instagram, YouTube, Spotify, GitHub, WhatsApp) | 🧪 Demo states | Permission-state simulation; real OAuth connections roadmap |
| Secure Vault + approval queue | 🧪 Demo | Labels only — passwords never in chat; real secure capture roadmap |
| Browser/task delegation cards + background task status | 🧪 Demo | Simulated progress; real workers/browser roadmap |
| Files/Library | ✅ Demo | Local list; cloud sync roadmap |
| Spaces / mini-apps | ✅ Demo | Create/log/open locally; generated apps roadmap |
| Ideas | ✅ Demo | Try-it hands off to chat |
| Personality settings (tone, emoji, proactiveness, voice speed) | ✅ Demo | Stored locally |
| Subscriptions Free/Plus/Pro | ✅ Demo | Play Billing + server verification roadmap |
| Accounts, cloud sync, real LLM, push notifications | ❌ Roadmap | Privacy-reviewed, later milestones |
| Play Store launch | ❌ Roadmap | Final goal; $25 one-time developer account at launch stage |

Legend: ✅ working demo · 🧪 simulated surface · ❌ not yet.

## A–Z workflow matrix ("Do anything")

Every workflow below has a functional demo flow in the app
(prepare → approval gate for external/payment → honest result → Library)
and core logic in `rishu/parity.py` (`WorkflowEngine`). Production needs
the named integration; the demo never fakes completion.

| Workflow | Demo flow | Production integration |
| --- | --- | --- |
| Shopping 🛍️ | ✅ compare + approval checkout | Merchant/catalog APIs + wallet |
| Flights ✈️ / Hotels 🏨 / Trip planning 🗺️ | ✅ search-compare-approve | Flight/lodging/travel APIs |
| Restaurants 🍽️ / Food 🍔 / Groceries 🧺 | ✅ cart/table + approval | Reservation & delivery platforms |
| Documents & decks 📄 | ✅ draft → Library | Document rendering |
| Research & search 🔎 | ✅ cited-summary flow | Web search API |
| Image 🎨 / Video 🎬 / Audio 🎙️ generation | ✅ studio flow → Library | Media model APIs |
| Messaging 💬 / Calls 📞 | ✅ draft + approval | Messaging connectors / telephony |
| Notifications 🔔 | ✅ center, toggles, quiet hours | Push (FCM) on Android |
| Wallet & payments 👛 | ✅ methods, limits, approval | Play Billing / payment wallet |
| Browser tasks 🌐 | ✅ delegation + status | Browser automation |
| Email ✉️ / Calendar 📅 / Files 📁 | ✅ connector flows | Gmail/Calendar/Drive connectors |
| Music 🎵 / Social 📸 | ✅ playlist/post approval flows | Music/social connectors |
| Health 💚 / Finance 💰 / Learning 📚 / Smart home 🏠 | ✅ review/plan flows | Health, finance, content, home APIs |
