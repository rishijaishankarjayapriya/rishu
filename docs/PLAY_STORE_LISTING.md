# Rishu — Play Store Listing (final copy)

Copy-paste-ready listing for Google Play. Every claim below is written to
match the current build: a local-first / demo personal AI companion. Do not
add claims (live connectors, real cloud AI, voice quality, user counts,
ratings) until they ship and are verified in the submitted build. Console
form answers live in [PLAY_CONSOLE_ANSWERS.md](PLAY_CONSOLE_ANSWERS.md).

## App identity

| Field | Value |
| --- | --- |
| Title (24 / 30 chars) | `Rishu: Personal AI Agent` |
| Package name | `com.rishijaishankarjayapriya.rishu` |
| Developer | Rishi Jaishankar Jayapriya |
| Category | **Productivity** |
| Contains ads | No |
| In-app purchases | Yes — subscriptions (Plus / Pro, via Google Play Billing) |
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
Your cute AI companion with memory, briefings and permission-first tools.
```

## Full description (2,169 / 4,000 characters — paste exactly)

```
Meet Rishu — your cute personal AI companion. Rishu is an original cream-mint plush alien with a gold star antenna, here to help you remember, plan and stay gently on top of your day.

CHAT WITH MEMORY YOU CONTROL
Tell Rishu what matters — preferences, facts, routines — and it recalls them in later chats. Everything Rishu remembers is stored on your device, and you can view, edit or delete any memory at any time. No memory you cannot see.

YOUR DAY, GENTLY PLANNED
Start with a calm daily briefing built from your tasks and goals, keep goals with visible progress, and get reminders for exactly what you scheduled — nothing more, no noise.

PERMISSION-FIRST, ALWAYS
Rishu asks before anything consequential. Connector screens (Gmail, Calendar, Drive, Spotify and more) are a preview in this version: nothing is accessed until you explicitly connect an account, and when connectors go live Rishu will ask for your approval before sending, changing or deleting anything.

PRIVATE BY DESIGN
Local-first storage, no Rishu account, no ads, no analytics, and your data is never sold. Microphone and notification permissions are opt-in and requested only when you use voice input or schedule a reminder. Delete a single memory in the app, or clear app storage / uninstall to remove everything.

FREE TO START, PLUS & PRO WHEN YOU WANT MORE
Free includes 100 messages and 100 memories a month. Plus (₹299/month or ₹2,499/year) raises limits and adds voice minutes. Pro (₹699/month or ₹5,999/year) adds the highest limits, all integrations and priority. Subscriptions are billed through Google Play, you can cancel anytime in Google Play, and cancelling never deletes your memory or data. Fair-use limits apply to "unlimited" features.

HONEST AND IN ACTIVE DEVELOPMENT
Rishu is an early, actively developed app. Features marked demo or preview in the app are exactly that, and the core experience runs on your device. New capabilities are added carefully, with the same rule throughout: useful first, honest always, and your permission before Rishu acts.

Rishu is an original character and product by Rishi Jaishankar Jayapriya, not affiliated with any other AI assistant.
```

Character count verified by script against the block above (2,169 chars);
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
| `store-assets/adaptive-icon-foreground.png` | 432×432 | Adaptive icon foreground (transparent; character badge inside central safe zone). Pair with background colour `#DFF6EA` in the adaptive-icon XML |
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
  contact via GitHub, deletion instructions).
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
and optional Plus/Pro subscriptions via Google Play. Connectors are a
preview in this version. Thank you for trying Rishu!
```

## Pre-submission checklist (listing only)

- [ ] Title ≤ 30 chars, short description ≤ 80, full description ≤ 4,000 (console counters)
- [ ] Every claim in the copy matches the submitted build; demo/preview features labelled as such
- [ ] Screenshots replaced with real device captures (mockups removed)
- [ ] Icon 512×512 and feature graphic 1024×500 uploaded from `store-assets/`
- [ ] Privacy policy URL live, public, and linked in console + in-app
- [ ] Category = Productivity; tags chosen; ads = No; in-app purchases declared
- [ ] Data safety, content rating, target audience and app access completed per [PLAY_CONSOLE_ANSWERS.md](PLAY_CONSOLE_ANSWERS.md)
