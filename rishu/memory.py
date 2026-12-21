"""Long-term memory store for Rishu.

Memories are ranked by a blend of textual relevance, user-set importance,
recency (exponential decay) and pinning. Every memory carries a privacy
scope; searches can be restricted to the scopes appropriate for a context
(e.g. a shared export must never surface PRIVATE memories).
"""

from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .models import MemoryItem, MemoryScope

_TOKEN = re.compile(r"[a-z0-9]+")
_STOP = {"the", "a", "an", "is", "are", "to", "of", "and", "in", "on", "for",
         "my", "i", "me", "it", "that", "this", "with", "at", "be"}


def _tokens(text: str) -> set[str]:
    return {t for t in _TOKEN.findall(text.lower()) if t not in _STOP and len(t) > 1}


class MemoryStore:
    def __init__(self, decay_half_life_days: float = 30.0) -> None:
        self._items: dict[str, MemoryItem] = {}
        self.decay_half_life_days = decay_half_life_days

    # -- CRUD ------------------------------------------------------------- #
    def add(self, content: str, tags: Iterable[str] = (), importance: float = 0.5,
            scope: MemoryScope = MemoryScope.PERSONAL, pinned: bool = False,
            source: str = "conversation") -> MemoryItem:
        item = MemoryItem(content=content, tags=list(tags), importance=importance,
                          scope=scope, pinned=pinned, source=source)
        self._items[item.id] = item
        return item

    def add_item(self, item: MemoryItem) -> MemoryItem:
        self._items[item.id] = item
        return item

    def get(self, memory_id: str) -> MemoryItem | None:
        return self._items.get(memory_id)

    def all(self, scopes: Iterable[MemoryScope] | None = None) -> list[MemoryItem]:
        items = list(self._items.values())
        if scopes is not None:
            allowed = set(scopes)
            items = [i for i in items if i.scope in allowed]
        return sorted(items, key=lambda i: i.created_at, reverse=True)

    def __len__(self) -> int:
        return len(self._items)

    def pin(self, memory_id: str, pinned: bool = True) -> bool:
        item = self._items.get(memory_id)
        if item is None:
            return False
        item.pinned = pinned
        return True

    def forget(self, memory_id: str) -> bool:
        return self._items.pop(memory_id, None) is not None

    def forget_by_tag(self, tag: str) -> int:
        tag = tag.strip().lower()
        doomed = [i.id for i in self._items.values() if tag in i.tags]
        for memory_id in doomed:
            del self._items[memory_id]
        return len(doomed)

    def update_importance(self, memory_id: str, importance: float) -> bool:
        item = self._items.get(memory_id)
        if item is None:
            return False
        if not 0.0 <= importance <= 1.0:
            raise ValueError("importance must be between 0 and 1")
        item.importance = importance
        return True

    # -- ranking / search ------------------------------------------------- #
    def _decay(self, item: MemoryItem, now: datetime) -> float:
        age_days = max(0.0, (now - item.created_at).total_seconds() / 86400.0)
        if self.decay_half_life_days <= 0:
            return 1.0
        return math.pow(0.5, age_days / self.decay_half_life_days)

    def score(self, item: MemoryItem, query: str, now: datetime | None = None) -> float:
        now = now or datetime.now(timezone.utc)
        query_tokens = _tokens(query)
        if query_tokens:
            content_tokens = _tokens(item.content) | set(item.tags)
            relevance = len(query_tokens & content_tokens) / len(query_tokens)
        else:
            relevance = 0.0
        score = (0.55 * relevance
                 + 0.25 * item.importance
                 + 0.20 * self._decay(item, now))
        if item.pinned:
            score += 0.35
        return score

    def search(self, query: str = "", limit: int = 5,
               tags: Iterable[str] | None = None,
               scopes: Iterable[MemoryScope] | None = None,
               min_score: float = 0.0,
               now: datetime | None = None) -> list[MemoryItem]:
        now = now or datetime.now(timezone.utc)
        candidates = self.all(scopes=scopes)
        if tags:
            wanted = {t.strip().lower() for t in tags}
            candidates = [i for i in candidates if wanted & set(i.tags)]
        ranked = sorted(candidates, key=lambda i: self.score(i, query, now), reverse=True)
        if query.strip():
            # With a real query, drop items sharing no vocabulary unless pinned.
            query_tokens = _tokens(query)
            ranked = [
                i for i in ranked
                if i.pinned or (query_tokens & (_tokens(i.content) | set(i.tags)))
            ]
        results = [i for i in ranked if self.score(i, query, now) >= min_score][:limit]
        for item in results:
            item.access_count += 1
            item.last_accessed_at = now
        return results

    def most_important(self, limit: int = 5,
                       scopes: Iterable[MemoryScope] | None = None) -> list[MemoryItem]:
        return self.search("", limit=limit, scopes=scopes)

    # -- persistence ------------------------------------------------------ #
    def to_dict(self) -> dict:
        return {"memories": [i.to_dict() for i in self._items.values()]}

    @classmethod
    def from_dict(cls, data: dict) -> "MemoryStore":
        store = cls()
        for raw in data.get("memories", []):
            store.add_item(MemoryItem.from_dict(raw))
        return store

    def save_json(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        return path

    @classmethod
    def load_json(cls, path: str | Path) -> "MemoryStore":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(data)
