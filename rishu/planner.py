"""Deterministic planner: decompose a goal/request into ordered steps.

No model call is needed — templates keyed by intent produce a sensible,
dependency-ordered plan with per-step risk classification. ``replan``
recovers from a failed step by inserting a diagnosis/retry step and
re-wiring dependents.
"""

from __future__ import annotations

import re

from .models import Plan, PlanStep, RiskLevel, TaskStatus

_RISK_KEYWORDS: list[tuple[RiskLevel, tuple[str, ...]]] = [
    (RiskLevel.CRITICAL, ("delete", "wipe", "drop table", "pay", "payment",
                          "transfer money", "send password")),
    (RiskLevel.HIGH, ("send", "email", "publish", "post publicly", "purchase",
                      "buy", "share externally", "deploy")),
    (RiskLevel.MEDIUM, ("create", "write", "update", "schedule", "book",
                        "modify", "upload")),
]

_TEMPLATES: list[tuple[tuple[str, ...], list[tuple[str, str, int]]]] = [
    (("research", "compare", "investigate", "find out"), [
        ("Clarify the question", "Pin down exactly what decision this research informs.", 15),
        ("Gather sources", "Collect primary sources and note their dates.", 45),
        ("Compare options", "Score options against the criteria that matter.", 30),
        ("Summarize findings", "Write a short summary with a recommendation.", 20),
        ("Decide next action", "Choose the next concrete step and schedule it.", 10),
    ]),
    (("build", "create", "develop", "make an app", "launch"), [
        ("Define scope", "Write the smallest version that is genuinely useful.", 30),
        ("Design the approach", "Sketch architecture, data and user flow.", 45),
        ("Build the core", "Implement the core path end to end.", 180),
        ("Test and fix", "Run tests, fix failures, check edge cases.", 60),
        ("Review before release", "Human review of anything external or destructive.", 20),
        ("Release and monitor", "Ship, then watch for issues in the first days.", 30),
    ]),
    (("learn", "study", "practice", "prepare for"), [
        ("Set a measurable target", "Define what 'learned' looks like and by when.", 15),
        ("Find quality material", "Pick one primary resource, not ten.", 20),
        ("Daily practice block", "Schedule short daily sessions over cramming.", 30),
        ("Build something small", "Apply it in a tiny project or exercise.", 60),
        ("Review and adjust", "Check progress weekly and fix weak spots.", 15),
    ]),
    (("write", "draft", "blog", "article", "essay"), [
        ("Outline", "List the main points in order.", 20),
        ("First draft", "Write without editing; completeness over polish.", 60),
        ("Edit for clarity", "Cut filler, check flow and facts.", 30),
        ("Final review", "Read aloud once before sharing.", 15),
    ]),
    (("trip", "travel", "visit", "vacation"), [
        ("Fix dates and budget", "Lock the window and a realistic budget.", 20),
        ("Research transport and stays", "Compare total prices, not headline prices.", 45),
        ("Draft an itinerary", "One anchor activity per day, leave slack.", 30),
        ("Book with approval", "Bookings are external actions — confirm before paying.", 20),
        ("Pack and prepare documents", "Checklist a day before departure.", 20),
    ]),
]

_GENERIC: list[tuple[str, str, int]] = [
    ("Clarify the outcome", "State what done looks like in one sentence.", 10),
    ("Gather what you need", "Collect information, tools and access required.", 20),
    ("Do the core work", "Focus on the single most valuable chunk first.", 60),
    ("Review the result", "Check quality and fix obvious gaps.", 20),
    ("Wrap up and note learnings", "Record what worked for next time.", 10),
]


def classify_risk(text: str) -> RiskLevel:
    lowered = text.lower()
    for level, keywords in _RISK_KEYWORDS:
        if any(re.search(rf"\b{re.escape(k)}\b", lowered) for k in keywords):
            return level
    return RiskLevel.LOW


class Planner:
    def plan(self, objective: str, context: str = "") -> Plan:
        if not objective.strip():
            raise ValueError("objective must be non-empty")
        lowered = objective.lower()
        template = _GENERIC
        for keywords, steps in _TEMPLATES:
            if any(k in lowered for k in keywords):
                template = steps
                break
        plan_steps: list[PlanStep] = []
        previous_id: str | None = None
        for title, description, minutes in template:
            step = PlanStep(
                title=f"{title}: {objective.strip()}" if title in
                      ("Do the core work", "Build the core") else title,
                description=description,
                depends_on=[previous_id] if previous_id else [],
                risk=classify_risk(f"{title} {description}"),
                estimated_minutes=minutes,
            )
            plan_steps.append(step)
            previous_id = step.id
        return Plan(objective=objective.strip(), steps=plan_steps,
                    notes=context.strip())

    def replan(self, plan: Plan, failed_step_id: str,
               failure_reason: str = "") -> Plan:
        """Insert a recovery step after a failure and re-wire dependents."""
        failed = next((s for s in plan.steps if s.id == failed_step_id), None)
        if failed is None:
            raise ValueError(f"unknown step: {failed_step_id}")
        failed.status = TaskStatus.BLOCKED
        recovery = PlanStep(
            title=f"Diagnose and retry: {failed.title}",
            description=(f"Previous attempt failed"
                         f"{f' ({failure_reason})' if failure_reason else ''}. "
                         "Identify the cause, adjust the approach, retry smaller."),
            depends_on=list(failed.depends_on),
            risk=failed.risk,
            estimated_minutes=max(15, failed.estimated_minutes // 2),
        )
        index = plan.steps.index(failed)
        plan.steps.insert(index + 1, recovery)
        for step in plan.steps:
            if failed.id in step.depends_on and step.id != recovery.id:
                step.depends_on = [recovery.id if d == failed.id else d
                                   for d in step.depends_on]
        return plan

    @staticmethod
    def summarize(plan: Plan) -> str:
        lines = [f"Plan for: {plan.objective}",
                 f"({len(plan.steps)} steps, ~{plan.total_estimated_minutes} min, "
                 f"highest risk: {plan.highest_risk.value})"]
        for i, step in enumerate(plan.steps, 1):
            flag = "" if step.risk is RiskLevel.LOW else f" [{step.risk.value} risk]"
            lines.append(f"  {i}. {step.title} (~{step.estimated_minutes} min){flag}")
        return "\n".join(lines)
