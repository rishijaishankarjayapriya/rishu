"""No-surprise-bill: hard cap, budget kill-switch, rate limits, cache."""
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from rishu.cost_guard import MODEL_TIER, CostGuard
from rishu.subscriptions import PLANS, Plan, QuotaExceeded, SubscriptionManager

NOW = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)


class HardCapTests(unittest.TestCase):
    def test_free_hard_cap_no_overage(self):
        g = CostGuard(daily_budget_inr=1000, monthly_budget_inr=10000)
        d = g.authorize(Plan.FREE, "u1", used_this_month=30,
                        estimated_cost_inr=0.01, now=NOW)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "hard_cap")
        self.assertTrue(d.use_local_fallback)
        self.assertEqual(d.overage_charge_inr, 0)

    def test_all_plans_hard_cap_no_overage(self):
        for spec in PLANS.values():
            self.assertTrue(spec.hard_cap)
            self.assertFalse(spec.overage_allowed)

    def test_quota_message_says_no_overage(self):
        m = SubscriptionManager()
        for _ in range(30):
            m.consume_message()
        with self.assertRaises(QuotaExceeded) as ctx:
            m.consume_message()
        self.assertIn("no overage", str(ctx.exception).lower())


class BudgetKillSwitchTests(unittest.TestCase):
    def test_default_budget_zero_disables_paid_api(self):
        with patch.dict(os.environ, {}, clear=True):
            g = CostGuard()
        self.assertEqual(g.daily_budget_inr, 0)
        d = g.authorize(Plan.FREE, "u1", 0, 0.01, NOW)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "budget")
        self.assertFalse(g.budget_status(NOW)["paid_api_enabled"])
        self.assertFalse(g.budget_status(NOW)["overage_billing"])

    def test_budget_reservation_blocks_overshoot(self):
        g = CostGuard(daily_budget_inr=1.0, monthly_budget_inr=10.0)
        self.assertTrue(g.authorize(Plan.PLUS, "a", 0, 0.6, NOW).allowed)
        # Second concurrent call would overshoot the daily budget.
        d = g.authorize(Plan.PLUS, "b", 0, 0.6, NOW)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "budget")
        g.settle(0.6, 0.5)
        self.assertTrue(g.authorize(Plan.PLUS, "b", 0, 0.4, NOW).allowed)

    def test_monthly_budget_and_rollover(self):
        g = CostGuard(daily_budget_inr=100, monthly_budget_inr=1.0)
        self.assertTrue(g.authorize(Plan.PLUS, "a", 0, 0.9, NOW).allowed)
        g.settle(0.9, 0.9)
        self.assertFalse(g.authorize(Plan.PLUS, "a", 0, 0.2, NOW).allowed)
        nxt = NOW + timedelta(days=32)
        self.assertTrue(g.authorize(Plan.PLUS, "a", 0, 0.2, nxt).allowed)

    def test_release_frees_reservation(self):
        g = CostGuard(daily_budget_inr=1.0, monthly_budget_inr=1.0)
        self.assertTrue(g.authorize(Plan.PLUS, "a", 0, 1.0, NOW).allowed)
        g.release(1.0)
        self.assertTrue(g.authorize(Plan.PLUS, "a", 0, 1.0, NOW).allowed)


class RoutingRateCacheTests(unittest.TestCase):
    def test_free_cheapest_model_only(self):
        self.assertEqual(MODEL_TIER[Plan.FREE], "cheapest")
        g = CostGuard(daily_budget_inr=100, monthly_budget_inr=100)
        d = g.authorize(Plan.FREE, "u", 0, 0.01, NOW)
        self.assertEqual(d.model_tier, "cheapest")

    def test_free_rate_limit(self):
        g = CostGuard(daily_budget_inr=1000, monthly_budget_inr=1000)
        for i in range(5):
            self.assertTrue(
                g.authorize(Plan.FREE, "spam", i, 0.001, NOW).allowed)
        d = g.authorize(Plan.FREE, "spam", 5, 0.001, NOW)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "rate_limit")

    def test_cache_hit_is_free(self):
        g = CostGuard()
        self.assertIsNone(g.cache_get(Plan.FREE, "Plan my day"))
        g.cache_put(Plan.FREE, "Plan my day", "cached reply")
        self.assertEqual(g.cache_get(Plan.FREE, "  plan   my DAY "),
                         "cached reply")


if __name__ == "__main__":
    unittest.main()
