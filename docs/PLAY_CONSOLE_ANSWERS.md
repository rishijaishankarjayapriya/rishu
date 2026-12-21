# Rishu — Play Console Answers & Release Plan

Fill-in answers for every Play Console form, written for the current build:
**local-first / demo, no account, no ads, no analytics, opt-in mic only, no notifications permission, Plus/Pro preview not purchasable in v1.** If the submitted
build changes (live connectors, cloud AI provider, accounts, analytics),
update this file, `web/privacy.html` and the Data safety form together
*before* submitting that build. Listing copy: [PLAY_STORE_LISTING.md](PLAY_STORE_LISTING.md).
Plan/pricing source of truth: [SUBSCRIPTIONS.md](SUBSCRIPTIONS.md).

---

## 1. Data safety form (App content → Data safety)

Answer for the local-first build. Play's definition: "collected" = data
transmitted off the device to the developer or a third party. Data stored
only on-device is not "collected".

| Question | Answer |
| --- | --- |
| Does your app collect or share any of the required user data types? | **No** — memory, tasks, goals, settings and chat stay in on-device local storage; the bundled demo provider runs on-device; only network use is an optional 3D-library CDN fetch carrying no user data (disclose in privacy policy; if the submitted Android build bundles it, no network data at all). No analytics, no ads SDK, no crash telemetry. |
| Is all user data encrypted in transit? | Not applicable (no data transmitted). If Play forces a choice, the form's "no data collected/shared" path skips this. |
| Do you provide a way for users to request data deletion? | **Yes** — in-app: delete any memory/task/goal; full deletion: clear app storage or uninstall (no account/server copy exists). State this in the form's deletion field and in `web/privacy.html`. |
| Data types collected / shared (personal info, financial, location, messages, audio, files, app activity, device IDs…) | **None** for every category. |
| Microphone / audio | Voice notes are opt-in, recorded locally, never uploaded. Browser speech-recognition (web only) may use the browser vendor's speech service — disclose in privacy policy; verify behaviour in the submitted Android WebView build and declare Audio collected/shared if it transmits. If a future build sends audio off-device for transcription, declare **Audio → Voice or sound recordings: collected, app functionality, optional, not shared** before shipping it. |
| Notifications | No POST_NOTIFICATIONS permission in v1; reminders are in-app only, no push. |
| Purchases | None in v1 — Plus/Pro is a non-purchasable preview. When Play Billing ships, Google processes payment; declare per Play guidance then. |
| Third-party sharing | **None.** No data is sold or shared. Future opt-in connectors / AI providers must be declared as sharing/collection before they ship. |

Re-verify against the actual AAB before submitting: check merged manifest
permissions, bundled SDKs, and network calls. The form, the privacy policy
and the app's real behaviour must agree — mismatches are a common rejection.

## 2. Content rating questionnaire (App content → Content rating)

Category: **Utility / Productivity** (choose the questionnaire's
productivity/utility path if offered). Expected outcome: Everyone / PEGI 3
equivalent — the console assigns the rating, not us.

| Question | Answer |
| --- | --- |
| Violence (realistic/cartoon, blood, etc.) | No |
| Sexual content / nudity | No |
| Profanity / crude humour | No |
| Controlled substances (alcohol, tobacco, drugs) | No |
| Gambling / simulated gambling / contests with prizes | No |
| Horror / fear content | No |
| User-generated content shared with others | No — chat/memory are private and on-device; nothing is published or shared between users |
| Users can communicate / interact with each other | No |
| Shares user location with others | No |
| Digital purchases | **No in v1** (preview only, nothing purchasable); flip to Yes only in the Play Billing release |
| Contains ads | No |
| AI-generated content (if asked) | The app contains an AI companion that generates replies on-device (demo provider). Answer any AI questions truthfully for the shipped build; if a real LLM provider ships, add Play's then-required in-app reporting/flagging for AI-generated content before submitting. |
| Unrestricted internet access / web browsing | No (no in-app browser in this build; re-check if links open externally) |

## 3. Target audience & content (App content → Target audience)

| Question | Answer |
| --- | --- |
| Target age group | **18 and over** (adults). Rishu is a general-audience productivity tool, not directed at children; selecting adults-only keeps it out of the Families programme and its extra requirements. Do not select any under-13 / teen bracket. |
| Appeal to children | No — character is cute, but the app is a productivity assistant for adults; store listing, screenshots and copy are written for adults. |
| Families policy / Designed for Families | Not participating. |

## 4. Ads declaration (App content → Ads)

- **Contains ads: No.** No ad SDK, no advertising identifiers.
- If ads are ever added: flip this declaration, update Data safety
  (advertising ID), the privacy policy and the listing in the same release.

## 5. App access (App content → App access)

