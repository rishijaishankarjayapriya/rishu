# Rishu Local API

Status: v0.1 foundation. The API in the api module is a **local** HTTP interface
between the web PWA and the Python core. It is not a public cloud API, has no
accounts, and should only be bound to localhost during development.

> The endpoint shapes below describe the intended v0.1 surface. If your
> checkout differs, the code in the api module is the source of truth — please
> update this file in the same PR as any endpoint change.

## Running it

```bash
make api
# equivalent to running the rishu.api module; see `python3 -m rishu.cli --help`
# or the Makefile for the exact command and flags in your checkout.
curl http://localhost:8765/health
```

Default base URL (development): `http://localhost:8765`

## Conventions

- JSON request and response bodies (`Content-Type: application/json`).
- Errors return a non-2xx status with a JSON body: `{"error": "..."}`.
- No authentication in v0.1 because the server is localhost-only. Do not
  expose it to a network without adding auth and TLS first (see
  [SECURITY.md](SECURITY.md)).

## Endpoints

### `GET /health`

Liveness and version probe.

```bash
curl http://localhost:8765/health
```

```json
{ "status": "ok", "app": "rishu", "version": "0.1.0", "provider": "mock" }
```

### `POST /chat`

Send one user turn through the orchestrator (recall → plan → safety gate →
act → reply). If a planned action needs approval, the response says so
instead of executing it.

```bash
curl -X POST http://localhost:8765/chat \
  -H 'Content-Type: application/json' \
  -d '{"message": "Remember that I prefer morning briefings"}'
```

```json
{
  "reply": "Saved. I'll remember that you prefer morning briefings.",
  "actions": [
    { "tool": "memory.remember", "status": "executed" }
  ],
  "approval_required": false
}
```

When approval is required, `approval_required` is `true`, the pending action
is described in `actions` with `"status": "awaiting_approval"`, and nothing
consequential has run yet. The client confirms by sending a follow-up turn
(e.g. `{"message": "yes, go ahead"}`) in the same session, or via the
approval affordance in the PWA.

### `GET /memories`

List everything Rishu currently remembers. Memory must always be inspectable.

```bash
curl http://localhost:8765/memories
```

```json
{
  "memories": [
    { "id": "m1", "kind": "preference", "text": "Prefers morning briefings" }
  ]
}
```

### `POST /memories`

Explicitly add a memory entry.

```bash
curl -X POST http://localhost:8765/memories \
  -H 'Content-Type: application/json' \
  -d '{"text": "My interview prep is on weekday mornings", "kind": "fact"}'
```

### `DELETE /memories/{id}`

Forget one entry. Forgetting is immediate and permanent in the local store.

```bash
curl -X DELETE http://localhost:8765/memories/m1
```

### `GET /tasks` · `POST /tasks`

List scheduled tasks, or create a one-off / recurring task (reminder or
briefing). Creating a task is a consequential action and passes the safety
gate when requested through chat; direct API creation is for the local UI.

```bash
curl -X POST http://localhost:8765/tasks \
  -H 'Content-Type: application/json' \
  -d '{"title": "Morning briefing", "schedule": "daily 08:00"}'
```

### `GET /briefing`

Today's briefing, composed from memory and scheduled tasks.

```bash
curl http://localhost:8765/briefing
```

```json
{
  "date": "2026-12-21",
  "summary": "Good morning. Here is what Rishu has for you today.",
  "items": []
}
```

## Versioning

The API is unversioned while v0.1 settles. Before any external use, endpoints
will move under `/v1/` and this document will pin request/response schemas.
Breaking changes before then are called out in commit messages.
