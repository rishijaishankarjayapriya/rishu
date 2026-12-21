"""AgentOrchestrator: ties planner, memory, tools, safety, provider,
conversation, scheduler and briefing into one coherent agent.

Intent handling in ``handle_message`` is deliberately deterministic and
transparent: explicit commands (remember / add task / remind me / calculate /
plan / briefing) act directly; write/external tool actions go through the
approval gate; everything else is answered by the configured provider with
memory/task context. Unsafe requests are refused with a clear reason.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .briefing import BriefingGenerator
from .conversation import RISHU_PERSONA, ConversationManager
from .memory import MemoryStore
from .models import (AgentResponse, ApprovalRequest, Briefing, Goal,
                     MemoryItem, Priority, Role, Task, ToolCall, ToolResult,
                     UserProfile)
from .planner import Planner
from .free_llm import default_provider
from .providers import LLMProvider
from .safety import SafetyPolicy
from .scheduler import Scheduler
from .storage import JSONStateStore
from .tools import ToolContext, ToolRegistry, register_builtin_tools, safe_calculate


class AgentOrchestrator:
    def __init__(self, profile: UserProfile | None = None,
                 provider: LLMProvider | None = None,
                 safety: SafetyPolicy | None = None,
                 auto_approve_writes: bool = False) -> None:
        self.profile = profile or UserProfile()
        self.provider = provider or default_provider()  # free-tier LLM if key set, else local
        self.safety = safety or SafetyPolicy()
        # When True, the user's own explicit commands (e.g. "add task ...")
        # count as approval for the resulting write tool. Programmatic tool
        # calls via execute_tool still require approval unless a callback
        # is supplied. Default False keeps the gate strict everywhere.
        self.auto_approve_writes = auto_approve_writes

        self.memory = MemoryStore()
        self.tasks: list[Task] = []
        self.goals: list[Goal] = []
        self.notes: list[dict[str, Any]] = []
        self.reminders: list = []

        self.tool_context = ToolContext(notes=self.notes, tasks=self.tasks,
                                        reminders=self.reminders,
                                        memory=self.memory)
        self.tools = register_builtin_tools(
            ToolRegistry(context=self.tool_context, safety=self.safety))
        self.planner = Planner()
        self.conversation = ConversationManager()
        self.scheduler = Scheduler(self.reminders)
        self.briefing_generator = BriefingGenerator()

    # -- helpers ---------------------------------------------------------- #
    def _approval_callback(self, explicit_user_command: bool):
        if explicit_user_command and self.auto_approve_writes:
            return lambda request: True
        return None

    def execute_tool(self, tool_name: str, arguments: dict[str, Any] | None = None,
                     approval_callback=None) -> ToolResult:
        return self.tools.execute(
            ToolCall(tool_name=tool_name, arguments=arguments or {}),
            approval_callback=approval_callback)

    def pending_approvals(self) -> list[ApprovalRequest]:
        return list(self.tools.pending.values())

    def approve(self, approval_id: str) -> ToolResult:
        return self.tools.approve(approval_id)

    def reject(self, approval_id: str) -> ToolResult:
        return self.tools.reject(approval_id)

    # -- goals / plans ---------------------------------------------------- #
    def create_goal_plan(self, title: str, description: str = "") -> tuple[Goal, Any]:
        goal = Goal(title=title, description=description)
        plan = self.planner.plan(title, context=description)
        for step in plan.steps:
            task = Task(title=step.title, description=step.description,
                        goal_id=goal.id,
                        priority=Priority.HIGH if step.risk.value in
                        ("high", "critical") else Priority.NORMAL)
            self.tasks.append(task)
            goal.task_ids.append(task.id)
        self.goals.append(goal)
        return goal, plan

    def daily_briefing(self, now: datetime | None = None) -> Briefing:
        return self.briefing_generator.generate(
            self.profile, self.tasks, self.goals, self.memory,
            self.scheduler, now=now)

    # -- main entry point ------------------------------------------------- #
    def handle_message(self, text: str, session_id: str = "default") -> AgentResponse:
        if not text or not text.strip():
            return AgentResponse(text="Say something and I'll get on it.",
                                 session_id=session_id)
        text = text.strip()
        self.conversation.add_message(session_id, Role.USER, text)

        decision = self.safety.check_text(text)
        if decision.blocked:
            reply = ("I can't help with that: " + "; ".join(decision.reasons) +
                     ". If you meant something safer, rephrase it and I'll "
                     "happily help.")
            self.conversation.add_message(session_id, Role.ASSISTANT, reply)
            return AgentResponse(text=reply, session_id=session_id,
                                 actions_taken=["safety_block"])

        lowered = text.lower()
        response = (
            self._try_remember(text, lowered, session_id)
            or self._try_calculate(text, lowered, session_id)
            or self._try_task(text, lowered, session_id)
            or self._try_reminder(text, lowered, session_id)
            or self._try_briefing(lowered, session_id)
            or self._try_plan(text, lowered, session_id)
            or self._provider_reply(text, session_id)
        )
        self.conversation.add_message(session_id, Role.ASSISTANT, response.text)
        return response

    # -- intents ---------------------------------------------------------- #
    def _try_remember(self, text: str, lowered: str,
                      session_id: str) -> AgentResponse | None:
        match = re.match(r"(?:please\s+)?remember(?:\s+that)?\s*[:\-]?\s+(.+)",
                         text, re.IGNORECASE)
        if not match:
            return None
        content = match.group(1).strip().rstrip(".")
        tags = [w for w in re.findall(r"#(\w+)", content)]
        content = re.sub(r"#\w+", "", content).strip()
        if not content:
            return AgentResponse(text="Enna remember pannanum? Tell me the fact after 'remember'.",
                                 session_id=session_id)
        item = self.memory.add(content, tags=tags, importance=0.7)
        return AgentResponse(
            text=f"Saved to memory: \"{item.content}\". I'll bring it up when "
                 "it's relevant, and you can ask me to forget it anytime.",
            session_id=session_id, actions_taken=["memory_add"],
            memories_used=[item.id])

    def _try_calculate(self, text: str, lowered: str,
                       session_id: str) -> AgentResponse | None:
        match = re.search(
            r"(?:calculate|compute|what(?:'s| is))\s+([0-9][0-9\s\.\+\-\*/\(\)%]*[0-9\)])",
            lowered)
        if not match:
            return None
        expression = match.group(1).strip()
        try:
            value = safe_calculate(expression)
        except (ValueError, ZeroDivisionError, SyntaxError, OverflowError) as exc:
            return AgentResponse(text=f"I couldn't calculate that: {exc}",
                                 session_id=session_id)
        if value != value or value in (float("inf"), float("-inf")):
            return AgentResponse(text="That number is too big to calculate safely.",
                                 session_id=session_id)
        pretty = int(value) if value == int(value) else round(value, 6)
        return AgentResponse(text=f"{expression} = {pretty}",
                             session_id=session_id, actions_taken=["calculator"])

    def _try_task(self, text: str, lowered: str,
                  session_id: str) -> AgentResponse | None:
        match = re.match(r"(?:add|create)\s+(?:a\s+)?task\s*[:\-]?\s+(.+)",
                         text, re.IGNORECASE)
        if not match:
            return None
        title = match.group(1).strip().rstrip(".")
        if not title:
            return AgentResponse(text="Task title sollunga — 'add task: <title>' maari.",
                                 session_id=session_id)
        result = self.execute_tool(
            "task_create", {"title": title},
            approval_callback=self._approval_callback(True))
        if not result.success and result.status != "pending_approval":
            return AgentResponse(text=f"I couldn't add that task: {result.error or 'unknown error'}",
                                 session_id=session_id)
        if result.status == "pending_approval":
            return AgentResponse(
                text=f"Ready to add task \"{title}\" — approve it and it's done.",
                session_id=session_id, actions_taken=["approval_requested"],
                pending_approvals=self.pending_approvals())
        return AgentResponse(text=f"Task added: \"{title}\".",
                             session_id=session_id, actions_taken=["task_create"])

    def _try_reminder(self, text: str, lowered: str,
                      session_id: str) -> AgentResponse | None:
        match = re.match(r"remind me\s+(?:to\s+)?(.+)", text, re.IGNORECASE)
        if not match:
            return None
        body = match.group(1).strip().rstrip(".")
        minutes = 60.0
        time_match = re.search(
            r"\bin\s+(\d+(?:\.\d+)?)\s*(minutes?|mins?|hours?|hrs?|days?)\b",
            body, re.IGNORECASE)
        if time_match:
            amount = float(time_match.group(1))
            unit = time_match.group(2).lower()
            minutes = amount * (1440 if unit.startswith("day") else
                                60 if unit.startswith(("hour", "hr")) else 1)
            body = (body[:time_match.start()] + body[time_match.end():]).strip()
        if not body:
            return AgentResponse(text="Enna remind pannanum? 'remind me to <thing> in 30 minutes' maari sollunga.",
                                 session_id=session_id)
        result = self.execute_tool(
            "reminder_create", {"title": body, "in_minutes": minutes},
            approval_callback=self._approval_callback(True))
        if not result.success and result.status != "pending_approval":
            return AgentResponse(text=f"I couldn't set that reminder: {result.error or 'unknown error'}",
                                 session_id=session_id)
        if result.status == "pending_approval":
            return AgentResponse(
                text=f"Ready to set a reminder for \"{body}\" — approve it "
                     "and I'll watch the clock.",
                session_id=session_id, actions_taken=["approval_requested"],
                pending_approvals=self.pending_approvals())
        due = datetime.now(timezone.utc) + timedelta(minutes=minutes)
        return AgentResponse(
            text=f"Reminder set: \"{body}\" at {due:%H:%M %Z}.",
            session_id=session_id, actions_taken=["reminder_create"])

    def _try_briefing(self, lowered: str,
                      session_id: str) -> AgentResponse | None:
        if "briefing" not in lowered and "my day" not in lowered:
            return None
        briefing = self.daily_briefing()
        return AgentResponse(text=briefing.render(), session_id=session_id,
                             actions_taken=["briefing"], briefing=briefing)

    def _try_plan(self, text: str, lowered: str,
                  session_id: str) -> AgentResponse | None:
        match = re.match(
            r"(?:plan|create a plan for|help me plan|my goal is|goal)\s*[:\-]?\s+(.+)",
            text, re.IGNORECASE)
        if not match:
            return None
        objective = match.group(1).strip().rstrip(".")
        goal, plan = self.create_goal_plan(objective)
        return AgentResponse(
            text=(f"Goal saved and planned.\n{self.planner.summarize(plan)}\n"
                  "I've added each step as a task so we can track progress."),
            session_id=session_id, actions_taken=["goal_create", "plan_create"],
            plan=plan)

    def _provider_reply(self, text: str, session_id: str) -> AgentResponse:
        relevant = self.memory.search(text, limit=3)
        context = {
            "user_name": self.profile.name,
            "system_prompt": RISHU_PERSONA.system_prompt,
            "memories": [m.content for m in relevant],
            "open_tasks": [t.title for t in self.tasks if t.is_open],
            "reminders_due": [r.title for r in self.scheduler.due()],
        }
        try:
            reply = self.provider.generate(
                self.conversation.context_messages(session_id), context)
        except Exception:
            reply = ("I couldn't reach my brain just now — try again in a "
                     "moment, or ask me to plan, remember, or remind.")
        return AgentResponse(text=reply, session_id=session_id,
                             memories_used=[m.id for m in relevant])

    # -- state export / import -------------------------------------------- #
    def export_state(self) -> dict[str, Any]:
        return {
            "version": 1,
            "profile": self.profile.to_dict(),
            "memories": [m.to_dict() for m in self.memory.all()],
            "tasks": [t.to_dict() for t in self.tasks],
            "goals": [g.to_dict() for g in self.goals],
            "reminders": [r.to_dict() for r in self.reminders],
            "notes": list(self.notes),
            "audit_log": [a.to_dict() for a in self.tools.audit_log],
        }

    def import_state(self, state: dict[str, Any]) -> None:
        self.profile = UserProfile.from_dict(state.get("profile", {}))
        self.memory = MemoryStore()
        for raw in state.get("memories", []):
            self.memory.add_item(MemoryItem.from_dict(raw))
        self.tasks = [Task.from_dict(t) for t in state.get("tasks", [])]
        self.goals = [Goal.from_dict(g) for g in state.get("goals", [])]
        from .models import Reminder
        self.reminders = [Reminder.from_dict(r) for r in state.get("reminders", [])]
        self.notes = list(state.get("notes", []))
        # Rebind shared containers so tools/scheduler see imported state.
        self.tool_context = ToolContext(notes=self.notes, tasks=self.tasks,
                                        reminders=self.reminders,
                                        memory=self.memory)
        self.tools.context = self.tool_context
        self.scheduler = Scheduler(self.reminders)

    def save(self, path: str | Path) -> Path:
        return JSONStateStore(path).save(self.export_state())

    def load(self, path: str | Path) -> bool:
        state = JSONStateStore(path).load()
        if state is None:
            return False
        self.import_state(state)
        return True
