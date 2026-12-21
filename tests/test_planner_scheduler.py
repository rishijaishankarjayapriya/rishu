import unittest
from datetime import datetime, timedelta, timezone

from rishu.models import Recurrence, Reminder, RiskLevel, TaskStatus
from rishu.planner import Planner, classify_risk
from rishu.scheduler import Scheduler, next_occurrence

NOW = datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc)  # a Monday


class TestPlanner(unittest.TestCase):
    def setUp(self):
        self.planner = Planner()

    def test_generic_plan_has_dependencies(self):
        plan = self.planner.plan("Organize my workspace")
        self.assertGreaterEqual(len(plan.steps), 4)
        self.assertEqual(plan.steps[0].depends_on, [])
        self.assertEqual(plan.steps[1].depends_on, [plan.steps[0].id])
        self.assertGreater(plan.total_estimated_minutes, 0)

    def test_template_selection(self):
        research = self.planner.plan("Research the best laptops")
        self.assertIn("Gather sources", [s.title for s in research.steps])
        build = self.planner.plan("Build a habit tracker app")
        self.assertTrue(any("Build the core" in s.title for s in build.steps))
        learn = self.planner.plan("Learn Spanish")
        self.assertTrue(any("practice" in s.title.lower() for s in learn.steps))

    def test_empty_objective_rejected(self):
        with self.assertRaises(ValueError):
            self.planner.plan("  ")

    def test_risk_classification(self):
        self.assertIs(classify_risk("delete the old records"), RiskLevel.CRITICAL)
        self.assertIs(classify_risk("send the email"), RiskLevel.HIGH)
        self.assertIs(classify_risk("create a draft"), RiskLevel.MEDIUM)
        self.assertIs(classify_risk("read the summary"), RiskLevel.LOW)

    def test_replan_inserts_recovery_and_rewires(self):
        plan = self.planner.plan("Build a tool")
        failed = plan.steps[2]
        dependent = plan.steps[3]
        self.planner.replan(plan, failed.id, "dependency missing")
        self.assertIs(failed.status, TaskStatus.BLOCKED)
        recovery = plan.steps[3]
        self.assertIn("Diagnose and retry", recovery.title)
        self.assertIn(recovery.id, dependent.depends_on)
        self.assertNotIn(failed.id, dependent.depends_on)

    def test_replan_unknown_step(self):
        plan = self.planner.plan("Anything")
        with self.assertRaises(ValueError):
            self.planner.replan(plan, "step_missing")

    def test_summarize(self):
        text = self.planner.summarize(self.planner.plan("Write an article"))
        self.assertIn("Plan for:", text)
        self.assertIn("steps", text)


class TestScheduler(unittest.TestCase):
    def setUp(self):
        self.scheduler = Scheduler()

    def test_due_and_upcoming(self):
        self.scheduler.add("past", NOW - timedelta(minutes=5))
        self.scheduler.add("soon", NOW + timedelta(minutes=30))
        self.scheduler.add("later", NOW + timedelta(days=3))
        self.assertEqual([r.title for r in self.scheduler.due(NOW)], ["past"])
        self.assertEqual(
            [r.title for r in self.scheduler.upcoming(timedelta(hours=1), NOW)],
            ["soon"])

    def test_snooze(self):
        reminder = self.scheduler.add("stretch", NOW - timedelta(minutes=1))
        self.scheduler.snooze(reminder.id, minutes=15, now=NOW)
        self.assertEqual(self.scheduler.due(NOW), [])
        self.assertEqual(len(self.scheduler.due(NOW + timedelta(minutes=16))), 1)

    def test_complete_one_shot_disables(self):
        reminder = self.scheduler.add("once", NOW)
        self.scheduler.complete(reminder.id, now=NOW)
        self.assertFalse(reminder.enabled)
        self.assertEqual(self.scheduler.due(NOW + timedelta(days=1)), [])

    def test_complete_daily_rolls_forward(self):
        reminder = self.scheduler.add("daily", NOW, Recurrence.DAILY)
        self.scheduler.complete(reminder.id, now=NOW)
        self.assertTrue(reminder.enabled)
        self.assertEqual(reminder.due_at, NOW + timedelta(days=1))

    def test_weekly_and_interval_recurrence(self):
        weekly = Reminder(title="w", due_at=NOW, recurrence=Recurrence.WEEKLY,
                          interval=2)
        self.assertEqual(next_occurrence(weekly, NOW), NOW + timedelta(weeks=2))

    def test_weekdays_skips_weekend(self):
        friday = datetime(2026, 12, 25, 9, 0, tzinfo=timezone.utc)  # Friday
        self.assertEqual(friday.weekday(), 4)
        reminder = Reminder(title="standup", due_at=friday,
                            recurrence=Recurrence.WEEKDAYS)
        nxt = next_occurrence(reminder, friday)
        self.assertEqual(nxt.weekday(), 0)  # Monday
        self.assertEqual(nxt.day, 28)

    def test_monthly_clamps_day(self):
        jan31 = datetime(2026, 1, 31, 9, 0, tzinfo=timezone.utc)
        reminder = Reminder(title="rent", due_at=jan31,
                            recurrence=Recurrence.MONTHLY)
        nxt = next_occurrence(reminder, jan31)
        self.assertEqual((nxt.month, nxt.day), (2, 28))

    def test_no_recurrence_no_next(self):
        reminder = Reminder(title="x", due_at=NOW)
        self.assertIsNone(next_occurrence(reminder, NOW))

    def test_proactive_triggers(self):
        self.scheduler.add("overdue thing", NOW - timedelta(minutes=20))
        self.scheduler.add("soon thing", NOW + timedelta(minutes=30))
        triggers = self.scheduler.proactive_triggers(NOW)
        types = {t["type"] for t in triggers}
        self.assertEqual(types, {"reminder_due", "reminder_soon"})
        due = next(t for t in triggers if t["type"] == "reminder_due")
        self.assertEqual(due["overdue_minutes"], 20)

    def test_remove_and_missing(self):
        reminder = self.scheduler.add("x", NOW)
        self.assertTrue(self.scheduler.remove(reminder.id))
        self.assertFalse(self.scheduler.remove(reminder.id))
        self.assertIsNone(self.scheduler.snooze("missing"))
        self.assertIsNone(self.scheduler.complete("missing"))


if __name__ == "__main__":
    unittest.main()
