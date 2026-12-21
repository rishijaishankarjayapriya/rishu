"""Encrypted OAuth token storage.

Tokens are encrypted at rest with a master key from the
``RISHU_TOKEN_KEY`` environment variable (base64 of 32 random bytes).
Construction: HMAC-SHA256 keystream (encrypt) + encrypt-then-MAC,
constant-time MAC verification, per-record random nonce. If the optional
``cryptography`` package is installed its Fernet is used instead.
Without a master key the vault refuses to store anything — tokens are
never written in plaintext and never logged or returned by the API.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path


class VaultError(RuntimeError):
    pass


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode()


def _b64d(text: str) -> bytes:
    return base64.urlsafe_b64decode(text.encode())


def generate_master_key() -> str:
    """Owner runs this once and stores the result as a hosting secret."""
    return _b64e(secrets.token_bytes(32))


class TokenVault:
    def __init__(self, path: str | Path, master_key: str | None = None):
        self.path = Path(path)
        raw = master_key or os.environ.get("RISHU_TOKEN_KEY", "")
        self._key: bytes | None = None
        if raw:
            try:
                key = _b64d(raw.strip())
            except Exception as exc:
                raise VaultError("RISHU_TOKEN_KEY is not valid base64") from exc
            if len(key) < 32:
                raise VaultError("RISHU_TOKEN_KEY must decode to >=32 bytes")
            self._key = key[:32]
        self._fernet = None
        if self._key is not None:
            try:  # prefer the audited library when available
                from cryptography.fernet import Fernet
                self._fernet = Fernet(base64.urlsafe_b64encode(self._key))
            except ImportError:
                self._fernet = None

    @property
    def ready(self) -> bool:
        return self._key is not None

    # -- crypto ---------------------------------------------------------
    def _encrypt(self, plaintext: bytes) -> str:
        if self._key is None:
            raise VaultError(
                "RISHU_TOKEN_KEY not set — refusing to store tokens")
        if self._fernet is not None:
            return "fernet:" + self._fernet.encrypt(plaintext).decode()
        nonce = secrets.token_bytes(16)
        stream = b""
        counter = 0
        while len(stream) < len(plaintext):
            stream += hmac.new(self._key, b"enc" + nonce +
                               counter.to_bytes(4, "big"),
                               hashlib.sha256).digest()
            counter += 1
        cipher = bytes(a ^ b for a, b in zip(plaintext, stream))
        mac = hmac.new(self._key, b"mac" + nonce + cipher,
                       hashlib.sha256).digest()
        return "hmac1:" + _b64e(nonce + mac + cipher)

    def _decrypt(self, blob: str) -> bytes:
        if self._key is None:
            raise VaultError("RISHU_TOKEN_KEY not set")
        if blob.startswith("fernet:"):
            if self._fernet is None:
                raise VaultError("token stored with Fernet; install cryptography")
            return self._fernet.decrypt(blob[7:].encode())
        if not blob.startswith("hmac1:"):
            raise VaultError("unknown token blob format")
        raw = _b64d(blob[6:])
        nonce, mac, cipher = raw[:16], raw[16:48], raw[48:]
        expect = hmac.new(self._key, b"mac" + nonce + cipher,
                          hashlib.sha256).digest()
        if not hmac.compare_digest(mac, expect):
            raise VaultError("token integrity check failed (tampered/wrong key)")
        stream = b""
        counter = 0
        while len(stream) < len(cipher):
            stream += hmac.new(self._key, b"enc" + nonce +
                               counter.to_bytes(4, "big"),
                               hashlib.sha256).digest()
            counter += 1
        return bytes(a ^ b for a, b in zip(cipher, stream))

    # -- storage --------------------------------------------------------
    def _load(self) -> dict:
        if not self.path.exists():
            return {}
        try:
            return json.loads(self.path.read_text())
        except (ValueError, OSError):
            return {}

    def _save(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data))
        os.replace(tmp, self.path)
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    def put(self, user_id: str, connector_id: str, tokens: dict) -> None:
        record = dict(tokens)
        record["stored_at"] = int(time.time())
        data = self._load()
        data.setdefault(user_id, {})[connector_id] = self._encrypt(
            json.dumps(record).encode())
        self._save(data)

    def get(self, user_id: str, connector_id: str) -> dict | None:
        blob = self._load().get(user_id, {}).get(connector_id)
        if not blob:
            return None
        return json.loads(self._decrypt(blob))

    def delete(self, user_id: str, connector_id: str) -> bool:
        data = self._load()
        if connector_id in data.get(user_id, {}):
            del data[user_id][connector_id]
            self._save(data)
            return True
        return False

    def connected_ids(self, user_id: str) -> list[str]:
        return sorted(self._load().get(user_id, {}).keys())


def redact(text: str, secrets_to_hide: list[str] | None = None) -> str:
    """Strip token-looking values from anything that might be logged."""
    out = text
    for value in secrets_to_hide or []:
        if value:
            out = out.replace(value, "[redacted]")
    return out