- **All functionality is available without special access** — no login, no
  account, no paywall blocking the core app (Free tier: 30 messages,
  50 memories, 10 voice minutes, 1 proactive task per month, connector
  previews only, standard speed; Plus/Pro raise limits and are a
  preview in this version — planned India INR pricing, UPI via Google
  Play Billing at launch, no purchase possible in v1).
- Reviewer notes to paste if a text field is offered:

  > No account or credentials are needed; all features are available
  > immediately. Connector screens are a labelled preview in this version
  > and do not access external accounts. Subscriptions (Plus/Pro) are
  > optional and can be tested with Play Billing test instruments; the
  > Free tier needs no purchase.

- If a future build adds login-gated features, provide a demo account here.

## 6. Other App content declarations

| Declaration | Answer |
| --- | --- |
| Privacy policy URL | Public HTTPS URL of `web/privacy.html` (see PLAY_STORE_LISTING.md link note) |
| Government / news / COVID / financial features | None — answer No to each |
| Health apps declaration | Not a health app |
| Data deletion (account) | No accounts exist; deletion = in-app delete + clear storage/uninstall (Section 1) |
| Permissions | Microphone (voice input, opt-in) and Internet (optional 3D CDN) only. No location, contacts, SMS, call log, or broad storage. Justify each in the console if prompted; remove any permission the build doesn't use. |

---

## 7. Closed testing plan (required for new personal developer accounts)

Google requires new personal Play developer accounts to run a **closed test
with at least 12 testers opted in for at least 14 continuous days** before
applying for production access. Plan for 15–20 testers so dropouts don't
break the count. (Verify the current requirement in Play Console at setup —
Google adjusts it.)

### Steps

1. **Create the app** in Play Console (Section 9) and complete the store
   listing, Data safety, content rating, target audience, ads and app
   access forms (Sections 1–6) — a closed track needs a compliant listing.
2. **Upload the signed AAB** to **Testing → Closed testing**, create a
   track (e.g. `closed-alpha`), add release notes.
3. **Create a tester list**: an email list (Google accounts) or a Google
   Group. Email list is simplest for 12–20 people.
4. **Recruit 15–20 testers** (below), add their Google-account emails,
   save, and send each tester the **opt-in link** from the track page.
   Testers must open the link, accept, then install from Play — installing
   the APK directly does not count.
5. **Day 0 check:** confirm in the console that ≥12 testers show as opted
   in. The 14-day clock runs on opted-in testers; keep all 12+ opted in
   continuously — if someone opts out, replace them immediately and expect
   the clock to need the full period at ≥12.
6. **Run the 14 days:** ship at least one update mid-test (fix + release
   notes) to show active testing; collect feedback (below); reply to
   tester feedback in the console.
7. **After 14 continuous days at ≥12 testers:** apply for production access
   in Play Console (Dashboard → "Apply for production"), answering Google's
   questions about testing feedback and changes made. Keep the closed track
   running until production is approved.

### Recruitment (where the 12+ testers come from)

- Friends/family with Android phones (ask for the Google account email on
  their Play Store).
- MuseWithRishi audience: a community post / story asking for 15 Android
  testers — frame it honestly ("early version, feedback wanted"), collect
  emails via a form, never post the opt-in link publicly with personal data.
- Developer communities: indie/Android Discord servers, Reddit
  r/androidapps testing threads, local meetups — offer reciprocal testing.
- Screen for: Android device, willing to keep the app installed 14+ days,
  willing to send at least 2–3 pieces of feedback.

### Feedback loop

- In-app / email feedback prompt + a short form (what broke, what's
  confusing, what would make you pay for Plus).
- Ask testers to test: first chat, saving/deleting a memory, briefing,
  reminder notification, plans screen (test purchase), mic permission flow.
- Log every issue, fix crashers first, push one mid-test update, and keep
  notes — Google's production-access application asks what testers said and
  what you changed.
- Thank testers; offer Plus free for a period at launch (via promo codes)
  if desired.

## 8. Subscription products (Monetize → Products → Subscriptions)

Create four subscription products mirroring `docs/SUBSCRIPTIONS.md` exactly.
India is the anchor (Plus Rs299 / Pro Rs699). Set other regions from
the purchasing-power table in `docs/GLOBAL_PRICING.md` (US Plus
USD 7.99/mo, UK GBP 6.99, EU EUR 7.99, Gulf AED 29.99, Pakistan
PKR 799, Bangladesh BDT 399, etc.) — do not accept Play's automatic
conversion of the INR price. Play may round to its price points and
handle tax per market; exact shelf price is Play's localized price.

