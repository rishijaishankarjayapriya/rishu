"""LLM provider abstraction.

``MockLLMProvider`` is a fully offline, deterministic provider so the whole
platform runs and is testable with no keys and no network — it answers from
the context it is given (memories, tasks, reminders) and is honest about
being offline. ``OpenAICompatibleProvider`` implements the request/response
shape of OpenAI-compatible chat APIs; it only touches the network when a key
is configured and ``generate`` is explicitly called.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from .models import Message, Role

_TANGLISH_MARKERS = ("daa", "bro", "namma", "enna", "sollu", "vaa", "machan", "seri")


class LLMProvider(ABC):
    name: str = "base"

    @abstractmethod
    def generate(self, messages: list[Message],
                 context: dict[str, Any] | None = None) -> str:
        raise NotImplementedError


class MockLLMProvider(LLMProvider):
    """Deterministic offline provider grounded in supplied context."""

    name = "mock-offline"

    def generate(self, messages: list[Message],
                 context: dict[str, Any] | None = None) -> str:
        context = context or {}
        user_text = ""
        for message in reversed(messages):
            if message.role is Role.USER:
                user_text = message.content.strip()
                break
        lowered = user_text.lower()
        name = context.get("user_name", "friend")
        tanglish = any(re.search(rf"\b{m}\b", lowered) for m in _TANGLISH_MARKERS)

        if re.search(r"\b(hi|hello|hey|vanakkam)\b", lowered):
            base = (f"Vanakkam {name}! Naan Rishu. Enna help venum sollu, "
                    "namma serndhu mudikkalam." if tanglish else
                    f"Hello {name}, I'm Rishu. Tell me what you'd like to get "
                    "done and we'll work through it together.")
            return base

        if "who are you" in lowered or "your name" in lowered:
            return ("I'm Rishu, your personal AI agent. I keep your memories, "
                    "tasks, goals and reminders in one place, plan multi-step "
                    "work, and ask before taking external or destructive actions.")

        memories = context.get("memories") or []
        if any(k in lowered for k in ("remember", "recall", "what do you know")) \
                and memories:
            joined = "; ".join(str(m) for m in memories[:3])
            return f"From your memory: {joined}."

        tasks = context.get("open_tasks") or []
        if "task" in lowered and tasks:
            listing = ", ".join(str(t) for t in tasks[:5])
            return f"You have {len(tasks)} open task(s). Top ones: {listing}."

        reminders = context.get("reminders_due") or []
        if "remind" in lowered and reminders:
            return "Reminders due: " + "; ".join(str(r) for r in reminders[:5]) + "."

        if any(k in lowered for k in ("thank", "nandri", "super", "great")):
            return ("Anytime! Adutha step enna nu sollu, naan ready." if tanglish
                    else "Anytime. Tell me the next step whenever you're ready.")

        # Honest, useful fallback: reflect the request and propose structure.
        snippet = user_text[:160]
        prefix = "Seri daa, " if tanglish else ""
        return (
            f"{prefix}Here's how I'd approach \"{snippet}\": first clarify the "
            "exact outcome, then break it into small steps, and start with the "
            "highest-value one. I can turn this into a goal with a plan, save "
            "it as a task, or set a reminder — just say which. "
            "(Offline mode: connect a model provider for richer answers.)"
        )


@dataclass
class ProviderConfig:
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    api_key_env: str = "OPENAI_API_KEY"
    temperature: float = 0.7
    max_tokens: int = 1024
    timeout_seconds: float = 30.0


class OpenAICompatibleProvider(LLMProvider):
    """Chat-completions client shape for OpenAI-compatible endpoints."""

    name = "openai-compatible"

    def __init__(self, config: ProviderConfig | None = None) -> None:
        self.config = config or ProviderConfig()

    @property
    def api_key(self) -> str | None:
        return os.environ.get(self.config.api_key_env) or None

    @property
    def is_configured(self) -> bool:
        return self.api_key is not None

    def build_payload(self, messages: list[Message],
                      context: dict[str, Any] | None = None) -> dict[str, Any]:
        payload_messages = []
        ctx = context or {}
        system = ctx.get("system_prompt")
        extra = []
        if ctx.get("user_name"):
            extra.append(f"User name: {ctx['user_name']}")
        if ctx.get("memories"):
            extra.append("Relevant memories: " + "; ".join(map(str, ctx["memories"])))
        if ctx.get("open_tasks"):
            extra.append("Open tasks: " + "; ".join(map(str, ctx["open_tasks"])))
        if ctx.get("reminders_due"):
            extra.append("Reminders due: " + "; ".join(map(str, ctx["reminders_due"])))
        if extra:
            system = ((str(system) + "\n") if system else "") + "\n".join(extra)
        if system and not any(m.role is Role.SYSTEM for m in messages):
            payload_messages.append({"role": "system", "content": str(system)})
        payload_messages += [
            {"role": m.role.value, "content": m.content} for m in messages
        ]
        return {
            "model": self.config.model,
            "messages": payload_messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }

    @staticmethod
    def parse_response(data: dict[str, Any]) -> str:
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ValueError("unexpected provider response shape") from exc
        if not isinstance(content, str) or not content.strip():
            raise ValueError("provider returned empty content")
        return content.strip()

    def generate(self, messages: list[Message],
                 context: dict[str, Any] | None = None) -> str:
        if not self.is_configured:
            raise RuntimeError(
                f"No API key configured. Set the {self.config.api_key_env} "
                "environment variable, or use MockLLMProvider for offline mode."
            )
        payload = json.dumps(self.build_payload(messages, context)).encode("utf-8")
        request = urllib.request.Request(
            f"{self.config.base_url.rstrip('/')}/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.api_key}"},
            method="POST",
        )
        with urllib.request.urlopen(request,
                                    timeout=self.config.timeout_seconds) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return self.parse_response(data)
