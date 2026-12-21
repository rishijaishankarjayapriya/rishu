"""Rishu — a premium personal AI agent platform.

Original, offline-first core: long-term memory, deterministic planning,
permission-gated tools, safety policy, scheduling, daily briefings and a
provider abstraction that runs with no keys and no network.
"""

from .briefing import BriefingGenerator
from .cost_guard import (COST_CAP_RATIO, PLAN_COST_CEILING_INR,
                         CostDecision, CostGuard)
from .conversation import RISHU_PERSONA, ConversationManager, Persona, Session
from .language import (LANGUAGES, DetectedLanguage, LanguagePreference,
                       detect_language, localized)
from .memory import MemoryStore
from .models import (AgentResponse, ApprovalRequest, ApprovalStatus,
                     AuditEntry, Briefing, Goal, GoalStatus, MemoryItem,
                     MemoryScope, Message, PermissionLevel, Plan, PlanStep,
                     Priority, Recurrence, Reminder, RiskLevel, Role,
                     Schedule, Task, TaskStatus, ToolCall, ToolResult,
                     UserProfile)
from .orchestrator import AgentOrchestrator
from .parity import (WORKFLOWS, ApprovalCard, BackgroundTask, Connector, ConnectorHub,
                     ConnectorStatus, Feed, FeedUnit, Ideas, Library,
                     OptionsWidget, ParityHub, PeopleGraph, Personality,
                     Reaction, SecureVault, Spaces, TaskBoard, TaskPhase,
                     VoiceNote, WorkflowEngine, WorkflowRun, WorkflowSpec)
from .planner import Planner, classify_risk
from .providers import (LLMProvider, MockLLMProvider,
                        OpenAICompatibleProvider, ProviderConfig)
from .safety import SafetyDecision, SafetyPolicy, redact
from .scheduler import Scheduler, next_occurrence
from .storage import JSONStateStore, SQLiteStateStore
from .subscriptions import (PLANS, PLAY_PRODUCT_IDS, BillingPeriod,
                            FeatureNotAvailable, Plan, PlanSpec,
                            QuotaExceeded, Subscription,
                            SubscriptionManager, SubscriptionStatus, Usage)
from .tools import (Tool, ToolContext, ToolRegistry, register_builtin_tools,
                    safe_calculate)

__version__ = "0.1.0"

__all__ = [
    "AgentOrchestrator", "ApprovalCard", "BackgroundTask", "Connector",
    "ConnectorHub", "ConnectorStatus", "Feed", "FeedUnit", "Ideas", "Library",
    "OptionsWidget", "ParityHub", "PeopleGraph", "Personality", "Reaction",
    "SecureVault", "Spaces", "WORKFLOWS", "WorkflowEngine", "WorkflowRun",
    "WorkflowSpec", "TaskBoard", "TaskPhase", "VoiceNote", "AgentResponse", "ApprovalRequest", "ApprovalStatus",
    "AuditEntry", "Briefing", "BriefingGenerator", "ConversationManager",
    "LANGUAGES", "DetectedLanguage", "LanguagePreference",
    "detect_language", "localized", "Goal", "GoalStatus", "JSONStateStore", "LLMProvider", "MemoryItem",
    "MemoryScope", "MemoryStore", "Message", "MockLLMProvider",
    "OpenAICompatibleProvider", "PermissionLevel", "Persona", "Plan",
    "PlanStep", "Planner", "Priority", "ProviderConfig", "RISHU_PERSONA",
    "Recurrence", "Reminder", "RiskLevel", "Role", "SQLiteStateStore",
    "SafetyDecision", "SafetyPolicy", "Schedule", "Scheduler", "Session",
    "COST_CAP_RATIO", "PLAN_COST_CEILING_INR", "CostDecision", "CostGuard", "BillingPeriod", "FeatureNotAvailable", "PLANS", "PLAY_PRODUCT_IDS",
    "Plan", "PlanSpec", "QuotaExceeded", "Subscription",
    "SubscriptionManager", "SubscriptionStatus", "Task", "TaskStatus", "Usage", "Tool", "ToolCall", "ToolContext", "ToolRegistry",
    "ToolResult", "UserProfile", "classify_risk", "next_occurrence",
    "redact", "register_builtin_tools", "safe_calculate", "__version__",
]
