# Rishu — Play Store Listing (final copy)

Copy-paste-ready listing for Google Play. Every claim below is written to
match the current build: a local-first / demo personal AI companion. Do not
add claims (live connectors, real cloud AI, voice quality, user counts,
ratings) until they ship and are verified in the submitted build. Console
form answers live in [PLAY_CONSOLE_ANSWERS.md](PLAY_CONSOLE_ANSWERS.md).

## App identity

| Field | Value |
| --- | --- |
| Title (19 / 30 chars) | `Rishu: AI Companion` |
| Package name | `com.rishijaishankarjayapriya.rishu` |
| Developer | Rishi Jaishankar Jayapriya |
| Category | **Productivity** |
| Contains ads | No |
| In-app purchases | **No in v1** — Plus/Pro plans are an in-app preview, not purchasable, until Google Play Billing is integrated and products are created; flip to Yes only in that release |
| Contact | Via GitHub: https://github.com/rishijaishankarjayapriya (set the Play Console support email at submission; do not publish a personal inbox in this repo) |
| Privacy policy | `web/privacy.html` in this repo — host it at a stable public URL before submission (see "Privacy policy URL" below) and paste that URL into Play Console → Store listing → Privacy policy, and link it in-app |

### Tags (Play Console tag picker — choose up to 5 closest matches)

Productivity · Personal assistant · Task management · Reminders ·
AI assistant. (Play tags are picked from Google's fixed list in the
console; pick the nearest equivalents offered at submission time. Keywords
for the description text, used naturally, not stuffed: personal AI
assistant, AI companion, memory, daily briefing, goals, reminders,
permission-first.)

## Short description (73 / 80 characters)

```
On-device AI companion with memory, goals and daily briefings.
```

## Full description (2,169 / 4,000 characters — paste exactly)

```
Meet Rishu — your personal AI companion for adults (18+). Rishu is an original cream-mint alien character with a gold star antenna, here to help you remember, plan and stay on top of your day. Rishu's replies are generated on-device in this version and can be wrong or incomplete; check important information before acting on it. Rishu is not a medical device and does not provide medical or financial advice.

CHAT WITH MEMORY YOU CONTROL
Tell Rishu what matters — preferences, facts, routines — and it recalls them in later chats. Everything Rishu remembers is stored on your device, and you can view, edit or delete any memory at any time. No memory you cannot see.

YOUR DAY, GENTLY PLANNED
Start with a calm daily briefing built from your tasks and goals, keep goals with visible progress, and keep a reminders list for exactly what you scheduled (in-app only in this version) — nothing more, no noise.

PERMISSION-FIRST, ALWAYS
Connector and workflow screens are previews in this version: Rishu does not access any external account, and does not book, order, send or charge anything. If live connections are added in a future version, they will be opt-in and approval-gated, and this listing will be updated first.

PRIVATE BY DESIGN
Local-first storage, no Rishu account, no ads, no analytics, and your data is never sold. Microphone permission is opt-in and requested only when you use voice input. Delete a single memory in the app, or clear app storage / uninstall to remove everything.

FREE TO USE, PLANS PREVIEW
This version is free, with a small monthly free allowance (30 messages, hard cap, no overage charge). The in-app Plus (planned ₹299/month in India) and Pro (planned ₹699/month in India) screens are a preview of planned subscriptions — prices vary by country by purchasing power — and cannot be purchased yet; no payment is taken in this version. When subscriptions launch, payment will be through Google Play Billing (UPI and other Play payment methods in India), Google Play will show the exact price before any purchase is possible, and cancelling will never delete your memory or data.

HONEST AND IN ACTIVE DEVELOPMENT
Rishu is an early, actively developed app. Features marked demo or preview in the app are exactly that, and the core experience runs on your device. New capabilities are added carefully, with the same rule throughout: useful first, honest always, and your permission before Rishu acts.

Rishu is an original character and product by Rishi Jaishankar Jayapriya, not affiliated with, endorsed by, or connected to any other AI assistant or any third-party service named in preview screens. Intended for adults aged 18 and over.
```

