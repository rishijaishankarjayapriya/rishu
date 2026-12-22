# Rishu 1.2.0 (versionCode 3) — closed Alpha update, parent steps

Prepared 2026-12-22 ~19:25 IST. Files/docs only — nothing pushed, built in
CI, or uploaded by the preparer. Parent does GitHub + Play web steps.

- Play developer: rishuapp.official@gmail.com, ID 8756344299992417375
- App: Rishu: AI Companion, Play app 4973637477470951396,
  package `com.rishijaishankarjayapriya.rishu`
- Current Play: closed Alpha release 2, versionName 1.1.0, active.
  Local repo was stale at versionCode 1 / 1.0.0-rc.1 (docs/ANDROID_RELEASE.md
  still says so); no doc in the repo records the Play versionCode, so
  release 2 / 1.1.0 is reconciled as versionCode 2 and this update uses
  the next code. **Parent: verify in Play Console that the current Alpha
  release's versionCode is < 3 before uploading; if it is already ≥ 3,
  bump `android/app/build.gradle` above it (or use the workflow
  version_code override) — Play rejects reused/lower codes.**
- This update: **versionCode 3 / versionName 1.2.0**
  (`android/app/build.gradle` already bumped locally).
- Repo: github.com/rishijaishankarjayapriya/rishu (one-secret workflow;
  secret already added — never ask its value, never change/delete it).

## Source snapshot synced

- Polled source mtimes every 60 s from 19:17 IST; sources kept changing
  until 19:20:08 IST, then stable 4 min (confirmed 19:24:41 IST).
- Latest web files (IST): `web/privacy.html` 19:20:08 (11,108 B),
  `web/app.js` 19:19:54 (50,906 B), `web/autopay.js` 19:19:54 (15,619 B,
  md5 6c4f9062dd2a5ff915ab069877b691aa), `web/styles.css` 19:19:53,
  `web/index.html` 19:18:26 (43,693 B, md5 1c270b58bb8961a7344083f3f13c157b),
  `web/auth.js` 19:18:20 (8,093 B, new file,
  md5 3c5ab3b853ebab023492783e9ba8560a).
- Existing process followed: `npx cap sync android` (webDir `web/`).
  Android assets now include `auth.js` + `autopay.js` (previously missing)
  and md5-match `web/` for index/auth/autopay/app/styles/privacy.
- Tests: `python3 -m unittest discover -s tests` — **269 tests, OK
  (skipped=1)**. `node --check` passes on all 14 `web/*.js` files.

## What is actually in this build (honest)

- Email/password login/signup via new `web/auth.js`, **local-only**
  (accounts in device localStorage, salted SHA-256 password hash, 90-day
  session, no backend yet; registered email/phone ties to payment/access).
- Payment auto-verify via `web/autopay.js`: exact unique-paise UPI
  (Plus ₹299.xx / Pro ₹699.xx to 9047070597@fam), email + 12-digit UTR
  submission (Pending Verification), PAYVERIFY email record, FamApp alert
  match (~5-min check, UTR deduped), signed access code emailed, paste to
  unlock Plus/Pro for 30 days. Not a gateway webhook, not instant.
- Play Billing code is also prepared (billingclient 9.2.1 +
  RishuBillingPlugin, `web/billing.js`); code comment says Android
  subscriptions still go through Google Play Billing — but the UPI path
  above is also reachable in-app. See Risks.

## Play release notes (paste into closed Alpha release)

```
What's new in 1.2.0:
• Login/signup with email + password; your registered email is tied to your plan and access codes.
• Faster Plus/Pro payment verification: pay the exact UPI amount, submit your UTR, and your access code is emailed automatically after verification — paste it to unlock.
• Updated privacy page and payment help.
• Fixes and polish across chat, memory, workflows and voice.
```

## Exact parent steps

1. Push changed files to `rishu` repo `main` (workflow file
   `.github/workflows/android-release.yml` **unchanged** — do not touch it).
   Required set (CI runs `npx cap sync android`, so android assets
   regenerate in CI; do not push `android/app/src/main/assets/*` unless
   the push route makes it free):
   - `web/index.html`, `web/auth.js` (NEW), `web/autopay.js`,
     `web/app.js`, `web/styles.css`, `web/privacy.html`,
     `web/billing.js`, `web/language.js`, `web/parity.js`,
     `web/workflows.js`, `web/upgrade.js`, `web/resilience.js`,
     `web/service-worker.js`, `web/presence.js`, `web/character-img.js`
     (all changed in the 19:18–19:20 IST snapshot; pushing the whole
     `web/` folder is safest so nothing is missed)
   - `android/app/build.gradle` (versionCode 3 / versionName 1.2.0)
   - `docs/RELEASE_1.2.0_CLOSED_ALPHA_UPDATE.md` (this file),
     `docs/ANDROID_RELEASE.md` (version line updated)
   Commit message e.g. "Rishu 1.2.0 (code 3): login + payment auto-verify".
   Note: remote repo may have a `build` script local copy lacks; workflow
   already handles that. If remote `web/` differs from local, diff first —
   do not overwrite newer remote-only changes blindly.
2. GitHub → repo → Actions → "Android release AAB" → Run workflow →
   branch `main`, version_code **blank** (build.gradle already 3, unless
   Play check in step 4 forces higher). Wait green.
3. Tag `v1.2.0` on that commit (Releases → Draft new release → tag
   v1.2.0 → publish) and/or download artifact `rishu-release-aab` from
   the run. Note: unlike KadaiMate, Rishu's workflow has **no**
   softprops release-attach step — tag run produces only the artifact;
   download the artifact zip, extract `app-release.aab`, verify sha256
   against the workflow log.
4. Play Console (rishuapp.official@gmail.com) → Rishu: AI Companion
   (4973637477470951396) → Testing → Closed testing → Alpha track →
   first confirm current release versionCode < 3 → Create new release →
   upload AAB → confirm **3 (1.2.0)** → paste release notes above →
   Save → Review release → Start rollout to Alpha testers.
   No production (12 testers × 14 continuous days still required).
5. Before submitting, re-check Data safety / account declarations for
   new account creation + email/phone/UTR collection (see Risks).
6. Report to Rishi only when rollout actually started + review status.

## Risks — read before rollout

- **Play Billing policy (main risk):** Plus/Pro are digital subscriptions.
  Selling/unlocking them in-app via external UPI bypasses Google Play
  Billing, which Play policy generally requires for in-app digital
  goods/subscriptions — rejection/removal risk even though Play Billing
  code (9.2.1) is prepared. Decide with Rishi: route Android purchases
  through Play Billing and hide/disable the UPI unlock in the Android
  build before production, keep UPI for web only, or accept the risk in
  closed Alpha only. Do not claim policy compliance.
- **Account deletion:** account creation triggers Play's requirement for
  in-app account deletion + web deletion-request path; login is
  local-only, so verify the deletion/reset path and declarations match.
- **Data safety / privacy:** email, phone, UTR and PAYVERIFY records
  leave the device; `web/privacy.html` was updated in this snapshot —
  confirm the hosted privacy URL serves the new version and Data safety
  matches before submit.
- Local-only login: no server recovery, account lost on uninstall.
- Never change/delete the repo secret; same upload key as 1.1.0 required.
