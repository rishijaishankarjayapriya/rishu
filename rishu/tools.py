"""Tool registry with permission gates, approvals and an audit log.

Permission levels: READ tools run immediately; WRITE, EXTERNAL and
DESTRUCTIVE tools require approval — either from an approval callback
supplied by the caller, or they are parked as pending ApprovalRequests
that a human later approves or rejects. Every attempt is audit-logged
(with secrets redacted).
"""

from __future__ import annotations

import ast
import operator
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from .memory import MemoryStore
from .models import (ApprovalRequest, AuditEntry, PermissionLevel, Reminder,
                     RiskLevel, Task, ToolCall, ToolResult)
from .safety import SafetyPolicy, redact

ApprovalCallback = Callable[[ApprovalRequest], bool]
ToolFn = Callable[[dict[str, Any], "ToolContext"], Any]


@dataclass
class ToolContext:
    """Mutable state built-in tools operate on (owned by the orchestrator)."""

    notes: list[dict[str, Any]] = field(default_factory=list)
    tasks: list[Task] = field(default_factory=list)
    reminders: list[Reminder] = field(default_factory=list)
    memory: MemoryStore = field(default_factory=MemoryStore)


@dataclass
class Tool:
    name: str
    description: str
    permission: PermissionLevel
    fn: ToolFn
    parameters: dict[str, str] = field(default_factory=dict)


class ToolRegistry:
    def __init__(self, context: ToolContext | None = None,
                 safety: SafetyPolicy | None = None) -> None:
        self.context = context or ToolContext()
        self.safety = safety or SafetyPolicy()
        self._tools: dict[str, Tool] = {}
        self.pending: dict[str, ApprovalRequest] = {}
        self.audit_log: list[AuditEntry] = []

    # -- registration ----------------------------------------------------- #
    def register(self, tool: Tool) -> Tool:
        if tool.name in self._tools:
            raise ValueError(f"tool already registered: {tool.name}")
        self._tools[tool.name] = tool
        return tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def list_tools(self) -> list[dict[str, Any]]:
        return [
            {"name": t.name, "description": t.description,
             "permission": t.permission.value, "parameters": t.parameters}
            for t in sorted(self._tools.values(), key=lambda t: t.name)
        ]

    def _audit(self, action: str, detail: str, outcome: str) -> None:
        self.audit_log.append(AuditEntry(action=action, detail=redact(detail),
                                         outcome=outcome))

    # -- execution -------------------------------------------------------- #
    def execute(self, call: ToolCall,
                approval_callback: ApprovalCallback | None = None) -> ToolResult:
        tool = self._tools.get(call.tool_name)
        if tool is None:
            self._audit("tool.execute", f"unknown tool {call.tool_name}", "error")
            return ToolResult(tool_name=call.tool_name, success=False,
                              error=f"unknown tool: {call.tool_name}",
                              status="blocked", call_id=call.id)

        decision = self.safety.check_tool_call(call, tool.permission)
        if decision.blocked:
            reason = "; ".join(decision.reasons)
            self._audit("tool.execute", f"{call.tool_name}: {reason}", "blocked")
            return ToolResult(tool_name=call.tool_name, success=False, error=reason,
                              status="blocked", call_id=call.id)

        if decision.requires_approval:
            request = ApprovalRequest(tool_call=call, permission=tool.permission,
                                      risk=decision.risk,
                                      reason="; ".join(decision.reasons))
            if approval_callback is None:
                self.pending[request.id] = request
                self._audit("tool.approval_requested",
                            f"{call.tool_name} ({tool.permission.value})", "pending")
                return ToolResult(tool_name=call.tool_name, success=False,
                                  status="pending_approval",
                                  approval_id=request.id, call_id=call.id,
                                  error="approval required")
            if not approval_callback(request):
                request.decide(False)
                self._audit("tool.execute", f"{call.tool_name} denied", "denied")
                return ToolResult(tool_name=call.tool_name, success=False,
                                  status="denied", approval_id=request.id,
                                  call_id=call.id, error="approval denied")
            request.decide(True)

        return self._run(tool, call)

    def _run(self, tool: Tool, call: ToolCall) -> ToolResult:
        try:
            output = tool.fn(call.arguments, self.context)
        except Exception as exc:  # tool errors are results, not crashes
            self._audit("tool.execute", f"{call.tool_name}: {exc}", "error")
            return ToolResult(tool_name=call.tool_name, success=False,
                              error=str(exc), status="error", call_id=call.id)
        self._audit("tool.execute",
                    f"{call.tool_name}({redact(str(call.arguments))})", "ok")
        return ToolResult(tool_name=call.tool_name, success=True, output=output,
                          call_id=call.id)

    def approve(self, approval_id: str) -> ToolResult:
        request = self.pending.pop(approval_id, None)
        if request is None:
            return ToolResult(tool_name="", success=False, status="error",
                              error=f"no pending approval: {approval_id}")
        request.decide(True)
        tool = self._tools[request.tool_call.tool_name]
        self._audit("tool.approved", request.tool_call.tool_name, "approved")
        result = self._run(tool, request.tool_call)
        result.approval_id = approval_id
        return result

    def reject(self, approval_id: str) -> ToolResult:
        request = self.pending.pop(approval_id, None)
        if request is None:
            return ToolResult(tool_name="", success=False, status="error",
                              error=f"no pending approval: {approval_id}")
        request.decide(False)
        self._audit("tool.rejected", request.tool_call.tool_name, "rejected")
        return ToolResult(tool_name=request.tool_call.tool_name, success=False,
                          status="denied", approval_id=approval_id,
                          call_id=request.tool_call.id, error="rejected by user")


