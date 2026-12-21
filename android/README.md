# Rishu on Android (Capacitor)

Rishu's Android app is a [Capacitor](https://capacitorjs.com/) shell around
the PWA in `../web/`. The native Android project is **committed in this repo** (Capacitor 6,
compile/target SDK 35, versionCode 1, versionName 1.0.0-rc.1) and built
signed in CI — see [`../docs/ANDROID_RELEASE.md`](../docs/ANDROID_RELEASE.md).
The app is **not published yet**; Google Play launch is in progress — see
[`../docs/PLAY_STORE_ROADMAP.md`](../docs/PLAY_STORE_ROADMAP.md).

Configuration lives in [`../capacitor.config.json`](../capacitor.config.json):

- `appId`: `com.rishijaishankarjayapriya.rishu`
- `appName`: `Rishu`
- `webDir`: `web`

## Prerequisites

- Node.js (LTS) and npm
- Android Studio with the Android SDK and a JDK it bundles/supports
- A physical device or emulator for testing

Verify current Capacitor and Android tooling versions at setup time; this
file describes the flow, not pinned versions.

## Generate the Android project (one time)

From the repository root:

```bash
npm install
npm install @capacitor/core @capacitor/cli @capacitor/android
npx cap add android
npx cap sync android
npx cap open android   # opens Android Studio
```

`npm run cap:sync` and `npm run android` in `../package.json` wrap the sync
and open steps. After any change under `web/`, re-run `npx cap sync android`
before building.

> Commit policy: decide deliberately whether to commit the generated
> `android/` native project. If committed, never commit keystores, signing
> passwords, or `local.properties`. The repo `.gitignore` already excludes
> the common secret/build paths.

## Run / debug

- In Android Studio: select a device/emulator and Run.
- Or from the CLI with a connected device: `npx cap run android`.
- Smoke-test: chat, memory add/list/delete, task creation, briefing,
  approval prompts, and offline behaviour (airplane mode).

## Icons and splash screen

- Source art lives in `../web/icons/` and `../assets/character.svg`. Export
  a large square PNG (1024×1024) from the character art as the master icon.
- Generate adaptive-icon foreground/background and splash assets with
  Capacitor's asset tooling (`@capacitor/assets`) or Android Studio's Image
  Asset wizard; verify the current tool/command at setup time.
- Check the icon at small sizes and in round/squircle masks; keep the
  character centred with safe-zone padding. No text in the icon.
- Splash: character on the app background colour, no claims or badges.

## Permissions rationale

Request the minimum, at the moment of use, with in-app rationale first:

| Permission | Feature | When requested |
| --- | --- | --- |
| `POST_NOTIFICATIONS` (Android 13+) | Briefings and reminders the user scheduled | When the user enables their first reminder/briefing |
| `RECORD_AUDIO` | Voice input | When the user first taps the voice button |
| `INTERNET` | Only if/when an opt-in provider or update check ships | Declared in manifest; disclose in data-safety form |

Do not request contacts, location, storage, SMS, or exact-alarm permissions
unless a shipped feature truly needs them and Play policy allows it. Every
permission in the manifest must appear, accurately, in the Play data-safety
form and [`../PRIVACY.md`](../PRIVACY.md).

## Target API level

Google Play raises the required target API level over time. **Verify the
current requirement in Play Console / Android developer documentation at
release time** and set `targetSdkVersion` (and `compileSdkVersion`) in the
generated project's `android/variables.gradle` / build config accordingly.
Do not copy a number from this file — it will go stale.

## Signing and building an AAB

1. Create an upload keystore **outside** this repository and back it up
   securely. Losing it complicates future updates.
2. Enable **Play App Signing** in Play Console; you sign uploads with the
   upload key, Google manages the app signing key.
3. Configure signing in Android Studio (Build → Generate Signed App Bundle)
   or via Gradle properties kept out of git. Never commit `.jks`/`.keystore`
   files or passwords.
4. Bump `versionCode` (increases every upload) and `versionName` for each
   release.
5. Build the release bundle: Android Studio → Build → Generate Signed App
   Bundle → Android App Bundle (`.aab`), or
   `./gradlew bundleRelease` from the generated `android/` folder.
6. Test the exact release build (internal testing track) before promoting.

## Release flow

Internal testing → closed testing → production with staged rollout, per
[`../docs/PLAY_STORE_ROADMAP.md`](../docs/PLAY_STORE_ROADMAP.md) and the
listing draft in [`../docs/PLAY_STORE_LISTING.md`](../docs/PLAY_STORE_LISTING.md).
Do not distribute a public APK claiming to be the Play Store app before the
store release exists.
