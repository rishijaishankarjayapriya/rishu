# Rishu Connectors — real OAuth backend (₹0 setup)

Five connectors have a real backend now: **Gmail, Google Calendar, Google
Drive, GitHub, Spotify**. The other 31 in the app remain honest previews.

Nothing is connected until **you** (the owner) create the free OAuth apps
below and deploy the backend. Until then the app shows "Setup needed" —
it never fakes a connection. No step here costs money.

## How it works

```
Web app ──POST /connectors/{id}/begin──▶ Rishu backend
        ◀── auth_url (state + PKCE S256) ──
User signs in on the provider's own page (Rishu never sees the password)
Provider ──code+state──▶ GET /connectors/{id}/callback
Backend exchanges code (+PKCE verifier) ──▶ tokens encrypted at rest
        (RISHU_TOKEN_KEY master key, encrypt-then-MAC, file mode 600)
Read actions run with the stored token; write actions refuse to run
without explicit user approval.
```

Security: state CSRF guard (single-use, 10-min expiry), PKCE S256, minimal
read scopes by default (write scopes only when requested), tokens never
logged/returned by the API, disconnect deletes the token.

## Step 1 — create the free OAuth apps (one-time, ~15 min)

### Google (covers Gmail + Calendar + Drive with one client)
1. https://console.cloud.google.com → create a free project "Rishu".
2. APIs & Services → Library → enable **Gmail API**, **Google Calendar
   API**, **Google Drive API** (all free quota).
3. OAuth consent screen → External → add yourself as a test user
   (test mode is free and enough for personal use; publishing/verification
   is only needed for public users with sensitive scopes).
4. Credentials → Create OAuth client ID → **Web application** → authorized
   redirect URIs (one per connector):
   - `https://YOUR-BACKEND/connectors/gmail/callback`
   - `https://YOUR-BACKEND/connectors/calendar/callback`
   - `https://YOUR-BACKEND/connectors/drive/callback`

### GitHub (free)
Settings → Developer settings → OAuth Apps → New OAuth App.
Callback URL: `https://YOUR-BACKEND/connectors/github/callback`

### Spotify (free)
https://developer.spotify.com/dashboard → Create app.
Redirect URI: `https://YOUR-BACKEND/connectors/spotify/callback`

## Step 2 — deploy the backend free

Any of these run the included `Dockerfile` / `pip install "rishu[api]"`:

| Option | Cost | Notes |
|---|---|---|
| Oracle Cloud Always Free VM | ₹0 forever | Best: persistent disk for the token vault |
| Render free web service | ₹0 | Sleeps when idle; disk is ephemeral — tokens reset on redeploy |
| Your own PC / Raspberry Pi + Cloudflare Tunnel | ₹0 | Full control, must stay on |
| Hugging Face Spaces (Docker) | ₹0 | Ephemeral disk, same caveat |

Set these environment variables on the host (secrets, never in git):

```
RISHU_PUBLIC_BASE_URL=https://YOUR-BACKEND
RISHU_TOKEN_KEY=<output of: python -c "from rishu.connectors import generate_master_key; print(generate_master_key())">
RISHU_GOOGLE_CLIENT_ID=...        RISHU_GOOGLE_CLIENT_SECRET=...
RISHU_GITHUB_CLIENT_ID=...        RISHU_GITHUB_CLIENT_SECRET=...
RISHU_SPOTIFY_CLIENT_ID=...       RISHU_SPOTIFY_CLIENT_SECRET=...
RISHU_CORS_ORIGINS=https://rishijaishankarjayapriya.github.io
```

Start: `uvicorn rishu.api:app --host 0.0.0.0 --port 8765`
(optional `pip install cryptography` to use Fernet for token encryption).

## Step 3 — connect from the app

Open Rishu → Connectors → paste the backend URL → **Save & check**.
Each of the five shows **Ready to connect** → Connect → sign in on the
provider page → back in the app it shows **Connected**. Disconnect deletes
the stored token immediately.

## API

| Endpoint | Purpose |
|---|---|
| `GET /connectors?user_id=` | Honest per-connector state |
| `POST /connectors/{id}/begin` | Start OAuth (returns `auth_url`) |
| `GET /connectors/{id}/callback?code&state` | Provider redirect target |
| `DELETE /connectors/{id}?user_id=` | Disconnect + delete token |
| `POST /connectors/{id}/actions/{action}` | Read action, or write with `{"approved": true}` |

Read actions: Gmail list/search messages · Calendar list events · Drive
list/search files · GitHub user/repos · Spotify profile/top tracks/playlists.
Write actions (approval-gated): send mail · create event · create Drive
file · create GitHub issue · create Spotify playlist.

## Honest limits

- Single-user (`user_id=default`) until Rishu accounts exist.
- Google test-mode consent: only test users you add can connect; public
  launch needs Google verification for Gmail/Drive scopes (free, but a
  review process).
- Free hosting tiers sleep or reset disks — Oracle Always Free or your own
  machine avoids token loss.
- Remaining 31 connectors are previews until their providers are added the
  same way.
