# Rishu Privacy Policy

_Last updated: 2026-12-22 · Applies to: Rishu 1.0.0-rc.3 (web PWA, CLI, local API, Android app). Canonical policy: web/privacy.html — this file mirrors it._

Rishu is a personal AI agent by Rishi Jaishankar Jayapriya. This policy
explains what data Rishu handles, where it lives, and the control you have.
It is written to match what the software actually does; if behaviour changes,
this policy changes first or in the same release.

## Summary

- **Local-first.** Your memory entries, tasks, and settings are stored on
  your own device/machine. The optional account (name, phone, email, salted
  password hash) is stored only in this browser; there is no Rishu cloud
  account service.
- **No telemetry, no ads, no tracking.** Rishu does not collect analytics,
  does not show advertising, and does not sell or share personal data.
- **Offline core.** The bundled provider runs on-device. The optional 3D library may load from cdnjs (standard web request only, no Rishu data); browser speech recognition may use the browser vendor's speech service. Plus/Pro plans are a preview — nothing is purchasable in this version. Intended for adults 18+.
- **You control memory.** Everything Rishu remembers can be viewed and
  deleted by you, at any time.

## Data Rishu stores (locally)

| Data | Why | Where |
| --- | --- | --- |
| Memory entries you ask Rishu to save (facts, preferences) | So Rishu can recall context across sessions | Local store on your device/machine |
| Scheduled tasks and briefing preferences | Reminders and daily briefings | Local store |
| Chat turns in the current session | To maintain conversation context | Session only, unless you save something to memory |
| App settings | Your configuration choices | Local store |

Deleting a memory entry removes it from the local store. Uninstalling the app
/ deleting the project data removes local data, subject to your own backups.

## Data Rishu does not collect

- No plain-text passwords (optional local account stores a salted hash only, on-device).
- No contacts or location. Files/photos are stored only if you attach them
  yourself, on this device.
- No advertising identifiers, analytics events, or crash telemetry in v0.1.

## Microphone and notifications (Android, when released)

- **Microphone** is requested only if you use voice input, and only at that
  moment. Audio is used to transcribe your request; Rishu does not record in
  the background.
- **Notifications** are requested only so briefings and reminders you
  scheduled can reach you. You can decline or revoke either permission in
  system settings; the rest of the app keeps working.

## Third-party providers (future, opt-in)

If a future version lets you connect a real LLM provider with your own API
key, the text needed to answer your request will be sent to that provider
under its own privacy policy. This will be opt-in, clearly indicated in the
app, and documented here before it ships. The default remains offline.

## Children

Rishu is a general-audience productivity tool and is not directed at
children. Do not use Rishu to store a child's personal data.

## Your rights and choices

- View, edit, and delete memory entries in the app / via the local API.
- Export or delete your local data by removing the app's stored data.
- Decline optional permissions (microphone, notifications) at any time.

## Changes

Material changes to this policy will be noted in the repository and, for the
Android app, in release notes before they take effect.

## Contact

Questions about privacy: contact the maintainer via GitHub —
https://github.com/rishijaishankarjayapriya — or open an issue on
https://github.com/rishijaishankarjayapriya/rishu

> Note for release: before Play Store submission, host this policy at a
> stable public URL and link that URL in the Play Console listing and in the
> app. See `docs/PLAY_STORE_ROADMAP.md`.