| Product ID | Name | Billing period | Price (IN) | Notes |
| --- | --- | --- | --- | --- |
| `rishu_plus` | Rishu Plus | Monthly, auto-renewing | ₹299 | Base plan: `monthly` |
| `rishu_plus` | Rishu Plus | Yearly, auto-renewing | ₹2,499 | Base plan: `yearly`, ≈₹208/mo, save 30%; 7-day free-trial offer |
| `rishu_pro` | Rishu Pro | Monthly, auto-renewing | ₹699 | Base plan: `monthly` |
| `rishu_pro` | Rishu Pro | Yearly, auto-renewing | ₹5,999 | Base plan: `yearly`, ≈₹500/mo, save 28%; 7-day free-trial offer |

Setup steps per product:

1. Monetize → Products → Subscriptions → **Create subscription**; enter the
   product ID exactly as above (IDs are permanent — double-check spelling).
2. Add name + description (truthful limits from SUBSCRIPTIONS.md; mention
   fair use for "unlimited", cancel anytime in Google Play).
3. Add a **base plan**: auto-renewing, correct period, price ₹299 / ₹2,499 /
   ₹699 / ₹5,999 for India; enter other regions from
   docs/GLOBAL_PRICING.md country by country.
4. Yearly plans: add a **7-day free trial offer** (new subscribers only,
   one per user). Monthly plans: no trial initially.
5. Enable **grace period 7–14 days** and account hold; entitlements stay
   paid during grace, fall back to Free on hold, data always retained.
6. Activate each product. Test with **license testers** (Settings →
   License testing) + Play Billing test instruments before release —
   including upgrade (Plus→Pro proration), downgrade (deferred), cancel,
   restore purchases, and expiry → Free with memory intact.
7. Server-side: verify purchase tokens with the Play Developer API,
   acknowledge within 3 days, and consume RTDN for renew/cancel/grace/
   hold/expire. Never trust client-only entitlement checks in production.
8. In-app paywall must show price, period, yearly per-month equivalent and
   saving, "Cancel anytime in Google Play", and the downgrade promise —
   no fake countdowns or pre-ticked trials.

## 9. Release checklist (step by step)

### A. Developer account — Rishi must do this personally

- [ ] Create a Google Play developer account at play.google.com/console
      with the Google account that will own the app long-term.
- [ ] Pay the **one-time US$25 registration fee** (card in Rishi's name).
- [ ] Complete **identity verification** (government ID + address; for a
      personal account Google verifies the individual). This cannot be
      delegated — Rishi must do it himself.
- [ ] Choose account type **Personal** (organisation accounts need a D-U-N-S
      number and skip the closed-testing requirement, but only choose this
      if a real registered organisation exists).
- [ ] Set developer name **Rishi Jaishankar Jayapriya**, support email, and
      payments profile (bank + tax info) if subscriptions will be sold —
      required before paid products can go live.

### B. App setup in Play Console

- [ ] Create app: name `Rishu: Personal AI Agent`, default language
      English (India) or English (US), App (not game), Free (with in-app
      purchases).
- [ ] Store listing: paste title / short / full description from
      PLAY_STORE_LISTING.md; category **Productivity**; tags; contact email.
- [ ] Upload graphics from `store-assets/`: icon-512, feature graphic,
      and **real device screenshots** replacing the four mockups.
- [ ] Privacy policy URL live and pasted in (verify in incognito).
- [ ] Complete App content: Data safety, content rating, target audience
      (18+), ads (No), app access (no login), and other declarations
      (Sections 1–6).
- [ ] Create the four subscription products (Section 8) and activate them.

### C. Build

- [ ] Signed **AAB** (Play App Signing enrolled; upload key backed up
      securely — losing it blocks updates).
- [ ] `versionCode` incremented, `versionName` set, target API level meets
      Play's current requirement for new apps.
- [ ] Permissions audited: mic + notifications only, each with in-app
      rationale before the system prompt.
- [ ] No debug flags, no test endpoints, demo/preview features labelled.
- [ ] Test on a real device: install, chat, memory save/delete, briefing,
      reminder, plans + test purchase, restore, uninstall/reinstall.

### D. Testing tracks

- [ ] Internal testing first (own devices) → fix blockers.
- [ ] Closed testing: ≥12 testers opted in, **14 continuous days**
      (Section 7), at least one mid-test update, feedback logged.
- [ ] Apply for production access with testing summary.

### E. Production release & staged rollout

- [ ] Promote the tested AAB to Production (or upload final build);
      release notes honest and specific.
- [ ] **Staged rollout:** start at **10–20%** for 2–3 days, watch Android
      vitals (crashes/ANRs), reviews and subscription conversion; then
      50%, then 100% if clean. Halt rollout immediately on a crash spike.
- [ ] Monitor: Play Console vitals, ratings/reviews (reply helpfully),
      RTDN subscription events, refund/voided purchases.
- [ ] Post-launch: keep listing claims, Data safety and privacy policy in
      sync with every release; never ship a feature the listing doesn't
      describe or describe one that hasn't shipped.
