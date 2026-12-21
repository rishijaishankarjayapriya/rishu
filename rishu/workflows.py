"""Do-anything workflow engine: real local tools + connector backend.

Honest execution modes (₹0, no paid APIs):
- ``connector``: runs through the OAuth connector backend when the account
  is connected (Gmail/Calendar/Drive/GitHub/Spotify). Reads run directly;
  writes park as ``needs_approval`` until the user approves. When the
  backend/account is unavailable the run ends ``unavailable`` with a local
  draft/prep — never a fake send/create.
- ``local``: real on-device work — notes, tasks, reminders, memory,
  documents, research-lite plans, study/budget/health plans, scripts.
  Results are stored and returned; nothing leaves the device.
- ``prepare_only``: booking/order/payment/call/social/home/browser flows
  have no free real integration, so Rishu prepares a structured brief
  (checklist, draft, budget parse) and stops. Approval only saves the
  brief; it never books, orders, pays, calls, or posts.

Every run is recorded in run history with status and error detail.
"""
from __future__ import annotations

import re
import time
import uuid
from dataclasses import dataclass, field

# kind -> (mode, connector_id or None)
CATALOG: dict[str, tuple[str, str | None]] = {
    "email": ("connector", "gmail"),
    "calendar": ("connector", "calendar"),
    "files": ("connector", "drive"),
    "music": ("connector", "spotify"),
    "documents": ("local", None),
    "research": ("local", None),
    "learning": ("local", None),
    "finance": ("local", None),
    "health": ("local", None),
    "notifications": ("local", None),
    "groceries": ("local", None),
    "travel": ("local", None),
    "audio": ("local", None),
    "image": ("local", None),
    "video": ("local", None),
    "shopping": ("prepare_only", None),
    "flights": ("prepare_only", None),
    "hotels": ("prepare_only", None),
    "restaurants": ("prepare_only", None),
    "food": ("prepare_only", None),
    "messaging": ("prepare_only", None),
    "calls": ("prepare_only", None),
    "wallet": ("prepare_only", None),
    "browser": ("prepare_only", None),
    "social": ("prepare_only", None),
    "home": ("prepare_only", None),
}

_WRITE_HINTS = ("send", "mail to", "email to", "create", "schedule",
                "book a meeting", "add event", "upload", "save to drive",
                "playlist", "issue")
_AMOUNT = re.compile(r"(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(k|lakh|crore)?",
                     re.I)


def _id() -> str:
    return uuid.uuid4().hex[:10]


def parse_amount(text: str) -> float | None:
    m = _AMOUNT.search(text or "")
    if not m or not any(c.isdigit() for c in m.group(0)):
        return None
    value = float(m.group(1).replace(",", ""))
    mult = {"k": 1_000, "lakh": 100_000, "crore": 10_000_000}
    return value * mult.get((m.group(2) or "").lower(), 1)


@dataclass
class WorkflowRun:
    id: str
    kind: str
    request: str
    mode: str
    status: str = "running"  # completed|prepared|needs_approval|unavailable|failed|cancelled
    result: dict = field(default_factory=dict)
    error: str = ""
    created_at: float = field(default_factory=time.time)
    finished_at: float | None = None
    _pending: dict | None = field(default=None, repr=False)

    def to_dict(self) -> dict:
        return {"id": self.id, "kind": self.kind, "request": self.request,
                "mode": self.mode, "status": self.status,
                "result": self.result, "error": self.error,
                "created_at": self.created_at,
                "finished_at": self.finished_at}


class LocalStore:
    """On-device notes/tasks/reminders/memory/documents (real, local)."""

    def __init__(self) -> None:
        self.notes: list[dict] = []
        self.tasks: list[dict] = []
        self.reminders: list[dict] = []
        self.memories: list[dict] = []
        self.documents: list[dict] = []

    def add(self, bucket: str, item: dict) -> dict:
        item = {"id": _id(), "created_at": time.time(), **item}
        getattr(self, bucket).insert(0, item)
        return item

    def search_memory(self, query: str) -> list[dict]:
        words = [w for w in re.split(r"\W+", query.lower()) if len(w) > 2]
        return [m for m in self.memories
                if any(w in m.get("text", "").lower() for w in words)][:5]


