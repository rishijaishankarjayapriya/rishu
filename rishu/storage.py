"""State persistence: JSON file store and SQLite key-value store.

Both stores persist the plain-dict state produced by
``AgentOrchestrator.export_state`` — no ORM, no external dependencies.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


class JSONStateStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def save(self, state: dict[str, Any]) -> Path:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
        tmp.replace(self.path)  # atomic on POSIX
        return self.path

    def load(self) -> dict[str, Any] | None:
        if not self.path.exists():
            return None
        return json.loads(self.path.read_text(encoding="utf-8"))

    def exists(self) -> bool:
        return self.path.exists()


class SQLiteStateStore:
    """SQLite-backed store; state lives in a single key-value table."""

    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS rishu_state "
            "(key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS rishu_audit "
            "(id INTEGER PRIMARY KEY AUTOINCREMENT, entry TEXT NOT NULL)")
        self._conn.commit()

    def save(self, state: dict[str, Any], key: str = "state") -> None:
        self._conn.execute(
            "INSERT INTO rishu_state(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, json.dumps(state)))
        self._conn.commit()

    def load(self, key: str = "state") -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT value FROM rishu_state WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def append_audit(self, entry: dict[str, Any]) -> None:
        self._conn.execute("INSERT INTO rishu_audit(entry) VALUES(?)",
                           (json.dumps(entry),))
        self._conn.commit()

    def audit_entries(self, limit: int = 100) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT entry FROM rishu_audit ORDER BY id DESC LIMIT ?",
            (limit,)).fetchall()
        return [json.loads(r[0]) for r in reversed(rows)]

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "SQLiteStateStore":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()
