# Do-anything workflows — honest execution modes

₹0 design: no paid APIs. Each of the 26 workflows runs in one mode:

| Mode | Workflows | What really happens |
|---|---|---|
| **connector** | email (Gmail), calendar, files (Drive), music (Spotify) | Real read actions through the owner's free OAuth backend when connected. Writes (send/create/playlist) park as `needs_approval` and execute only after explicit approval. Not connected → `unavailable` + local draft, nothing read or sent. |
| **local** | documents, research-lite, learning, finance, health, notifications, groceries, travel itinerary, audio/image/video scripts & prompts | Real on-device work: tasks, reminders, documents and plans are created and saved (Library/Today/local store). Research-lite is a local plan + saved-memory search — no live web, no paid search. Image/video generation itself needs a connected model; only prompt/script is produced. |
| **prepare_only** | shopping, flights, hotels, restaurants, food, messaging, calls, wallet, browser, social, home | Structured brief only: checklist, budget parse, draft, saved to Library/history. **No booking, order, payment, call, message, or post is made or faked.** These need a connected service with its own approval + payment flow. |

## Run history & errors

Every run (web `rishu-workflow-runs-v1`, backend `WorkflowEngine.history()`)
records kind, request, mode, status
(`completed|prepared|needs_approval|unavailable|failed|cancelled`) and
error detail. Provider/backend failures end as `failed` with the reason —
never as a fake success.

## Backend API

```
GET  /workflows
POST /workflows/{kind}/run        {request, params, user_id}
GET  /workflows/runs
POST /workflows/runs/{id}/approve
POST /workflows/runs/{id}/decline
```

Write params: email `{to, subject, body}`, calendar
`{summary, start, end}`, files `{name}`, music playlist `{name}`.
Approval executes through the connector backend with `approved=true`;
decline cancels with nothing sent.

## Rating honesty

Workflows were 3/10 (timed demo). Now local + connector paths are real
code with mocked-provider tests; prepare-only paths stay briefs until
real commerce/travel/telephony integrations exist. See
QA_CAPABILITY_MATRIX.md for the current score.
