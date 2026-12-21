"""Daily briefing generation from tasks, goals, memories and reminders."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .memory import MemoryStore
from .models import (Briefing, Goal, GoalStatus, MemoryScope, Task,
                     UserProfile)
from .scheduler import Scheduler


class BriefingGenerator:
    def generate(self, profile: UserProfile, tasks: list[Task],
                 goals: list[Goal], memory: MemoryStore,
                 scheduler: Scheduler,
                 now: datetime | None = None) -> Briefing:
        now = now or datetime.now(timezone.utc)
        hour = now.hour
        greeting = ("Good morning" if hour < 12 else
                    "Good afternoon" if hour < 17 else "Good evening")
        headline = f"{greeting}, {profile.name} — your Rishu briefing"

        open_tasks = [t for t in tasks if t.is_open]
        open_tasks.sort(key=lambda t: (-t.priority.weight,
                                       t.due_at or datetime.max.replace(
                                           tzinfo=timezone.utc)))
        priorities = []
        for task in open_tasks[:5]:
            label = task.title
            if task.due_at and task.due_at < now:
                label += " (overdue)"
            elif task.due_at and task.due_at <= now + timedelta(days=1):
                label += " (due soon)"
            priorities.append(f"[{task.priority.value}] {label}")

        due = scheduler.due(now)
        soon = scheduler.upcoming(timedelta(days=1), now)
        reminders_due = [f"{r.title} — due {r.effective_due:%Y-%m-%d %H:%M %Z}".strip()
                         for r in due]
        reminders_due += [f"{r.title} — coming up {r.effective_due:%H:%M %Z}".strip()
                          for r in soon[:3]]

        goal_updates = [
            f"{g.title}: {int(g.progress * 100)}% progress"
            + (f", target {g.target_date:%Y-%m-%d}" if g.target_date else "")
            for g in goals if g.status is GoalStatus.ACTIVE
        ][:5]

        # Briefings are personal context: PRIVATE memories stay out.
        highlights = [m.content for m in memory.most_important(
            limit=3, scopes=[MemoryScope.PERSONAL, MemoryScope.SHARED])]

        summary_parts = []
        summary_parts.append(
            f"You have {len(open_tasks)} open task(s)"
            + (f", {len(due)} reminder(s) due now" if due else "")
            + f", and {len(goal_updates)} active goal(s).")
        if not open_tasks and not due:
            summary_parts.append("The slate is clear — a good moment to plan "
                                 "something meaningful.")
        summary = " ".join(summary_parts)

        if priorities:
            focus = f"Start with: {open_tasks[0].title}."
        elif goal_updates:
            focus = f"Move one active goal forward: {goals[0].title}."
        else:
            focus = "Set one clear goal for today and I'll build the plan."

        return Briefing(headline=headline, summary=summary,
                        priorities=priorities, reminders_due=reminders_due,
                        goal_updates=goal_updates,
                        memory_highlights=highlights,
                        suggested_focus=focus, generated_at=now)
