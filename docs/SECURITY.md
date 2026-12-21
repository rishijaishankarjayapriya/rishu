# Security Policy

## Scope

Rishu v0.1 is a local-first foundation: a Python core, a localhost API, a
static PWA, and Capacitor packaging for a future Android app. There is no
hosted service, no account system, and no telemetry in this release.

## Security model

- **Local data.** Memory and tasks are stored locally. Protect the device /
  machine and its backups; anyone with file access can read the local store.
- **Permission gates.** Consequential tool actions are classified by
  the safety module and can require explicit approval. New tools must declare a
  permission level; bypassing the gate is a security bug.
- **Localhost API.** the api module has no authentication in v0.1 and must only
  bind to localhost. Do not expose it to a LAN or the internet without adding
  authentication, TLS, and rate limiting first.
- **Providers.** The default mock provider makes no network calls. If you
  configure a real LLM provider later, your prompts go to that provider under
  its terms; use your own key, keep it out of git, and review what context is
  sent.
- **Secrets.** Never commit API keys, keystores (`.jks` / `.keystore`),
  signing passwords, or `.env` files. `.gitignore` covers the common cases;
  it is not a substitute for care.
- **Android.** Release builds must be signed with a private upload key kept
  outside the repo, with Play App Signing enabled. Request only the
  permissions a feature needs, at the moment of use (see `android/README.md`).

## Reporting a vulnerability

Please report security issues privately rather than in a public issue:
open a private security advisory on the GitHub repository
(https://github.com/rishijaishankarjayapriya/rishu — Security tab →
"Report a vulnerability"), or contact the maintainer via their GitHub
profile: https://github.com/rishijaishankarjayapriya

Include: affected version/commit, steps to reproduce, impact, and any
suggested fix. Please allow reasonable time for a fix before public
disclosure. There is no bug-bounty program; reports are appreciated and
credited with permission.

## Supported versions

| Version | Supported |
| --- | --- |
| 0.1.x (foundation) | ✅ security fixes on `main` |
| Older / unreleased | ❌ |

## Dependency hygiene

- The Python core is standard-library-first; any new dependency needs a
  justification in the PR.
- Capacitor and Node tooling are dev-time only for packaging; keep
  `package.json` versions pinned sensibly and audit before a release build.