class WorkflowEngine:
    def __init__(self, connector_service=None, store: LocalStore | None = None):
        self.connectors = connector_service
        self.store = store or LocalStore()
        self.runs: list[WorkflowRun] = []

    # -- catalog / history ----------------------------------------------
    def catalog(self) -> list[dict]:
        return [{"kind": k, "mode": mode, "connector": conn}
                for k, (mode, conn) in CATALOG.items()]

    def history(self, limit: int = 50) -> list[dict]:
        return [r.to_dict() for r in self.runs[:limit]]

    def _finish(self, run: WorkflowRun, status: str, result: dict,
                error: str = "") -> dict:
        run.status, run.result, run.error = status, result, error
        run.finished_at = time.time()
        return run.to_dict()

    # -- entry point ------------------------------------------------------
    def run(self, kind: str, request: str, params: dict | None = None,
            user_id: str = "default") -> dict:
        if kind not in CATALOG:
            raise KeyError(f"unknown workflow: {kind}")
        request = (request or "").strip()
        if not request:
            raise ValueError("request is required")
        mode, connector_id = CATALOG[kind]
        run = WorkflowRun(id=_id(), kind=kind, request=request, mode=mode)
        self.runs.insert(0, run)
        try:
            if mode == "connector":
                return self._run_connector(run, connector_id, params or {},
                                           user_id)
            if mode == "local":
                return self._finish(run, "completed",
                                    self._run_local(kind, request,
                                                    params or {}))
            return self._finish(run, "prepared",
                                self._prepare(kind, request, params or {}))
        except Exception as exc:  # error handling: record, never crash caller
            return self._finish(run, "failed", {}, error=str(exc)[:300])

    def approve(self, run_id: str, user_id: str = "default") -> dict:
        run = self._get(run_id)
        if run.status != "needs_approval" or not run._pending:
            raise ValueError("run is not waiting for approval")
        pending, run._pending = run._pending, None
        try:
            data = self.connectors.run_write(
                user_id, pending["connector_id"], pending["action"],
                pending["params"], approved=True)
            return self._finish(run, "completed",
                                {"executed": pending["action"], "data": data})
        except Exception as exc:
            return self._finish(run, "failed", {}, error=str(exc)[:300])

    def decline(self, run_id: str) -> dict:
        run = self._get(run_id)
        if run.status != "needs_approval":
            raise ValueError("run is not waiting for approval")
        run._pending = None
        return self._finish(run, "cancelled",
                            {"note": "Nothing was sent or created."})

    def _get(self, run_id: str) -> WorkflowRun:
        for r in self.runs:
            if r.id == run_id:
                return r
        raise KeyError(f"unknown run: {run_id}")

    # -- connector workflows ---------------------------------------------
    def _connector_state(self, user_id: str, connector_id: str) -> str:
        if self.connectors is None:
            return "no_backend"
        try:
            for c in self.connectors.status(user_id):
                if c["id"] == connector_id:
                    return c["state"]
        except Exception:
            return "backend_error"
        return "unknown"

    def _run_connector(self, run, connector_id, params, user_id):
        state = self._connector_state(user_id, connector_id)
        write = self._write_plan(run.kind, run.request, params)
        if state != "connected":
            draft = self._prepare(run.kind, run.request, params)
            return self._finish(
                run, "unavailable",
                {"connector": connector_id, "connector_state": state,
                 "draft": draft,
                 "note": f"{connector_id} is not connected yet, so nothing "
                         "was read or sent. Connect it in Connectors after "
                         "setting your free backend URL."})
        try:
            if write:
                action, wparams = write
                prepared = self.connectors.prepare_write(
                    connector_id, action, wparams)
                run._pending = {"connector_id": connector_id,
                                "action": action, "params": wparams}
                return self._finish(run, "needs_approval",
                                    {"approval": prepared})
            action, rparams = self._read_plan(run.kind, run.request, params)
            data = self.connectors.run_read(user_id, connector_id, action,
                                            rparams)
            return self._finish(run, "completed",
                                {"action": action, "data": data})
        except Exception as exc:
            return self._finish(run, "failed", {}, error=str(exc)[:300])

    def _read_plan(self, kind, request, params):
        if kind == "email":
            if params.get("query"):
                return "search_messages", {"query": params["query"],
                                           "limit": params.get("limit", 10)}
            return "list_messages", {"limit": params.get("limit", 10)}
        if kind == "calendar":
            return "list_events", {"limit": params.get("limit", 10),
                                   **({"time_min": params["time_min"]}
                                      if params.get("time_min") else {})}
        if kind == "files":
            if params.get("query"):
                return "search_files", {"query": params["query"]}
            return "list_files", {"limit": params.get("limit", 10)}
        return "top_tracks", {"limit": params.get("limit", 10)}  # music

    def _write_plan(self, kind, request, params):
        """Return (action, params) only for explicit write intent."""
        low = request.lower()
        if not (params.get("write") or
                any(h in low for h in _WRITE_HINTS)):
            return None
        if kind == "email" and params.get("to"):
            return "send_message", {"to": params["to"],
                                    "subject": params.get("subject", ""),
                                    "body": params.get("body", request)}
        if kind == "calendar" and params.get("start") and params.get("end"):
            return "create_event", {"summary": params.get("summary", request),
                                    "start": params["start"],
                                    "end": params["end"],
                                    "description": params.get("description", "")}
        if kind == "files" and params.get("name"):
            return "create_file", {"name": params["name"]}
        if kind == "music" and "playlist" in low:
            return "create_playlist", {"name": params.get("name", request)}
        return None  # write intent but missing fields -> read/draft path

    # -- local workflows (real on-device results) -------------------------
    def _run_local(self, kind, request, params) -> dict:
        s = self.store
        if kind == "documents":
            doc = s.add("documents", {
                "title": request[:80],
                "body": (f"# {request}\n\n## Goal\nState the outcome in one "
                         "line.\n\n## Outline\n1. Problem\n2. Approach\n"
                         "3. Proof / demo\n4. Ask / next step\n\n## Draft\n"
                         "Write the first version here — Rishu saved this "
                         "draft on your device.")})
            return {"saved": "document", "document": doc}
        if kind == "research":
            hits = s.search_memory(request)
            note = s.add("notes", {"text": f"Research-lite: {request}"})
            return {"mode": "research_lite_no_live_web",
                    "questions": [f"What exactly is being compared in: {request}?",
                                  "What budget / constraints apply?",
                                  "Which sources would prove it?"],
                    "checklist": ["Define criteria", "Collect 3+ sources",
                                  "Cross-check claims", "Summarize with citations"],
                    "memory_hits": hits, "note": note,
                    "note_text": "No paid search API: this is a local plan + "
                                 "your saved memories, not live web results."}
        if kind == "learning":
            days = int(params.get("days", 14))
            tasks = [s.add("tasks", {"text": f"Day {d}: {request} — "
                                            "25-min session + recall"})
                     for d in range(1, min(days, 30) + 1)]
            return {"plan_days": len(tasks), "tasks_created": len(tasks),
                    "first": tasks[0] if tasks else None}
        if kind == "finance":
            amount = parse_amount(params.get("budget", "") or request)
            if amount:
                return {"budget": amount,
                        "split": {"needs_50": round(amount * .5, 2),
                                  "wants_30": round(amount * .3, 2),
                                  "savings_20": round(amount * .2, 2)},
                        "note": "50/30/20 starter split, computed locally."}
            return {"note": "Tell me a monthly amount (e.g. ₹30,000) and I "
                            "will split it locally. No bank is connected."}
        if kind == "health":
            task = s.add("tasks", {"text": f"Health: {request} — gentle "
                                           "10-minute start today"})
            return {"plan": ["Sleep/wake at fixed times", "10-min walk daily",
                             "Water before meals", "Review in 7 days"],
                    "task": task,
                    "note": "General wellness only, not medical advice."}
        if kind == "notifications":
            rem = s.add("reminders", {"text": request,
                                      "time": params.get("time", "09:00")})
            return {"reminder": rem,
                    "note": "Saved on device; alarm firing needs the "
                            "Android notification permission build."}
        if kind == "groceries":
            items = [i.strip() for i in re.split(r"[,+]", request)
                     if i.strip() and len(i.strip()) > 1]
            note = s.add("notes", {"text": "Groceries: " + ", ".join(items)})
            return {"list": items, "note": note,
                    "note_text": "List saved locally. Ordering needs a "
                                 "connected store — not faked."}
        if kind == "travel":
            doc = s.add("documents", {
                "title": f"Trip plan: {request[:60]}",
                "body": f"# {request}\n\nDay 1: arrive + settle\n"
                        "Day 2: main sights\nDay 3: local food + return\n\n"
                        "Bookings are prepare-only until a travel "
                        "connector is connected."})
            return {"itinerary": doc}
        if kind == "audio":
            doc = s.add("documents", {
                "title": f"Audio script: {request[:60]}",
                "body": f"[warm] {request}\n[pause] …\n"
                        "Record with the voice-note button; script saved."})
            return {"script": doc}
        if kind == "image":
            note = s.add("notes", {"text": f"Image prompt: {request}, "
                                           "bright, clean composition, "
                                           "no text unless requested"})
            return {"prompt": note["text"], "note": note,
                    "note_text": "Prompt saved locally; image generation "
                                 "needs a connected model — not faked."}
        if kind == "video":
            doc = s.add("documents", {
                "title": f"Video script: {request[:60]}",
                "body": "0-3s hook\n3-20s demo\n20-27s proof\n"
                        "27-30s comment keyword + follow/subscribe CTA"})
            return {"script": doc}
        raise KeyError(kind)

    # -- prepare-only workflows (honest, no fake completion) --------------
    def _prepare(self, kind, request, params) -> dict:
        amount = parse_amount(params.get("budget", "") or request)
        brief = {"kind": kind, "request": request,
                 "budget": amount,
                 "checklist": ["Confirm details", "Compare 2-3 options",
                               "Check total incl. taxes/fees",
                               "Approve explicitly before any payment"],
                 "draft": request,
                 "executed": False,
                 "note": "Prepare-only: no booking, order, payment, call, "
                         "message, or post was made. This needs a connected "
                         "service; Rishu saved the brief for you."}
        self.store.add("notes", {"text": f"{kind} brief: {request}"})
        return brief
