# Rishu Architecture

Status: v0.1 foundation. This document describes the design as implemented in
the `rishu/` Python package plus the `web/` PWA and the Capacitor Android
shell. Where a component is scaffolded rather than complete, it says so.

## Design principles

1. **Offline-first core.** The full agent loop runs with a deterministic mock
   provider (the providers module). No network, account, or API key is required
   to develop, test, or demo Rishu.
2. **Permission-gated action.** Tools never execute consequential actions
   directly; the safety module classifies every planned action and can require
   explicit user approval.
3. **Inspectable memory.** Long-term memory is local, listable, and deletable.
4. **One UI, two shells.** The PWA in `web/` is both the browser demo and the
   Capacitor `webDir` for Android, so the Play Store build reuses the same UI.
5. **Small, standard-library core.** Minimal dependencies keep tests fast and
   the Docker image slim.

## Components

| Module | Responsibility |
| --- | --- |
| `rishu orchestrator` | The turn loop: receive message → recall memory → plan → safety-check → execute approved steps → compose reply. Owns session state. |
| `rishu memory` | Local long-term memory: store, recall, list, forget. Facts and preferences with timestamps and source. |
| `rishu planner` | Turns a goal/intent into an ordered list of steps (tool calls, memory writes, scheduling). |
| `rishu tools` | Tool registry. Each tool declares name, description, input schema, and a permission level (e.g. read-only vs. consequential). |
| the safety module | Action classification and approval gates. Decides: allow, ask first, or deny. The single choke point for consequential actions. |
| `rishu scheduler` | One-off and recurring tasks (reminders, briefings). Local in v0.1; maps to Android notifications later. |
| `rishu briefing` | Composes the daily briefing from memory, scheduled tasks, and planner output. |
| the providers module | LLM provider interface. Default: offline mock (deterministic). Real providers plug in behind the same interface with a user-supplied key. |
| the api module | Local HTTP API exposing health, chat, memory, tasks, and briefing to the PWA. See [API.md](API.md). |
| `rishu cli` | Command-line demo driving the orchestrator directly, no server needed. |
| `web/` | Installable PWA: chat UI, memory view, tasks, briefing. Capacitor `webDir`. |
| `android/` | Capacitor Android project notes; the native project is generated locally (see `android/README.md`), not hand-maintained in git. |

## Component diagram

```mermaid
flowchart TB
    subgraph Clients
        WEB["Web PWA (web/)"]
        CLI["CLI (rishu cli)"]
        AND["Android (Capacitor)"]
    end
    API["rishu api"]
    ORC["rishu orchestrator"]
    PLN["rishu planner"]
    MEM[("rishu memory<br/>local store")]
    TLS["rishu tools"]
    SAF["rishu safety<br/>permission gates"]
    SCH["rishu scheduler"]
    BRF["rishu briefing"]
    PRV["rishu providers<br/>mock offline default"]
    WEB --> API --> ORC
    CLI --> ORC
    AND --> WEB
    ORC --> MEM
    ORC --> PLN --> TLS --> SAF
    ORC --> PRV
    SCH --> ORC
    SCH --> BRF --> MEM
```

## Turn lifecycle

1. **Intake** — a message arrives via CLI or `POST /chat`.
2. **Recall** — the orchestrator queries memory for relevant facts/preferences.
3. **Plan** — the planner produces ordered steps; simple chat may need none.
4. **Gate** — the safety module classifies each step. Consequential steps pause
   for approval; the user sees exactly what will happen.
5. **Act** — approved steps execute through the tool registry; results feed
   back into the turn.
6. **Remember** — new durable facts are written only when the user asks or
   confirms; every write is listable and forgettable.
7. **Reply** — the provider composes the response (mock provider: deterministic
   templates), including a summary of any actions taken.

## Data model (conceptual)

- **Memory entry:** id, text, kind (fact / preference), created-at, source.
- **Task:** id, title, schedule (one-off time or recurrence), enabled, last run.
- **Tool call:** tool name, arguments, permission level, approval state, result.
- **Session:** ordered turns; ephemeral unless the user saves something to memory.

Exact schemas live with the code in the memory, scheduler, and tools modules; this document intentionally stays at the design level so it
does not drift from implementation details.

## Provider interface

Providers implement a small interface (complete a turn given context, memory,
and plan). The mock provider is deterministic, which makes the whole system
unit-testable offline. A real provider must:

- be opt-in and configured with the user's own key,
- send only the context needed for the turn,
- never bypass the safety gate — tool execution stays local and gated
  regardless of which model proposes the step.

## Android / Capacitor path

`capacitor.config.json` points Capacitor at `web/` with
`appId: com.rishijaishankarjayapriya.rishu` and `appName: Rishu`. The native
Android project is generated with `npx cap add android` (see
`android/README.md`) rather than committed by hand, so it can be regenerated
cleanly as Capacitor evolves. Native capabilities (notifications, microphone)
are added as Capacitor plugins behind the same permission-gate model.

## Testing strategy

- `unittest` suite in `tests/`, fully offline against the mock provider.
- CI (`.github/workflows/ci.yml`) runs the suite on push and pull request.
- New tools require tests for both the allowed path and the gated/denied path.

## Known limitations (v0.1)

- Mock provider replies are template-based; no real LLM is bundled.
- Memory is a local store, not semantic/vector retrieval yet.
- Scheduler runs while the app/process is alive; Android background execution
  and notifications arrive with the native shell.
- No accounts, sync, or multi-device support — local-only by design for now.
