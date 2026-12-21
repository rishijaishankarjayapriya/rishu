"""OAuth 2.0 authorization-code flow with PKCE (S256) and state CSRF guard.

Transport is injectable so tests use mocked provider responses; production
uses urllib over HTTPS. No credentials in code: client id/secret come from
env vars named in the registry.
"""
from __future__ import annotations

import base64
import hashlib
import json
import secrets
import time
import urllib.parse
import urllib.request

from .registry import ProviderSpec, get_spec
from .vault import TokenVault, redact

PENDING_TTL_SECONDS = 600


class OAuthError(RuntimeError):
    pass


class NotConfigured(OAuthError):
    """Owner has not created the free OAuth app / set env vars yet."""


def pkce_pair() -> tuple[str, str]:
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(48)).decode().rstrip("=")
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    return verifier, challenge


def http_transport(method: str, url: str, headers: dict,
                   body: bytes | None) -> tuple[int, dict]:
    req = urllib.request.Request(url, data=body, method=method,
                                 headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read() or b"{}")
        except ValueError:
            return exc.code, {}


class OAuthFlow:
    def __init__(self, vault: TokenVault, redirect_base: str,
                 transport=http_transport):
        self.vault = vault
        self.redirect_base = redirect_base.rstrip("/")
        self.transport = transport
        self._pending: dict[str, dict] = {}

    def redirect_uri(self, connector_id: str) -> str:
        return f"{self.redirect_base}/connectors/{connector_id}/callback"

    def begin(self, user_id: str, connector_id: str,
              include_write: bool = False) -> dict:
        spec = get_spec(connector_id)
        if not spec.configured:
            raise NotConfigured(
                f"{spec.name} is not configured yet. {spec.setup_hint} "
                f"Set {spec.client_id_env} / {spec.client_secret_env}.")
        if not self.vault.ready:
            raise NotConfigured(
                "RISHU_TOKEN_KEY not set — tokens cannot be stored safely.")
        verifier, challenge = pkce_pair()
        state = secrets.token_urlsafe(32)
        scopes = list(spec.read_scopes)
        if include_write:
            scopes += list(spec.write_scopes)
        self._pending[state] = {
            "user_id": user_id, "connector_id": connector_id,
            "verifier": verifier, "expires": time.time() + PENDING_TTL_SECONDS,
        }
        params = {
            "client_id": spec.client_id,
            "redirect_uri": self.redirect_uri(connector_id),
            "response_type": "code",
            "scope": " ".join(scopes),
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            **spec.extra_auth_params,
        }
        return {"auth_url": spec.auth_url + "?" + urllib.parse.urlencode(params),
                "state": state, "scopes": scopes}

    def complete(self, state: str, code: str) -> dict:
        pending = self._pending.pop(state, None)
        if pending is None:
            raise OAuthError("unknown or reused state — possible CSRF, aborted")
        if pending["expires"] < time.time():
            raise OAuthError("authorization expired, start again")
        spec = get_spec(pending["connector_id"])
        tokens = self._token_request(spec, {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self.redirect_uri(spec.id),
            "client_id": spec.client_id,
            "client_secret": spec.client_secret,
            "code_verifier": pending["verifier"],
        })
        self.vault.put(pending["user_id"], spec.id, tokens)
        return {"connector_id": spec.id, "connected": True,
                "scope": tokens.get("scope", "")}

    def refresh(self, user_id: str, connector_id: str) -> dict:
        spec = get_spec(connector_id)
        stored = self.vault.get(user_id, connector_id)
        if not stored or not stored.get("refresh_token"):
            raise OAuthError(f"{spec.name} not connected (no refresh token)")
        tokens = self._token_request(spec, {
            "grant_type": "refresh_token",
            "refresh_token": stored["refresh_token"],
            "client_id": spec.client_id,
            "client_secret": spec.client_secret,
        })
        tokens.setdefault("refresh_token", stored["refresh_token"])
        self.vault.put(user_id, connector_id, tokens)
        return tokens

    def _token_request(self, spec: ProviderSpec, form: dict) -> dict:
        body = urllib.parse.urlencode(form).encode()
        status, payload = self.transport(
            "POST", spec.token_url,
            {"Content-Type": "application/x-www-form-urlencoded",
             "Accept": "application/json"}, body)
        if status != 200 or "access_token" not in payload:
            detail = redact(json.dumps(payload)[:300],
                            [form.get("client_secret", ""), form.get("code", "")])
            raise OAuthError(f"{spec.name} token exchange failed "
                             f"({status}): {detail}")
        payload["expires_at"] = int(time.time()) + int(
            payload.get("expires_in", 3600))
        return payload
