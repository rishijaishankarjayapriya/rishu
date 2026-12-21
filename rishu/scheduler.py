"""Reminders, recurrence and proactive triggers."""

from __future__ import annotations

import calendar
from datetime import datetime, timedelta, timezone

from .models import Recurrence, Reminder


def next_occurrence(reminder: Reminder, after: datetime) -> datetime | None:
    """Next due time strictly after ``after`` for a recurring reminder."""
    if reminder.recurrence is Recurrence.NONE:
        return None
    candidate = reminder.due_at
    # Advance until strictly after `after` (bounded to avoid infinite loops).
    for _ in range(10000):
        if candidate > after:
            return candidate
        candidate = _advance(candidate, reminder)
    return candidate


def _advance(moment: datetime, reminder: Reminder) -> datetime:
    interval = reminder.interval
    if reminder.recurrence is Recurrence.DAILY:
        return moment + timedelta(days=interval)
    if reminder.recurrence is Recurrence.WEEKLY:
        return moment + timedelta(weeks=interval)
    if reminder.recurrence is Recurrence.WEEKDAYS:
        nxt = moment + timedelta(days=1)
        while nxt.weekday() >= 5:  # Saturday / Sunday
            nxt += timedelta(days=1)
        return nxt
    if reminder.recurrence is Recurrence.MONTHLY:
        month = moment.month - 1 + interval
        year = moment.year + month // 12
        month = month % 12 + 1
        day = min(moment.day, calendar.monthrange(year, month)[1])
        return moment.replace(year=year, month=month, day=day)
    return moment


class Scheduler:
    def __init__(self, reminders: list[Reminder] | None = None) -> None:
        # Shares the orchestrator's list when one is passed in.
        self.reminders: list[Reminder] = reminders if reminders is not None else []

    def add(self, title: str, due_at: datetime,
            recurrence: Recurrence = Recurrence.NONE,
            interval: int = 1) -> Reminder:
        reminder = Reminder(title=title, due_at=due_at,
                            recurrence=recurrence, interval=interval)
        self.reminders.append(reminder)
        return reminder

    def get(self, reminder_id: str) -> Reminder | None:
        return next((r for r in self.reminders if r.id == reminder_id), None)

    def remove(self, reminder_id: str) -> bool:
        reminder = self.get(reminder_id)
        if reminder is None:
            return False
        self.reminders.remove(reminder)
        return True

    def due(self, now: datetime | None = None) -> list[Reminder]:
        now = now or datetime.now(timezone.utc)
        return sorted(
            (r for r in self.reminders if r.enabled and r.effective_due <= now),
            key=lambda r: r.effective_due)

    def upcoming(self, within: timedelta = timedelta(days=1),
                 now: datetime | None = None) -> list[Reminder]:
        now = now or datetime.now(timezone.utc)
        horizon = now + within
        return sorted(
            (r for r in self.reminders
             if r.enabled and now < r.effective_due <= horizon),
            key=lambda r: r.effective_due)

    def snooze(self, reminder_id: str, minutes: float = 15,
               now: datetime | None = None) -> Reminder | None:
        reminder = self.get(reminder_id)
        if reminder is None:
            return None
        base = now or datetime.now(timezone.utc)
        reminder.snoozed_until = base + timedelta(minutes=minutes)
        return reminder

    def complete(self, reminder_id: str,
                 now: datetime | None = None) -> Reminder | None:
        """Complete a reminder; recurring ones roll to their next occurrence."""
        reminder = self.get(reminder_id)
        if reminder is None:
            return None
        now = now or datetime.now(timezone.utc)
        reminder.last_fired_at = now
        reminder.snoozed_until = None
        nxt = next_occurrence(reminder, now)
        if nxt is None:
            reminder.enabled = False
        else:
            reminder.due_at = nxt
        return reminder

    def proactive_triggers(self, now: datetime | None = None) -> list[dict]:
        """Things Rishu should proactively surface right now."""
        now = now or datetime.now(timezone.utc)
        triggers: list[dict] = []
        for reminder in self.due(now):
            overdue = now - reminder.effective_due
            triggers.append({
                "type": "reminder_due",
                "reminder_id": reminder.id,
                "title": reminder.title,
                "overdue_minutes": int(overdue.total_seconds() // 60),
                "message": f"Reminder: {reminder.title}",
            })
        for reminder in self.upcoming(timedelta(hours=1), now):
            triggers.append({
                "type": "reminder_soon",
                "reminder_id": reminder.id,
                "title": reminder.title,
                "message": f"Coming up within the hour: {reminder.title}",
            })
        return triggers
