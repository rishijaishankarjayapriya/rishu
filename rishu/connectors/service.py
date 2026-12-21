"""Connector service: honest status, read actions, approval-gated writes.

A connector is "connected" only when an encrypted token exists in the vault.
Configured-but-not-connected and not-configured are reported truthfully so
the UI never fakes a connection. Write actions refuse to run without an
explicit approval flag from the user.
"""
from __future__ import annotations

import base64
import json
import time
import urllib.parse

from .oauth import OAuthError, OAuthFlow, http_transport
from .registry import REGISTRY, get_spec
from .vault import TokenVault


class ApprovalRequired(RuntimeError):
    pass


class ConnectorService:
    def __init__(self, vault: TokenVault, redirect_base: str,
                 transport=http_transport):
        self.vault = vault
        self.transport = transport
        self.oauth = OAuthFlow(vault, redirect_base, transport)

    # -- status ---------------------------------------------------------
    def status(self, user_id: str) -> list[dict]:
        connected = set(self.vault.connected_ids(user_id))
        out = []
        for spec in REGISTRY.values():
            state = ("connected" if spec.id in connected else
                     "ready_to_connect" if spec.configured and self.vault.ready
                     else "setup_needed")
            out.append({**spec.public_dict(), "state": state})
        return out

    def disconnect(self, user_id: str, connector_id: str) -> bool:
        get_spec(connector_id)
        return self.vault.delete(user_id, connector_id)

    # -- http helper ------------------------------------------------------
    def _access_token(self, user_id: str, connector_id: str) -> str:
        stored = self.vault.get(user_id, connector_id)
        if not stored:
            raise OAuthError(f"{connector_id} is not connected")
        if stored.get("expires_at", 0) < time.time() + 60 \
                and stored.get("refresh_token"):
            stored = self.oauth.refresh(user_id, connector_id)
        return stored["access_token"]

    def _call(self, user_id: str, connector_id: str, method: str,
              path: str, payload: dict | None = None) -> dict:
        spec = get_spec(connector_id)
        token = self._access_token(user_id, connector_id)
        body = json.dumps(payload).encode() if payload is not None else None
        status, data = self.transport(
            method, spec.api_base + path,
            {"Authorization": f"Bearer {token}",
             "Accept": "application/json",
             "Content-Type": "application/json",
             "User-Agent": "Rishu/1.0"}, body)
        if status >= 400:
            raise OAuthError(f"{spec.name} API error {status}: "
                             f"{json.dumps(data)[:200]}")
        return data

    # -- actions ----------------------------------------------------------
    def run_read(self, user_id: str, connector_id: str, action: str,
                 params: dict | None = None) -> dict:
        spec = get_spec(connector_id)
        if action not in spec.read_actions:
            raise OAuthError(f"{action} is not a read action of {spec.name}")
        p = params or {}
        q = urllib.parse.quote
        routes = {
            ("gmail", "list_messages"):
                ("GET", f"/users/me/messages?maxResults={int(p.get('limit', 10))}"),
            ("gmail", "search_messages"):
                ("GET", f"/users/me/messages?q={q(str(p.get('query', '')))}"
                        f"&maxResults={int(p.get('limit', 10))}"),
            ("calendar", "list_events"):
                ("GET", "/calendars/primary/events?singleEvents=true"
                        f"&orderBy=startTime&maxResults={int(p.get('limit', 10))}"
                        + (f"&timeMin={q(str(p['time_min']))}"
                           if p.get("time_min") else "")),
            ("drive", "list_files"):
                ("GET", "/files?pageSize=" + str(int(p.get("limit", 10)))
                        + "&fields=files(id,name,mimeType,modifiedTime)"),
            ("drive", "search_files"):
                ("GET", "/files?q=" + q(f"name contains '{p.get('query', '')}'")
                        + "&fields=files(id,name,mimeType,modifiedTime)"),
            ("github", "get_user"): ("GET", "/user"),
            ("github", "list_repos"):
                ("GET", f"/user/repos?per_page={int(p.get('limit', 10))}"
                        "&sort=updated"),
            ("spotify", "get_profile"): ("GET", "/me"),
            ("spotify", "top_tracks"):
                ("GET", f"/me/top/tracks?limit={int(p.get('limit', 10))}"),
            ("spotify", "list_playlists"):
                ("GET", f"/me/playlists?limit={int(p.get('limit', 10))}"),
        }
        method, path = routes[(connector_id, action)]
        return self._call(user_id, connector_id, method, path)

    def prepare_write(self, connector_id: str, action: str,
                      params: dict) -> dict:
        """Describe the write for the approval card; executes nothing."""
        spec = get_spec(connector_id)
        if action not in spec.write_actions:
            raise OAuthError(f"{action} is not a write action of {spec.name}")
        return {"connector_id": connector_id, "action": action,
                "params": params, "needs_approval": True,
                "summary": f"{spec.name}: {action} {json.dumps(params)[:160]}"}

    def run_write(self, user_id: str, connector_id: str, action: str,
                  params: dict, approved: bool = False) -> dict:
        prepared = self.prepare_write(connector_id, action, params)
        if not approved:
            raise ApprovalRequired(
                "Write actions need explicit user approval first: "
                + prepared["summary"])
        p = params
        if (connector_id, action) == ("gmail", "send_message"):
            raw = base64.urlsafe_b64encode(
                f"To: {p['to']}\r\nSubject: {p.get('subject', '')}\r\n\r\n"
                f"{p.get('body', '')}".encode()).decode()
            return self._call(user_id, connector_id, "POST",
                              "/users/me/messages/send", {"raw": raw})
        if (connector_id, action) == ("calendar", "create_event"):
            return self._call(user_id, connector_id, "POST",
                              "/calendars/primary/events", {
                                  "summary": p["summary"],
                                  "start": {"dateTime": p["start"]},
                                  "end": {"dateTime": p["end"]},
                                  "description": p.get("description", "")})
        if (connector_id, action) == ("drive", "create_file"):
            return self._call(user_id, connector_id, "POST", "/files", {
                "name": p["name"],
                "mimeType": p.get("mime_type", "text/plain")})
        if (connector_id, action) == ("github", "create_issue"):
            return self._call(user_id, connector_id, "POST",
                              f"/repos/{p['owner']}/{p['repo']}/issues",
                              {"title": p["title"],
                               "body": p.get("body", "")})
        if (connector_id, action) == ("spotify", "create_playlist"):
            profile = self.run_read(user_id, connector_id, "get_profile")
            return self._call(user_id, connector_id, "POST",
                              f"/users/{profile['id']}/playlists",
                              {"name": p["name"], "public": False,
                               "description": p.get("description", "")})
        raise OAuthError(f"unimplemented write {connector_id}/{action}")