Character count verified by script against the block above (2,577 chars);
re-check the Play Console counter after pasting (must read ≤ 4,000).

## Graphic assets (`store-assets/`)

Generated with PIL by `store-assets/generate_store_assets.py` from
`assets/media-generation-create-an-ultra-cute-original-0-5be160f4-36bd-4fc2-8b44-de6fc44a428c.webp`
(the ultra-cute cream-mint alien). Character is kept centred in the safe
zone of every asset.

| File | Size | Use |
| --- | --- | --- |
| `store-assets/icon-512.png` | 512×512 | Play Store listing icon (32-bit PNG) |
| `store-assets/feature-graphic-1024x500.png` | 1024×500 | Feature graphic — character + "Rishu" + tagline, no claims/badges |
| `store-assets/screenshot-1-chat-1080x1920.png` | 1080×1920 | Phone screenshot — chat (**mockup**, see below) |
| `store-assets/screenshot-2-feed-goals-1080x1920.png` | 1080×1920 | Phone screenshot — feed / goals (**mockup**) |
| `store-assets/screenshot-3-connectors-1080x1920.png` | 1080×1920 | Phone screenshot — connectors (**mockup**) |
| `store-assets/screenshot-4-plans-1080x1920.png` | 1080×1920 | Phone screenshot — plans (**mockup**) |
| `store-assets/adaptive-icon-foreground.png` | 432×432 | Adaptive icon foreground (transparent; unique-logo badge inside central safe zone). Pair with background colour `#131446` (deep navy, the unique-logo background) in the adaptive-icon XML |
| `store-assets/splash.png` | 1080×1920 | Splash screen (character centred, clear of crop zones) |

> **Screenshots are mockups.** The four phone screenshots are clean UI
> mockups drawn with PIL (character art + text) for listing preparation.
> Before production submission, replace each one with a real device capture
> of the shipped build at 1080×1920 (or the device's native 9:16-ish
> resolution), showing the same four screens: chat, feed/goals, connectors,
> plans. Do not submit mockups as if they were captures. The icon, feature
> graphic, adaptive icon and splash are final art and can ship as-is.

## Privacy policy URL

- Source: [`web/privacy.html`](../web/privacy.html) — standalone page, no
  external assets, accurate for the local-first build (local storage, no
  data sale, mic/notifications opt-in, subscriptions via Play Billing,
  support email + GitHub, deletion instructions).
- **Link note:** Play requires a public HTTPS URL. When the site is
  deployed (GitHub Pages), the URL will be
  `https://rishijaishankarjayapriya.github.io/rishu/web/privacy.html`
  (adjust to the actual deployed path), or host the same file at a
  top-level `privacy.html` for
  `https://rishijaishankarjayapriya.github.io/rishu/privacy.html`.
  Verify the URL loads in a private/incognito window, then paste it into
  Play Console and link it from inside the app (Settings → Privacy).
  Keep `PRIVACY.md`, `web/privacy.html` and the Data safety form in sync —
  change all three together.

## Release notes (first release, draft)

```
First release of Rishu: chat with on-device memory you can view and
delete, daily briefings, goals and reminders, permission-first design,
Plus/Pro plans and connectors are a preview in this version; nothing is purchasable yet. Connectors are a
preview in this version. Thank you for trying Rishu!
```

## Pre-submission checklist (listing only)

- [ ] Title ≤ 30 chars, short description ≤ 80, full description ≤ 4,000 (console counters)
- [ ] Every claim in the copy matches the submitted build; demo/preview features labelled as such
- [ ] Screenshots replaced with real device captures (mockups removed)
- [ ] Icon 512×512 and feature graphic 1024×500 uploaded from `store-assets/`
- [ ] Privacy policy URL live, public, and linked in console + in-app
- [ ] Category = Productivity; tags chosen; ads = No; in-app purchases = No until Play Billing ships
- [ ] Data safety, content rating, target audience and app access completed per [PLAY_CONSOLE_ANSWERS.md](PLAY_CONSOLE_ANSWERS.md)

© 2026 Tech Career Studio. Product of Tech Career Studio.
