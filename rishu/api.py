"""FastAPI application factory (optional dependency).

The core platform is standard-library only. Install the API extra to serve
it over HTTP::

    pip install "rishu[api]"
    uvicorn rishu.api:app --reload

Without FastAPI installed, importing this module still succeeds;
``create_app()`` raises a clear RuntimeError explaining what to install.
"""

from __future__ import annotations

from typing import Any

from .models import UserProfile
from .orchestrator import AgentOrchestrator

try:  # pragma: no cover - exercised only when FastAPI is installed
    from fastapi import FastAPI, HTTPException
    HAS_FASTAPI = True
except ImportError:  # pragma: no cover
    FastAPI = None  # type: ignore[assignment,misc]
    HTTPException = RuntimeError  # type: ignore[assignment,misc]
    HAS_FASTAPI = False


_MISSING = (
    "FastAPI/uvicorn are not installed. Install the API extra with "
    "'pip install \"rishu[api]\"', or use the offline CLI: "
    "python -m rishu.cli demo"
)


def _connector_service() -> Any:
    """Build the connector service from env config (₹0: owner-hosted)."""
    import os
    from pathlib import Path

    from .connectors import ConnectorService, TokenVault

    vault = TokenVault(os.environ.get(
        "RISHU_TOKEN_VAULT", str(Path.home() / ".rishu" / "tokens.json")))
    return ConnectorService(
        vault, os.environ.get("RISHU_PUBLIC_BASE_URL",
                              "http://127.0.0.1:8765"))


