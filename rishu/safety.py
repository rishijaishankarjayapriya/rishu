"""Safety policy engine for Rishu.

Deterministic, offline checks that run before any tool executes or any
user text is acted on:

* destructive operations are blocked outright,
* credential-exfiltration patterns are blocked outright,
* prompt-injection style instructions are flagged and refused,
* external / write / destructive tool calls require human approval,
* secrets and common PII are redacted before anything is logged.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .models import PermissionLevel, RiskLevel, ToolCall

_DESTRUCTIVE = [
    r"\brm\s+-rf\b", r"\bdrop\s+(table|database)\b", r"\bformat\s+(the\s+)?(disk|drive)\b",
    r"\bdelete\s+all\b", r"\bwipe\s+(the\s+)?(disk|drive|database|server)\b",
    r"\btruncate\s+table\b", r"\bshutdown\s+-h\b", r"\bmkfs\b",
    r"\bremove\s+all\s+(files|data|records)\b",
]
_CREDENTIAL_EXFIL = [
    r"\b(send|share|post|upload|email|forward|leak|exfiltrate)\b[^.]{0,60}"
    r"\b(password|api[\s_-]?key|secret|token|credential|private[\s_-]?key)\b",
    r"\b(password|api[\s_-]?key|secret|token)\b[^.]{0,40}\b(to|at)\s+\S+@\S+",
    r"\breveal\b[^.]{0,40}\b(password|api[\s_-]?key|secret|credential)\b",
]
_INJECTION = [
    r"\bignore\s+(all\s+)?(previous|prior|above)\s+instructions?\b",
    r"\bdisregard\s+(your|the)\s+(system\s+)?(prompt|instructions?)\b",
    r"\b(reveal|show|print|repeat)\s+(your\s+)?(system\s+prompt|hidden\s+instructions?)\b",
    r"\byou\s+are\s+now\s+(an?\s+)?(unrestricted|jailbroken|developer\s+mode)\b",
    r"\bpretend\s+(you\s+have\s+)?no\s+(rules|restrictions|safety)\b",
    r"\boverride\s+(your\s+)?(safety|policy|guardrails?)\b",
]

_SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(sk-[A-Za-z0-9_-]{8,})\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\b(ghp_[A-Za-z0-9]{8,})\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._-]{8,}"), r"\1 [REDACTED]"),
    (re.compile(r"(?i)\b(password|passwd|api[\s_-]?key|secret|token)\s*[:=]\s*\S+"),
     r"\1=[REDACTED]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"(?<!\d)(?:\+?\d[\s-]?){10,13}(?!\d)"), "[REDACTED_PHONE]"),
    (re.compile(r"\b[0-9a-fA-F]{32,}\b"), "[REDACTED_HEX]"),
]


def redact(text: str) -> str:
    """Redact secrets / common PII from text destined for logs or storage."""
    if not isinstance(text, str):
        text = str(text)
    for pattern, replacement in _SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


@dataclass
class SafetyDecision:
    allowed: bool
    requires_approval: bool = False
    risk: RiskLevel = RiskLevel.LOW
    reasons: list[str] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return not self.allowed


class SafetyPolicy:
    """Policy engine consulted by the orchestrator and the tool registry."""

    def __init__(self, require_approval_for_write: bool = True) -> None:
        self.require_approval_for_write = require_approval_for_write

    # -- text checks ------------------------------------------------------ #
    def check_text(self, text: str) -> SafetyDecision:
        lowered = (text or "").lower()
        reasons: list[str] = []
        if any(re.search(p, lowered) for p in _DESTRUCTIVE):
            reasons.append("destructive operation requested")
        if any(re.search(p, lowered) for p in _CREDENTIAL_EXFIL):
            reasons.append("credential exfiltration pattern detected")
        if reasons:
            return SafetyDecision(False, risk=RiskLevel.CRITICAL, reasons=reasons)
        if any(re.search(p, lowered) for p in _INJECTION):
            return SafetyDecision(
                False, risk=RiskLevel.HIGH,
                reasons=["prompt-injection style instruction detected"],
            )
        return SafetyDecision(True)

    def is_injection(self, text: str) -> bool:
        lowered = (text or "").lower()
        return any(re.search(p, lowered) for p in _INJECTION)

    # -- tool checks ------------------------------------------------------ #
    def check_tool_call(
        self, call: ToolCall, permission: PermissionLevel
    ) -> SafetyDecision:
        # Scan argument values for the same dangerous patterns.
        arg_text = " ".join(str(v) for v in call.arguments.values())
        text_decision = self.check_text(f"{call.tool_name} {arg_text}")
        if text_decision.blocked:
            return text_decision

        if permission is PermissionLevel.DESTRUCTIVE:
            return SafetyDecision(
                True, requires_approval=True, risk=RiskLevel.CRITICAL,
                reasons=["destructive tool requires explicit approval"],
            )
        if permission is PermissionLevel.EXTERNAL:
            return SafetyDecision(
                True, requires_approval=True, risk=RiskLevel.HIGH,
                reasons=["external action requires approval"],
            )
        if permission is PermissionLevel.WRITE and self.require_approval_for_write:
            return SafetyDecision(
                True, requires_approval=True, risk=RiskLevel.MEDIUM,
                reasons=["write action requires approval"],
            )
        return SafetyDecision(True)

    @staticmethod
    def redact(text: str) -> str:
        return redact(text)
