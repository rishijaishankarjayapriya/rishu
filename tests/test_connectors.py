"""Connector backend tests: OAuth+PKCE, encrypted vault, mocked providers."""
import base64
import hashlib
import json
import os
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

from rishu.connectors import (ApprovalRequired, ConnectorService,
                              NotConfigured, OAuthError, TokenVault,
                              generate_master_key)
from rishu.connectors.oauth import pkce_pair
from rishu.connectors.registry import REGISTRY

ENV = {
    "RISHU_GOOGLE_CLIENT_ID": "google-id",
    "RISHU_GOOGLE_CLIENT_SECRET": "google-secret",
    "RISHU_GITHUB_CLIENT_ID": "gh-id",
    "RISHU_GITHUB_CLIENT_SECRET": "gh-secret",
    "RISHU_SPOTIFY_CLIENT_ID": "sp-id",
    "RISHU_SPOTIFY_CLIENT_SECRET": "sp-secret",
}


class FakeTransport:
    """Mocked provider: token endpoint + API endpoints, records calls."""

    def __init__(self):
        self.calls = []

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, headers, body))
        if "token" in url or "access_token" in url:
            form = urllib.parse.parse_qs(body.decode())
            assert form.get("code_verifier") or form.get("refresh_token")
            return 200, {"access_token": "at-secret-123",
                         "refresh_token": "rt-secret-456",
                         "expires_in": 3600, "scope": "read"}
        if "gmail" in url:
            return 200, {"messages": [{"id": "m1"}]}
        if "calendar" in url:
            return 200, {"items": [{"summary": "Standup"}]}
        if "drive" in url:
            return 200, {"files": [{"id": "f1", "name": "notes"}]}
        if "api.github.com/user/repos" in url:
            return 200, [{"name": "rishu"}]
        if "api.github.com" in url:
            return 200, {"login": "rishi"}
        if "spotify" in url:
            return 200, {"id": "sp-user", "items": []}
        return 404, {"error": "nope"}


class ConnectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vault = TokenVault(Path(self.tmp.name) / "tokens.json",
                                master_key=generate_master_key())
        self.transport = FakeTransport()
        self.svc = ConnectorService(self.vault, "https://rishu.example.com",
                                    transport=self.transport)

    def tearDown(self):
        self.tmp.cleanup()

    def test_pkce_challenge_is_s256_of_verifier(self):
        verifier, challenge = pkce_pair()
        expect = base64.urlsafe_b64encode(
            hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        self.assertEqual(challenge, expect)

    def test_not_configured_is_honest(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            states = {c["id"]: c["state"] for c in self.svc.status("u1")}
            self.assertTrue(all(s == "setup_needed" for s in states.values()))
            with self.assertRaises(NotConfigured):
                self.svc.oauth.begin("u1", "gmail")

    def test_vault_refuses_without_key_and_encrypts_at_rest(self):
        bare = TokenVault(Path(self.tmp.name) / "bare.json", master_key="")
        with mock.patch.dict(os.environ, {}, clear=True):
            bare = TokenVault(Path(self.tmp.name) / "bare.json")
            self.assertFalse(bare.ready)
            with self.assertRaises(Exception):
                bare.put("u", "gmail", {"access_token": "x"})
        self.vault.put("u", "gmail", {"access_token": "at-secret-123"})
        raw = Path(self.tmp.name, "tokens.json").read_text()
        self.assertNotIn("at-secret-123", raw)
        self.assertEqual(self.vault.get("u", "gmail")["access_token"],
                         "at-secret-123")

    def test_vault_tamper_detected(self):
        self.vault.put("u", "gmail", {"access_token": "x"})
        path = Path(self.tmp.name) / "tokens.json"
        data = json.loads(path.read_text())
        blob = data["u"]["gmail"]
        data["u"]["gmail"] = blob[:-4] + "AAAA"
        path.write_text(json.dumps(data))
        with self.assertRaises(Exception):
            self.vault.get("u", "gmail")

    def test_full_oauth_flow_and_read_actions(self):
        with mock.patch.dict(os.environ, ENV):
            begin = self.svc.oauth.begin("u1", "gmail")
            qs = urllib.parse.parse_qs(
                urllib.parse.urlparse(begin["auth_url"]).query)
            self.assertEqual(qs["code_challenge_method"], ["S256"])
            self.assertIn("gmail.readonly", qs["scope"][0])
            self.assertNotIn("gmail.send", qs["scope"][0])  # minimal scopes
            done = self.svc.oauth.complete(begin["state"], "auth-code")
            self.assertTrue(done["connected"])
            states = {c["id"]: c["state"] for c in self.svc.status("u1")}
            self.assertEqual(states["gmail"], "connected")
            self.assertEqual(states["spotify"], "ready_to_connect")
            out = self.svc.run_read("u1", "gmail", "list_messages")
            self.assertEqual(out["messages"][0]["id"], "m1")
            # token sent as bearer, never in URL
            method, url, headers, _ = self.transport.calls[-1]
            self.assertEqual(headers["Authorization"], "Bearer at-secret-123")
            self.assertNotIn("at-secret", url)

    def test_state_reuse_rejected(self):
        with mock.patch.dict(os.environ, ENV):
            begin = self.svc.oauth.begin("u1", "github")
            self.svc.oauth.complete(begin["state"], "code")
            with self.assertRaises(OAuthError):
                self.svc.oauth.complete(begin["state"], "code")

    def test_write_requires_approval(self):
        with mock.patch.dict(os.environ, ENV):
            begin = self.svc.oauth.begin("u1", "calendar", include_write=True)
            self.svc.oauth.complete(begin["state"], "code")
            with self.assertRaises(ApprovalRequired):
                self.svc.run_write("u1", "calendar", "create_event",
                                   {"summary": "X", "start": "2026-12-22T10:00:00+05:30",
                                    "end": "2026-12-22T11:00:00+05:30"})
            out = self.svc.run_write(
                "u1", "calendar", "create_event",
                {"summary": "X", "start": "2026-12-22T10:00:00+05:30",
                 "end": "2026-12-22T11:00:00+05:30"}, approved=True)
            self.assertIn("items", out)

    def test_all_five_providers_registered_minimal_scopes(self):
        self.assertEqual(set(REGISTRY),
                         {"gmail", "calendar", "drive", "github", "spotify"})
        for spec in REGISTRY.values():
            self.assertTrue(spec.read_actions and spec.write_actions)
            self.assertTrue(spec.client_id_env.startswith("RISHU_"))

    def test_disconnect_deletes_token(self):
        self.vault.put("u", "spotify", {"access_token": "x"})
        self.assertTrue(self.svc.disconnect("u", "spotify"))
        self.assertEqual(self.vault.connected_ids("u"), [])


if __name__ == "__main__":
    unittest.main()
