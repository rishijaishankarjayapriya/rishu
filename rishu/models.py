"""Core domain models for Rishu.

All models are plain dataclasses (Python 3.12 standard library only) with
validation in ``__post_init__`` and JSON-friendly ``to_dict`` / ``from_dict``
round-tripping. Enums serialize to their string values and datetimes to
ISO-8601 strings, so any model can be persisted as JSON without custom
encoders.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, fields, is_dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def _serialize(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, datetime):
        return value.isoformat()
    if is_dataclass(value) and not isinstance(value, type):
        return value.to_dict()  # type: ignore[attr-defined]
    if isinstance(value, (list, tuple)):
        return [_serialize(v) for v in value]
    if isinstance(value, dict):
        return {k: _serialize(v) for k, v in value.items()}
    return value


def _deserialize(cls: type, data: dict[str, Any]) -> Any:
    """Rebuild a dataclass from ``to_dict`` output, coercing enums/datetimes."""
    hints = {f.name: f.type for f in fields(cls)}  # type: ignore[arg-type]
    kwargs: dict[str, Any] = {}
    for name, raw in data.items():
        if name not in hints:
            continue
        annotation = hints[name]
        kwargs[name] = _coerce(annotation, raw)
    return cls(**kwargs)


def _coerce(annotation: Any, raw: Any) -> Any:
    if raw is None:
        return None
    text = annotation if isinstance(annotation, str) else getattr(annotation, "__name__", "")
    # Enum fields: match by class name appearing in the annotation string.
    for enum_cls in _ENUMS:
        if enum_cls.__name__ in text and isinstance(raw, str):
            return enum_cls(raw)
    if "datetime" in text and isinstance(raw, str):
        return datetime.fromisoformat(raw)
    # Nested dataclasses / lists of dataclasses.
    for dc in _DATACLASSES:
        if dc.__name__ in text:
            if isinstance(raw, dict):
                return dc.from_dict(raw)
            if isinstance(raw, list):
                return [dc.from_dict(item) if isinstance(item, dict) else item for item in raw]
    return raw


class Serializable:
    """Mixin providing ``to_dict`` / ``from_dict`` for dataclasses."""

    def to_dict(self) -> dict[str, Any]:
        return {f.name: _serialize(getattr(self, f.name)) for f in fields(self)}  # type: ignore[arg-type]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Any:
        if not isinstance(data, dict):
            raise ValueError(f"{cls.__name__}.from_dict expects a dict")
        return _deserialize(cls, data)


# --------------------------------------------------------------------------- #
# Enums
# --------------------------------------------------------------------------- #
class Role(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class Priority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"

    @property
    def weight(self) -> int:
        return {"low": 1, "normal": 2, "high": 3, "urgent": 4}[self.value]


class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"


class GoalStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    ACHIEVED = "achieved"
    ABANDONED = "abandoned"


class MemoryScope(str, Enum):
    """Privacy scope controlling where a memory may surface."""

    PRIVATE = "private"    # only in direct conversation with the owner
    PERSONAL = "personal"  # briefings and planning for the owner
    SHARED = "shared"      # may be included in shared/exported contexts


class PermissionLevel(str, Enum):
    READ = "read"
    WRITE = "write"
    EXTERNAL = "external"
    DESTRUCTIVE = "destructive"

    @property
    def requires_approval(self) -> bool:
        return self is not PermissionLevel.READ


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


class Recurrence(str, Enum):
    NONE = "none"
    DAILY = "daily"
    WEEKDAYS = "weekdays"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


# --------------------------------------------------------------------------- #
# Models
# --------------------------------------------------------------------------- #
@dataclass
class Message(Serializable):
    role: Role
    content: str
    id: str = field(default_factory=lambda: _new_id("msg"))
    created_at: datetime = field(default_factory=_now)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if isinstance(self.role, str):
            self.role = Role(self.role)
        if not isinstance(self.content, str) or not self.content.strip():
            raise ValueError("Message content must be a non-empty string")


@dataclass
class UserProfile(Serializable):
    name: str = "Friend"
    preferred_language: str = "en"
    timezone: str = "Asia/Kolkata"
    interests: list[str] = field(default_factory=list)
    communication_style: str = "warm and direct"
    id: str = field(default_factory=lambda: _new_id("user"))

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("UserProfile name must be non-empty")


@dataclass
class MemoryItem(Serializable):
    content: str
    tags: list[str] = field(default_factory=list)
    importance: float = 0.5
    scope: MemoryScope = MemoryScope.PERSONAL
    pinned: bool = False
    source: str = "conversation"
    id: str = field(default_factory=lambda: _new_id("mem"))
    created_at: datetime = field(default_factory=_now)
    last_accessed_at: datetime = field(default_factory=_now)
    access_count: int = 0

    def __post_init__(self) -> None:
        if not self.content.strip():
            raise ValueError("MemoryItem content must be non-empty")
        if not 0.0 <= self.importance <= 1.0:
            raise ValueError("MemoryItem importance must be between 0 and 1")
        if isinstance(self.scope, str):
            self.scope = MemoryScope(self.scope)
        self.tags = sorted({t.strip().lower() for t in self.tags if t.strip()})


@dataclass
class Task(Serializable):
    title: str
    description: str = ""
    status: TaskStatus = TaskStatus.TODO
    priority: Priority = Priority.NORMAL
    due_at: datetime | None = None
    goal_id: str | None = None
    tags: list[str] = field(default_factory=list)
    id: str = field(default_factory=lambda: _new_id("task"))
    created_at: datetime = field(default_factory=_now)
    completed_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("Task title must be non-empty")
        if isinstance(self.status, str):
            self.status = TaskStatus(self.status)
        if isinstance(self.priority, str):
            self.priority = Priority(self.priority)

    @property
    def is_open(self) -> bool:
        return self.status in (TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.BLOCKED)

    def complete(self, when: datetime | None = None) -> None:
        self.status = TaskStatus.DONE
        self.completed_at = when or _now()


@dataclass
class Goal(Serializable):
    title: str
    description: str = ""
    status: GoalStatus = GoalStatus.ACTIVE
    target_date: datetime | None = None
    progress: float = 0.0
    task_ids: list[str] = field(default_factory=list)
    id: str = field(default_factory=lambda: _new_id("goal"))
    created_at: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("Goal title must be non-empty")
        if not 0.0 <= self.progress <= 1.0:
            raise ValueError("Goal progress must be between 0 and 1")
        if isinstance(self.status, str):
            self.status = GoalStatus(self.status)


@dataclass
class Reminder(Serializable):
    title: str
    due_at: datetime
    recurrence: Recurrence = Recurrence.NONE
    interval: int = 1
    enabled: bool = True
    snoozed_until: datetime | None = None
    last_fired_at: datetime | None = None
    id: str = field(default_factory=lambda: _new_id("rem"))
    created_at: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("Reminder title must be non-empty")
        if not isinstance(self.due_at, datetime):
            raise ValueError("Reminder due_at must be a datetime")
        if self.interval < 1:
            raise ValueError("Reminder interval must be >= 1")
        if isinstance(self.recurrence, str):
            self.recurrence = Recurrence(self.recurrence)

    @property
    def effective_due(self) -> datetime:
        return self.snoozed_until or self.due_at


# Schedule is the planner-facing alias for a reminder-like entry.
Schedule = Reminder


@dataclass
class ToolCall(Serializable):
    tool_name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    id: str = field(default_factory=lambda: _new_id("call"))
    requested_at: datetime = field(default_factory=_now)
    requested_by: str = "agent"

    def __post_init__(self) -> None:
        if not self.tool_name.strip():
            raise ValueError("ToolCall tool_name must be non-empty")
        if not isinstance(self.arguments, dict):
            raise ValueError("ToolCall arguments must be a dict")


@dataclass
class ToolResult(Serializable):
    tool_name: str
    success: bool
    output: Any = None
    error: str | None = None
    status: str = "completed"  # completed | pending_approval | denied | blocked
    approval_id: str | None = None
    call_id: str | None = None
    executed_at: datetime = field(default_factory=_now)


@dataclass
class ApprovalRequest(Serializable):
    tool_call: ToolCall
    permission: PermissionLevel
    risk: RiskLevel = RiskLevel.MEDIUM
    reason: str = ""
    status: ApprovalStatus = ApprovalStatus.PENDING
    id: str = field(default_factory=lambda: _new_id("apr"))
    created_at: datetime = field(default_factory=_now)
    decided_at: datetime | None = None

    def __post_init__(self) -> None:
        if isinstance(self.permission, str):
            self.permission = PermissionLevel(self.permission)
        if isinstance(self.risk, str):
            self.risk = RiskLevel(self.risk)
        if isinstance(self.status, str):
            self.status = ApprovalStatus(self.status)

    def decide(self, approved: bool, when: datetime | None = None) -> None:
        self.status = ApprovalStatus.APPROVED if approved else ApprovalStatus.REJECTED
        self.decided_at = when or _now()


@dataclass
class PlanStep(Serializable):
    title: str
    description: str = ""
    depends_on: list[str] = field(default_factory=list)
    risk: RiskLevel = RiskLevel.LOW
    estimated_minutes: int = 30
    status: TaskStatus = TaskStatus.TODO
    tool_name: str | None = None
    id: str = field(default_factory=lambda: _new_id("step"))

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("PlanStep title must be non-empty")
        if self.estimated_minutes < 0:
            raise ValueError("PlanStep estimated_minutes must be >= 0")
        if isinstance(self.risk, str):
            self.risk = RiskLevel(self.risk)
        if isinstance(self.status, str):
            self.status = TaskStatus(self.status)


@dataclass
class Plan(Serializable):
    objective: str
    steps: list[PlanStep] = field(default_factory=list)
    id: str = field(default_factory=lambda: _new_id("plan"))
    created_at: datetime = field(default_factory=_now)
    notes: str = ""

    def __post_init__(self) -> None:
        if not self.objective.strip():
            raise ValueError("Plan objective must be non-empty")

    @property
    def total_estimated_minutes(self) -> int:
        return sum(s.estimated_minutes for s in self.steps)

    @property
    def highest_risk(self) -> RiskLevel:
        order = [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]
        if not self.steps:
            return RiskLevel.LOW
        return max((s.risk for s in self.steps), key=order.index)

    def ready_steps(self) -> list[PlanStep]:
        done = {s.id for s in self.steps if s.status is TaskStatus.DONE}
        return [
            s for s in self.steps
            if s.status is TaskStatus.TODO and all(d in done for d in s.depends_on)
        ]


@dataclass
class Briefing(Serializable):
    headline: str
    summary: str
    priorities: list[str] = field(default_factory=list)
    reminders_due: list[str] = field(default_factory=list)
    goal_updates: list[str] = field(default_factory=list)
    memory_highlights: list[str] = field(default_factory=list)
    suggested_focus: str = ""
    id: str = field(default_factory=lambda: _new_id("brief"))
    generated_at: datetime = field(default_factory=_now)

    def render(self) -> str:
        lines = [self.headline, "", self.summary]
        for title, items in (
            ("Top priorities", self.priorities),
            ("Reminders due", self.reminders_due),
            ("Goals", self.goal_updates),
            ("Worth remembering", self.memory_highlights),
        ):
            if items:
                lines += ["", f"{title}:"] + [f"  - {item}" for item in items]
        if self.suggested_focus:
            lines += ["", f"Suggested focus: {self.suggested_focus}"]
        return "\n".join(lines)


@dataclass
class AgentResponse(Serializable):
    text: str
    session_id: str = "default"
    actions_taken: list[str] = field(default_factory=list)
    pending_approvals: list[ApprovalRequest] = field(default_factory=list)
    plan: Plan | None = None
    briefing: Briefing | None = None
    memories_used: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        if not isinstance(self.text, str):
            raise ValueError("AgentResponse text must be a string")


@dataclass
class AuditEntry(Serializable):
    action: str
    detail: str = ""
    actor: str = "agent"
    outcome: str = "ok"
    id: str = field(default_factory=lambda: _new_id("audit"))
    created_at: datetime = field(default_factory=_now)


_ENUMS = (Role, Priority, TaskStatus, GoalStatus, MemoryScope, PermissionLevel,
          RiskLevel, ApprovalStatus, Recurrence)
_DATACLASSES = (Message, UserProfile, MemoryItem, Task, Goal, Reminder, ToolCall,
                ToolResult, ApprovalRequest, PlanStep, Plan, Briefing,
                AgentResponse, AuditEntry)

__all__ = [name for name in dir() if not name.startswith("_")]