def create_app(orchestrator: AgentOrchestrator | None = None,
               connector_service: Any = None,
               billing_service: Any = None) -> Any:
    """Build the FastAPI app around an orchestrator instance."""
    if not HAS_FASTAPI:
        raise RuntimeError(
            "FastAPI is not installed. Install the API extra with "
            "'pip install \"rishu[api]\"' (fastapi + uvicorn), or use the "
            "offline CLI: python -m rishu.cli demo"
        )
    agent = orchestrator or AgentOrchestrator(auto_approve_writes=True)
    app = FastAPI(title="Rishu API", version="0.1.0",
                  description="Premium personal AI agent platform API.")
    app.state.agent = agent

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "service": "rishu",
                "provider": agent.provider.name}

    @app.get("/llm/status")
    def llm_status() -> dict:
        from .free_llm import FreeLLMRouter
        provider = agent.provider
        if isinstance(provider, FreeLLMRouter):
            return provider.status()
        return {"router": provider.name, "providers": [],
                "any_configured": False,
                "fallback": "local rule-based replies (₹0)",
                "last_source": "local"}

    @app.post("/chat")
    def chat(payload: dict) -> dict:
        message = str(payload.get("message", "")).strip()
        if not message:
            raise HTTPException(status_code=422, detail="message is required")
        response = agent.handle_message(
            message, session_id=str(payload.get("session_id", "default")))
        return response.to_dict()

    @app.get("/memories")
    def list_memories(q: str = "", limit: int = 20) -> list:
        items = agent.memory.search(q, limit=limit) if q else agent.memory.all()
        return [m.to_dict() for m in items[:limit]]

    @app.post("/memories")
    def create_memory(payload: dict) -> dict:
        content = str(payload.get("content", "")).strip()
        if not content:
            raise HTTPException(status_code=422, detail="content is required")
        item = agent.memory.add(
            content, tags=payload.get("tags", []),
            importance=float(payload.get("importance", 0.5)))
        return item.to_dict()

    @app.delete("/memories/{memory_id}")
    def delete_memory(memory_id: str) -> dict:
        if not agent.memory.forget(memory_id):
            raise HTTPException(status_code=404, detail="memory not found")
        return {"forgotten": memory_id}

    @app.get("/tasks")
    def list_tasks() -> list:
        return [t.to_dict() for t in agent.tasks]

    @app.post("/tasks")
    def create_task(payload: dict) -> dict:
        result = agent.execute_tool(
            "task_create", {"title": payload.get("title", ""),
                            "description": payload.get("description", "")},
            approval_callback=lambda request: True)
        if not result.success:
            raise HTTPException(status_code=422, detail=result.error)
        return result.output

    @app.get("/goals")
    def list_goals() -> list:
        return [g.to_dict() for g in agent.goals]

    @app.post("/goals")
    def create_goal(payload: dict) -> dict:
        title = str(payload.get("title", "")).strip()
        if not title:
            raise HTTPException(status_code=422, detail="title is required")
        goal, plan = agent.create_goal_plan(
            title, str(payload.get("description", "")))
        return {"goal": goal.to_dict(), "plan": plan.to_dict()}

    @app.get("/reminders")
    def list_reminders() -> list:
        return [r.to_dict() for r in agent.reminders]

    @app.post("/reminders")
    def create_reminder(payload: dict) -> dict:
        result = agent.execute_tool(
            "reminder_create",
            {"title": payload.get("title", ""),
             "in_minutes": payload.get("in_minutes", 60),
             "recurrence": payload.get("recurrence", "none")},
            approval_callback=lambda request: True)
        if not result.success:
            raise HTTPException(status_code=422, detail=result.error)
        return result.output

    @app.get("/briefing")
    def briefing() -> dict:
        return agent.daily_briefing().to_dict()

    @app.get("/approvals")
    def approvals() -> list:
        return [a.to_dict() for a in agent.pending_approvals()]

    @app.post("/approvals/{approval_id}/approve")
    def approve(approval_id: str) -> dict:
        result = agent.approve(approval_id)
        if result.status == "error":
            raise HTTPException(status_code=404, detail=result.error)
        return result.to_dict()

    @app.post("/approvals/{approval_id}/reject")
    def reject(approval_id: str) -> dict:
        result = agent.reject(approval_id)
        if result.status == "error":
            raise HTTPException(status_code=404, detail=result.error)
        return result.to_dict()

    @app.get("/tools")
    def tools() -> list:
        return agent.tools.list_tools()

    @app.post("/tools/{tool_name}")
    def run_tool(tool_name: str, payload: dict | None = None) -> dict:
        # No auto-approval here: write/external tools park as pending.
        result = agent.execute_tool(tool_name, payload or {})
        return result.to_dict()

    @app.get("/profile")
    def profile() -> dict:
        return agent.profile.to_dict()

    @app.put("/profile")
    def update_profile(payload: dict) -> dict:
        agent.profile = UserProfile.from_dict(
            {**agent.profile.to_dict(), **payload})
        return agent.profile.to_dict()

    # -- Connectors: real OAuth backend, honest states ------------------
    import os

    from .connectors import ApprovalRequired, NotConfigured, OAuthError

    connectors = connector_service or _connector_service()
    app.state.connectors = connectors
    try:
        from fastapi.middleware.cors import CORSMiddleware
        origins = [o.strip() for o in os.environ.get(
            "RISHU_CORS_ORIGINS",
            "https://rishijaishankarjayapriya.github.io").split(",") if o.strip()]
        app.add_middleware(CORSMiddleware, allow_origins=origins,
                           allow_methods=["GET", "POST", "DELETE"],
                           allow_headers=["Content-Type"])
    except Exception:  # pragma: no cover
        pass

    def _conn_error(exc: Exception) -> HTTPException:
        code = 409 if isinstance(exc, (NotConfigured, ApprovalRequired)) else 400
        if isinstance(exc, KeyError):
            code = 404
        return HTTPException(status_code=code, detail=str(exc))

    @app.get("/connectors")
    def list_connectors(user_id: str = "default") -> list:
        return connectors.status(user_id)

    @app.post("/connectors/{connector_id}/begin")
    def begin_connector(connector_id: str, payload: dict | None = None) -> dict:
        payload = payload or {}
        try:
            return connectors.oauth.begin(
                str(payload.get("user_id", "default")), connector_id,
                include_write=bool(payload.get("include_write", False)))
        except (OAuthError, KeyError) as exc:
            raise _conn_error(exc) from exc

    @app.get("/connectors/{connector_id}/callback")
    def connector_callback(connector_id: str, code: str = "",
                           state: str = "") -> dict:
        try:
            result = connectors.oauth.complete(state, code)
        except (OAuthError, KeyError) as exc:
            raise _conn_error(exc) from exc
        if result["connector_id"] != connector_id:
            raise HTTPException(status_code=400,
                                detail="connector mismatch in callback")
        return result

    @app.delete("/connectors/{connector_id}")
    def disconnect_connector(connector_id: str,
                             user_id: str = "default") -> dict:
        try:
            removed = connectors.disconnect(user_id, connector_id)
        except KeyError as exc:
            raise _conn_error(exc) from exc
        return {"connector_id": connector_id, "disconnected": removed}

    @app.post("/connectors/{connector_id}/actions/{action}")
    def connector_action(connector_id: str, action: str,
                         payload: dict | None = None) -> dict:
        payload = payload or {}
        user_id = str(payload.get("user_id", "default"))
        params = payload.get("params", {})
        try:
            from .connectors import get_spec
            if action in get_spec(connector_id).write_actions:
                return connectors.run_write(
                    user_id, connector_id, action, params,
                    approved=bool(payload.get("approved", False)))
            return connectors.run_read(user_id, connector_id, action, params)
        except (OAuthError, ApprovalRequired, KeyError) as exc:
            raise _conn_error(exc) from exc

    # -- Workflows: real local + connector execution, honest prepare-only --
    from .workflows import WorkflowEngine

    workflows = WorkflowEngine(connector_service=connectors)
    app.state.workflows = workflows

    @app.get("/workflows")
    def list_workflows() -> list:
        return workflows.catalog()

    @app.post("/workflows/{kind}/run")
    def run_workflow(kind: str, payload: dict | None = None) -> dict:
        payload = payload or {}
        try:
            return workflows.run(kind, str(payload.get("request", "")),
                                 payload.get("params", {}),
                                 str(payload.get("user_id", "default")))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.get("/workflows/runs")
    def workflow_runs(limit: int = 50) -> list:
        return workflows.history(limit)

    @app.post("/workflows/runs/{run_id}/approve")
    def approve_workflow(run_id: str, payload: dict | None = None) -> dict:
        payload = payload or {}
        try:
            return workflows.approve(
                run_id, str(payload.get("user_id", "default")))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/workflows/runs/{run_id}/decline")
    def decline_workflow(run_id: str) -> dict:
        try:
            return workflows.decline(run_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc


    # -- Play Billing: server verification + RTDN, honest states ---------
    from .billing import (BillingError, BillingNotConfigured,
                          billing_service_from_env, product_catalogue)

    billing = billing_service or billing_service_from_env()
    app.state.billing = billing

    def _billing_error(exc: Exception) -> HTTPException:
        code = 409 if isinstance(exc, BillingNotConfigured) else 400
        return HTTPException(status_code=code, detail=str(exc))

    @app.get("/billing/products")
    def billing_products() -> dict:
        return {"configured": billing.configured,
                "products": product_catalogue()}

    @app.get("/billing/entitlement")
    def billing_entitlement(user_id: str = "default") -> dict:
        return billing.entitlement(user_id).to_dict()

    @app.post("/billing/verify")
    def billing_verify(payload: dict) -> dict:
        try:
            ent = billing.verify_and_apply(
                str(payload.get("user_id", "default")),
                str(payload.get("purchase_token", "")))
        except BillingError as exc:
            raise _billing_error(exc) from exc
        return ent.to_dict()

    @app.post("/billing/restore")
    def billing_restore(payload: dict) -> dict:
        tokens = payload.get("purchase_tokens") or []
        if not isinstance(tokens, list):
            raise HTTPException(status_code=422,
                                detail="purchase_tokens must be a list")
        try:
            ent = billing.restore(
                str(payload.get("user_id", "default")),
                [str(t) for t in tokens])
        except BillingError as exc:
            raise _billing_error(exc) from exc
        return ent.to_dict()

    @app.post("/billing/rtdn")
    def billing_rtdn(payload: dict, token: str = "") -> dict:
        # Pub/Sub push endpoint. Optional shared secret: set
        # RISHU_RTDN_SECRET and append ?token=... to the push URL.
        secret = os.environ.get("RISHU_RTDN_SECRET", "")
        if secret and token != secret:
            raise HTTPException(status_code=403, detail="bad RTDN token")
        return billing.handle_rtdn(payload)

    return app


# Convenience instance for `uvicorn rishu.api:app` when FastAPI is present.
app = create_app() if HAS_FASTAPI else None


def main() -> None:
    """Run the API server: ``python -m rishu.api`` (port via RISHU_PORT)."""
    import os

    if not HAS_FASTAPI:
        raise SystemExit(_MISSING)
    try:
        import uvicorn
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise SystemExit(_MISSING) from exc
    uvicorn.run(app, host=os.environ.get("RISHU_HOST", "127.0.0.1"),
                port=int(os.environ.get("RISHU_PORT", "8765")))


if __name__ == "__main__":
    main()