# --------------------------------------------------------------------------- #
# Built-in safe tools
# --------------------------------------------------------------------------- #
_BIN_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
            ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
            ast.Mod: operator.mod, ast.Pow: operator.pow}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def safe_calculate(expression: str) -> float:
    """Evaluate an arithmetic expression via AST — never ``eval``."""
    if len(expression) > 200:
        raise ValueError("expression too long")
    tree = ast.parse(expression, mode="eval")

    def evaluate(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 12:
                raise ValueError("exponent too large")
            result = _BIN_OPS[type(node.op)](left, right)
            if result != result or result in (float("inf"), float("-inf")) or abs(result) > 1e308:
                raise ValueError("result too large")
            return result
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return _UNARY_OPS[type(node.op)](evaluate(node.operand))
        raise ValueError(f"unsupported expression element: {type(node).__name__}")

    return evaluate(tree)


def _calculator(args: dict, ctx: ToolContext) -> dict:
    value = safe_calculate(str(args.get("expression", "")))
    return {"expression": args.get("expression"), "result": value}


def _note_create(args: dict, ctx: ToolContext) -> dict:
    title = str(args.get("title", "")).strip()
    if not title:
        raise ValueError("note title is required")
    note = {"id": f"note_{max([int(str(n.get('id','')).split('_')[-1]) for n in ctx.notes if str(n.get('id','')).split('_')[-1].isdigit()] or [0]) + 1}", "title": title,
            "body": str(args.get("body", "")),
            "created_at": datetime.now(timezone.utc).isoformat()}
    ctx.notes.append(note)
    return note


def _note_list(args: dict, ctx: ToolContext) -> list:
    return list(ctx.notes)


def _task_create(args: dict, ctx: ToolContext) -> dict:
    task = Task(title=str(args.get("title", "")).strip(),
                description=str(args.get("description", "")))
    ctx.tasks.append(task)
    return task.to_dict()


def _task_list(args: dict, ctx: ToolContext) -> list:
    only_open = bool(args.get("only_open", True))
    return [t.to_dict() for t in ctx.tasks if t.is_open or not only_open]


def _reminder_create(args: dict, ctx: ToolContext) -> dict:
    minutes = float(args.get("in_minutes", 60))
    due = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    if args.get("due_at"):
        due = datetime.fromisoformat(str(args["due_at"]))
    reminder = Reminder(title=str(args.get("title", "")).strip(), due_at=due,
                        recurrence=str(args.get("recurrence", "none")))  # type: ignore[arg-type]
    ctx.reminders.append(reminder)
    return reminder.to_dict()


def _memory_search(args: dict, ctx: ToolContext) -> list:
    return [m.to_dict() for m in ctx.memory.search(str(args.get("query", "")),
                                                   limit=int(args.get("limit", 5)))]


def _web_search_placeholder(args: dict, ctx: ToolContext) -> dict:
    """Honest offline placeholder — never fabricates search results."""
    return {
        "query": args.get("query", ""),
        "status": "offline",
        "results": [],
        "notice": ("Web search is not configured in this offline build. "
                   "Connect a search provider to enable live results."),
    }


def register_builtin_tools(registry: ToolRegistry) -> ToolRegistry:
    builtins = [
        Tool("calculator", "Evaluate an arithmetic expression safely.",
             PermissionLevel.READ, _calculator, {"expression": "string"}),
        Tool("note_create", "Create a note.", PermissionLevel.WRITE,
             _note_create, {"title": "string", "body": "string"}),
        Tool("note_list", "List notes.", PermissionLevel.READ, _note_list),
        Tool("task_create", "Create a task.", PermissionLevel.WRITE,
             _task_create, {"title": "string", "description": "string"}),
        Tool("task_list", "List tasks.", PermissionLevel.READ, _task_list,
             {"only_open": "boolean"}),
        Tool("reminder_create", "Create a reminder.", PermissionLevel.WRITE,
             _reminder_create, {"title": "string", "in_minutes": "number",
                                "recurrence": "string"}),
        Tool("memory_search", "Search long-term memory.", PermissionLevel.READ,
             _memory_search, {"query": "string", "limit": "number"}),
        Tool("web_search", "Search the web (requires a configured provider).",
             PermissionLevel.EXTERNAL, _web_search_placeholder, {"query": "string"}),
    ]
    for tool in builtins:
        if registry.get(tool.name) is None:
            registry.register(tool)
    return registry
