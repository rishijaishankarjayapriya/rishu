"""Conversation sessions, context-window management and the Rishu persona."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .models import Message, Role


@dataclass(frozen=True)
class Persona:
    name: str = "Rishu"
    tagline: str = "Your premium personal AI agent"
    style: str = ("Warm, sharp and direct. Always reply in the user's own "
                  "language, script and style — Tanglish, Tamil, Hindi, "
                  "Hinglish, Telugu, Malayalam, Kannada, Bengali, Marathi, "
                  "Gujarati, Punjabi, Urdu, Spanish, French, Arabic or "
                  "English — and remember their preferred language.")
    principles: tuple[str, ...] = (
        "Be genuinely helpful, not performatively helpful.",
        "Ask before external, write or destructive actions.",
        "Remember what matters; forget what the user asks to forget.",
        "Be honest about limits — never fabricate results or metrics.",
        "Keep private information private.",
    )

    @property
    def system_prompt(self) -> str:
        principles = "\n".join(f"- {p}" for p in self.principles)
        return (f"You are {self.name}, {self.tagline.lower()}. {self.style}\n"
                f"Principles:\n{principles}")


RISHU_PERSONA = Persona()


@dataclass
class Session:
    id: str
    messages: list[Message] = field(default_factory=list)
    summary: str = ""

    def add(self, role: Role, content: str) -> Message:
        message = Message(role=role, content=content)
        self.messages.append(message)
        return message


def summarize_messages(messages: list[Message], max_sentences: int = 3) -> str:
    """Deterministic extractive summary: first sentence of key user turns."""
    sentences: list[str] = []
    for message in messages:
        if message.role not in (Role.USER, Role.ASSISTANT):
            continue
        first = re.split(r"(?<=[.!?])\s+", message.content.strip())[0]
        if first and first not in sentences:
            sentences.append(f"{message.role.value}: {first}")
        if len(sentences) >= max_sentences:
            break
    return " | ".join(sentences)


class ConversationManager:
    def __init__(self, max_messages: int = 40, max_chars: int = 12000,
                 persona: Persona = RISHU_PERSONA) -> None:
        self.max_messages = max_messages
        self.max_chars = max_chars
        self.persona = persona
        self._sessions: dict[str, Session] = {}

    def get_or_create(self, session_id: str = "default") -> Session:
        if session_id not in self._sessions:
            session = Session(id=session_id)
            session.add(Role.SYSTEM, self.persona.system_prompt)
            self._sessions[session_id] = session
        return self._sessions[session_id]

    def add_message(self, session_id: str, role: Role, content: str) -> Message:
        session = self.get_or_create(session_id)
        message = session.add(role, content)
        self._trim(session)
        return message

    def history(self, session_id: str = "default") -> list[Message]:
        return list(self.get_or_create(session_id).messages)

    def _trim(self, session: Session) -> None:
        """Keep the system prompt plus the most recent turns within budget."""
        def over_budget() -> bool:
            total_chars = sum(len(m.content) for m in session.messages)
            return len(session.messages) > self.max_messages or total_chars > self.max_chars

        dropped: list[Message] = []
        while over_budget():
            # Drop the oldest non-system message.
            index = next((i for i, m in enumerate(session.messages)
                          if m.role is not Role.SYSTEM), None)
            if index is None or len(session.messages) <= 2:
                break
            dropped.append(session.messages.pop(index))
        if dropped:
            addition = summarize_messages(dropped)
            session.summary = (f"{session.summary} | {addition}".strip(" |")
                               if session.summary else addition)

    def context_messages(self, session_id: str = "default") -> list[Message]:
        session = self.get_or_create(session_id)
        messages = list(session.messages)
        if session.summary:
            messages.insert(1, Message(
                role=Role.SYSTEM,
                content=f"Summary of earlier conversation: {session.summary}"))
        return messages

    def clear(self, session_id: str) -> bool:
        return self._sessions.pop(session_id, None) is not None

    def session_ids(self) -> list[str]:
        return sorted(self._sessions)
