# Rishu — Play Store Listing Draft

Draft copy for a future Google Play submission. **Not live.** Every claim
below must be re-checked against the shipped build before submission; delete
anything that has not shipped by then. See
[PLAY_STORE_ROADMAP.md](PLAY_STORE_ROADMAP.md) for release gates.

## App identity

- **App name / title:** Rishu — Personal AI Agent
  (verify length and uniqueness in Play Console at submission)
- **Package name:** `com.rishijaishankarjayapriya.rishu`
- **Developer:** Rishi Jaishankar Jayapriya
- **Category:** Productivity (primary). Consider Tools as alternate; pick one
  in Play Console based on the final feature set.
- **Tags/keywords (for listing copy, not keyword stuffing):** personal AI
  assistant, AI agent, memory, reminders, daily briefing, task planner,
  voice assistant, productivity
- **Contact / support:** via GitHub profile
  https://github.com/rishijaishankarjayapriya (set the Play Console support
  email at submission; do not publish a personal inbox in this repo)
- **Privacy policy URL:** to be hosted publicly before submission; source
  text is [../PRIVACY.md](../PRIVACY.md)

## Short description (≤ 80 characters)

> Your personal AI agent with memory, briefings, and permission-gated tools.

Count and trim in Play Console; keep it truthful to the shipped build.

## Full description (draft)

> **Meet Rishu — your personal AI agent.**
>
> Rishu remembers what you ask it to, plans multi-step tasks, and prepares a
> calm daily briefing — while asking your permission before anything
> consequential happens. No silent actions. No memory you cannot see.
>
> **Memory you control**
> Tell Rishu what matters — preferences, facts, routines — and it recalls them
> across conversations. View everything it remembers, edit it, or delete it
> at any time.
>
> **Tools behind permission gates**
> When a task involves scheduling, writing, or sending, Rishu shows you
> exactly what it plans to do and waits for your approval.
>
> **Proactive briefings & reminders**
> Start the day with a briefing built from your tasks and memory, and let
> Rishu remind you about what you scheduled — only what you scheduled.
>
> **A character of its own**
> Rishu is an original ultra-cute cream-mint plush alien with a gold star
> antenna, huge purple-brown eyes, pink blush and a pastel lavender-pink
> hoodie, with a consistent, friendly personality,
> built to feel like a capable companion rather than a blank text box.
>
> **Private by design**
> Your memory and tasks are stored on your device. Rishu has no ads and does
> not sell your data. Optional features that need the microphone or
> notifications ask first, at the moment you use them.
>
> Rishu is actively developed. Features are added carefully, with the same
> rule throughout: useful first, honest always, and your permission before
> Rishu acts.

Pre-submission edits required: remove or adjust any paragraph whose feature
is not in the submitted build (especially voice/provider claims), and add
only store-compliant language about pricing/subscriptions if that ever
applies.

## Data safety draft (verify against the shipped build)

| Question | Draft answer (v0.1 design) |
| --- | --- |
| Data collected | None transmitted to the developer in the local-first design. Memory/tasks stay on device. |
| Data shared | None. If an opt-in LLM provider ships, prompts sent to that provider must be disclosed here before release. |
| Microphone | Used only for voice input at the moment of use; not recorded in background. Disclose per Play's current form if audio leaves the device for transcription. |
| Notifications | Local reminders/briefings the user scheduled. |
| Encryption in transit | N/A for local-only; required disclosure update if any network feature ships. |
| Data deletion | In-app: delete memory entries; uninstall removes local data. Provide a deletion path consistent with Play's current requirements if accounts ever ship. |

This table is a drafting aid, not legal advice. Complete the Play Console
data-safety form from the actual build's behaviour and the hosted privacy
policy, and keep all three consistent.

## Content rating notes

- Expected: general-audience productivity app; no user-generated public
  content, no social features, no ads in the current design.
- Complete the Play content-rating questionnaire honestly at submission,
  including any AI-generated-content questions Play asks at that time.
- If a real LLM provider ships, implement Play's then-current requirements
  for AI-generated content (e.g. in-app reporting) before submitting.

## Screenshot shot list (capture from the real app)

1. Chat home with Rishu character and a helpful exchange.
2. Memory view: "everything Rishu remembers," with delete control visible.
3. Approval prompt: a gated action asking permission, clearly worded.
4. Daily briefing screen.
5. Tasks/reminders list with a recurring briefing.
6. Voice input state (only if voice ships in that build).
7. Settings / privacy screen showing local-first controls.
8. Feature graphic: character art (`assets/character.svg` as source —
   cream-mint alien, gold star antenna, pastel hoodie) on a warm pastel
   background with the app name — no store badges or claims baked in.

Capture at Play's required sizes at submission time; do not submit mockups as
screenshots. `assets/app-mockup.svg` is a design reference, not a screenshot.

## Release checklist

- [ ] Listing copy matches shipped features; short description within limit
- [ ] Screenshots + feature graphic from the real build, correct sizes
- [ ] Icon: adaptive icon generated from `web/icons/` source art
- [ ] Privacy policy hosted at a public URL; linked in listing and in app
- [ ] Data-safety form and content rating completed from actual behaviour
- [ ] Signed AAB, `versionCode` incremented, target API verified current
- [ ] Permissions audited: microphone/notifications only, with rationale UI
- [ ] Internal → closed → production track progression per roadmap
- [ ] Release notes honest and specific; staged rollout configured
