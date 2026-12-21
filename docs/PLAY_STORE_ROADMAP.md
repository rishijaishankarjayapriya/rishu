# Rishu — Google Play Store Roadmap

The final goal for Rishu is a Google Play Store launch. This roadmap keeps
that goal concrete without pretending the app is ready today: **v0.1 is a
foundation, not a store submission.** Nothing here authorises publishing
until each gate below is actually met.

## Milestones

### v0.1 — Foundation (current)
- [x] Python core: orchestrator, memory, planner, tools, safety, scheduler,
      briefing, providers (offline mock), API, CLI
- [x] Web PWA in `web/`; original character and artwork in `assets/`
- [x] Capacitor configuration (`capacitor.config.json`, `package.json`)
- [x] Docs: architecture, API, product, security, privacy, listing draft
- [x] CI running the offline `unittest` suite

### v0.2 — Real capability + polish
- [ ] Pluggable real LLM provider (opt-in, user-supplied key, clear disclosure)
- [ ] Voice input/output on web; accessibility and design polish
- [ ] Memory export/import; settings screen; first-run consent for memory
- [ ] Host privacy policy at a stable public URL

### v0.3 — Android alpha
- [ ] Generate Capacitor Android project (`npx cap add android`)
- [ ] App icon + splash from `web/icons/` source art (adaptive icon)
- [ ] Notification permission flow for briefings/reminders; microphone flow
      for voice — each requested at moment of use, with rationale UI
- [ ] Verify current Play target-API-level requirement at build time and set
      `targetSdkVersion` accordingly (requirements change yearly — check the
      Play Console / Android developer docs at release, do not hard-code
      from this file)
- [ ] Signed AAB with upload key stored outside the repo; Play App Signing on
- [ ] Internal testing track; fix crashes/ANRs before widening

### v0.4 — Closed testing
- [ ] Play Console app created: listing from
      [PLAY_STORE_LISTING.md](PLAY_STORE_LISTING.md), category, content rating
      questionnaire, data-safety form matching [../PRIVACY.md](../PRIVACY.md)
- [ ] Real screenshots captured from the app (shot list in the listing draft)
- [ ] Closed-track testers; feedback loop; policy review (permissions,
      foreground services if any, exact-alarm use if any — avoid unless
      essential and justified)
- [ ] Meet Play's current closed-testing requirements for new personal
      developer accounts (verify the current rule in Play Console at the time)

### v1.0 — Production launch
- [ ] Production release with staged rollout
- [ ] Store listing final: title, descriptions, screenshots, feature graphic
- [ ] Support contact and privacy URL live; in-app privacy link
- [ ] Post-launch: monitor vitals, reviews, and policy updates; ship fixes
      through the same signed-AAB pipeline

## Release engineering checklist (every store build)

1. Bump `versionCode` (must increase every upload) and `versionName`.
2. `make test` green; manual smoke test of chat, memory, tasks, briefing,
   approvals, voice, notifications on a real device.
3. `npm run cap:sync` after any `web/` change; rebuild the AAB.
4. Confirm target API level meets Play's current requirement (verify at
   release time — see v0.3 note).
5. Confirm requested permissions match the data-safety form and privacy
   policy exactly. No permission without a feature and a rationale.
6. Sign with the upload key (outside git); keep keystore backups secure.
7. Upload AAB to the intended track only; write honest release notes.

## Policy watch-outs

- **Data safety form** must match actual behaviour (local storage, optional
  provider calls, microphone use). When in doubt, disclose.
- **Permissions:** microphone and notifications only, unless a shipped feature
  clearly needs more. Avoid sensitive permissions entirely in v1.
- **AI-generated content:** if a real provider ships, follow Play's current
  AI-content policies (user reporting/flagging where required — verify at
  release time).
- **No misleading claims:** listing copy must describe shipped features only.
  The draft in `PLAY_STORE_LISTING.md` is written that way; keep it so.

## What "not now" means

Until v0.3/v0.4 gates are met: no Play Console submission, no public APK/AAB
distribution claiming to be the store app, and no marketing that implies the
app is live on Google Play. The repo states the goal and the honest status.
