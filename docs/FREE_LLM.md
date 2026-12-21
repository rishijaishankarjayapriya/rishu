# Free-tier LLM chat (₹0)

Rishu chat can use a real LLM at zero cost through free-tier providers.
No key configured = honest local rule-based replies. Nothing here ever
makes a paid call: the model allowlist in `rishu/free_llm.py` contains
only free-tier model ids, every call passes the CostGuard hard cap /
rate limits / 10%-of-revenue kill-switch at an estimated ₹0, and free
quota exhaustion (HTTP 429) cools that provider down and falls through
to the next free provider, then to local.

## Providers (owner creates a free key, ~2 minutes each)

| Provider | Env var | Default free model | Free key |
|---|---|---|---|
| Google Gemini | `GEMINI_API_KEY` | `gemini-2.5-flash-lite` | https://aistudio.google.com/apikey |
| Groq | `GROQ_API_KEY` | `llama-3.1-8b-instant` | https://console.groq.com/keys |
| OpenRouter | `OPENROUTER_API_KEY` | `meta-llama/llama-3.3-70b-instruct:free` | https://openrouter.ai/keys |

Use a free-tier key **without billing attached** so quota exhaustion
stops instead of charging. Keys live only in the backend host's secret
env vars — never in the repo, never in the web app, never in chat.

Optional env: `RISHU_LLM_PROVIDER=auto|gemini|groq|openrouter|local`,
`RISHU_GEMINI_MODEL` / `RISHU_GROQ_MODEL` / `RISHU_OPENROUTER_MODEL`
(allowlisted free ids only; anything else is refused).

## How it runs

1. Deploy the backend on a free host (see `docs/CONNECTORS.md`).
2. Set one or more free keys in the host env.
3. In the app, set the backend URL (Connectors screen). Chat then
   posts to `POST /chat`; `GET /llm/status` shows which free providers
   are configured (never the keys). Backend unreachable or no key ->
   the app answers locally and says so in Settings.

Free-tier quotas are the providers' limits, not Rishu's: when they run
out for the day, replies degrade to local until quota resets. That is
the honest ₹0 ceiling — subscription revenue can later fund paid
capacity inside the 10% cost cap (`docs/COST_GUARD.md`).
