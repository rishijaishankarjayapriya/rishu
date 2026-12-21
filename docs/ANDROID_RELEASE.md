# Rishu — Android release AAB (signed) guide

Status: Android project committed (`android/`, Capacitor 6), compile/target
SDK **36** (Capacitor 8), min SDK 24, `versionCode 1`, `versionName 1.0.0-rc.1`,
appId `com.rishijaishankarjayapriya.rishu`. Permissions: INTERNET,
POST_NOTIFICATIONS, RECORD_AUDIO, MODIFY_AUDIO_SETTINGS only.
Nothing has been paid or submitted to Google Play from this repo.

## How the signed AAB is built (CI)

GitHub Actions workflow: `.github/workflows/android-release.yml`
("Android release AAB"). Run it manually (Actions → Android release AAB →
Run workflow, optional versionCode override) or push a `v*` tag. It:

1. Sets up JDK 21 (Temurin), Node 22, Android SDK platform 36 + build-tools 36.
2. `npm ci`, `npx cap sync android` (copies `web/` into the Android shell).
3. Decodes the upload keystore from a secret into the runner temp dir.
4. Runs `./gradlew bundleRelease` with signing env vars.
5. Uploads `app-release.aab` as the `rishu-release-aab` artifact (30 days).

Download that artifact and upload it to Play Console (closed testing first).
Enable **Play App Signing** in Play Console: this keystore is only the
*upload* key; Google holds the app signing key.

## Exact GitHub secrets required (repo → Settings → Secrets and variables → Actions)

| Secret | Value |
| --- | --- |
| `ANDROID_KEYSTORE_BASE64` | Base64 of the upload keystore file (one line) |
| `ANDROID_KEYSTORE_PASSWORD` | Keystore (store) password |
| `ANDROID_KEY_ALIAS` | Key alias, e.g. `rishu-upload` |
| `ANDROID_KEY_PASSWORD` | Key password (can equal store password) |

Never commit the keystore or passwords to the repo, chat, or docs.
`.gitignore` already excludes `*.jks`, `*.keystore`, `keystore.properties`,
`*.aab`, `*.apk`, `local.properties`.

## Create the upload keystore (once, on Rishi's own machine)

```bash
keytool -genkeypair -v \
  -keystore rishu-upload.keystore \
  -alias rishu-upload \
  -keyalg RSA -keysize 2048 -validity 10000
```

Use Rishi's real name/org details when prompted. **Back this file and its
passwords up in at least two safe places** (password manager + offline copy).
Losing the upload key means asking Google for an upload-key reset; losing
backups of passwords means the key is unusable.

Then add it to GitHub secrets:

```bash
# Linux/macOS — copy the output into the ANDROID_KEYSTORE_BASE64 secret
base64 -w0 rishu-upload.keystore   # macOS: base64 -i rishu-upload.keystore
```

## Local build (optional)

Needs JDK 21 + Android SDK 36 (Android Studio provides both).

```bash
npm install
npx cap sync android
cp android/keystore.properties.example android/keystore.properties
# edit android/keystore.properties with the real path/passwords (gitignored)
cd android && ./gradlew bundleRelease
# output: android/app/build/outputs/bundle/release/app-release.aab
```

Or export `ANDROID_KEYSTORE_PATH`, `ANDROID_KEYSTORE_PASSWORD`,
`ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD` instead of the properties file.
Without signing config the release build is unsigned and Play will reject it.

## Every release

1. Bump `versionCode` (+1, never reuse) and `versionName` in
   `android/app/build.gradle`.
2. Run the workflow (or tag `vX.Y.Z`), download the AAB artifact.
3. Upload to Play Console closed testing → fix feedback → production staged
   rollout (see `PLAY_CONSOLE_ANSWERS.md`).
4. Verify current Play target-API requirement at release time; update
   `android/variables.gradle` if Google raises it above 36.

## Remaining blockers outside this repo

- Play Console developer account: US$25 fee, identity verification,
  payments profile + bank + tax (Rishi personally, in Play Console only).
- The 4 GitHub secrets above must be added by the repo owner.
- Closed testing: 12 testers opted in for 14 continuous days before
  production access (new personal accounts).
- Replace mockup screenshots with real device captures before production;
  create subscription products + server verification before charging.
