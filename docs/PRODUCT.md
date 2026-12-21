# Rishu — Product Notes

## What Rishu is

Rishu is an original premium personal AI agent platform by
Rishi Jaishankar Jayapriya. It combines long-term memory, multi-step planning,
permission-gated tools, proactive scheduled tasks and briefings, voice, and a
consistent original character — Rishu, an ultra-cute cream-mint plush alien companion
(single gold star antenna, huge purple-brown eyes, pink blush, pastel
lavender-pink hoodie)
designed from scratch for this project.

Rishu is inspired by the personal-agent category. Its name, character,
artwork, and code are original; it is not affiliated with, endorsed by, or
derived from any other AI assistant product, and it copies no other product's
branding or assets.

## Who it is for

- Individuals who want an assistant that remembers context across sessions
  without surrendering control of that memory.
- Builders and professionals who want proactive help (briefings, reminders,
  follow-ups) with explicit approval before anything consequential happens.
- Privacy-conscious users who prefer local-first software they can inspect.

## Product principles

1. **Memory with consent.** Rishu remembers what you ask it to, shows you
   everything it holds, and forgets on request.
2. **Ask before acting.** Consequential actions pass a permission gate. The
   user always sees what is about to happen.
3. **Proactive, not noisy.** Scheduled briefings and reminders exist to save
   attention, not spend it. Frequency and content are user-controlled.
4. **Character with substance.** A consistent, friendly professional persona —
   but usefulness first; personality never substitutes for capability.
5. **Honest capability.** Roadmap features are labelled as roadmap, in the
   README, in the app, and in store materials. Nothing is claimed before it
   ships.

## Core experience (target)

- **Chat** with context: Rishu recalls relevant memory and explains actions.
- **Memory view:** everything remembered, editable and deletable.
- **Tasks & briefings:** recurring/one-off tasks; a calm daily briefing.
- **Approvals:** clear, specific prompts before gated actions run.
- **Voice:** speak to Rishu and hear replies (web first, native on Android).

## Current state (v0.1)

Foundation release: Python core (orchestrator, memory, planner, tools,
safety, scheduler, briefing, providers, API, CLI), offline mock provider,
installable web PWA, Capacitor-ready Android packaging. No accounts, no cloud
sync, no bundled real LLM. Google Play Store launch is the final goal and a
later milestone — see [PLAY_STORE_ROADMAP.md](PLAY_STORE_ROADMAP.md).

## Non-goals

- No social feed, no public profiles, no advertising.
- No silent data collection; no selling or sharing personal data.
- No autonomous consequential action without a gate.
- No imitation of any existing assistant's brand, character, or assets.
