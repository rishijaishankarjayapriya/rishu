"""No-surprise-bill: hard cap, budget kill-switch, rate limits, cache."""
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from rishu.cost_guard import (COST_CAP_RATIO, MODEL_TIER,
                              PLAN_COST_CEILING_INR, CostGuard)
from rishu.subscriptions import PLANS, Plan, QuotaExceeded, SubscriptionManager

NOW = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)


class HardCapTests(unittest.TestCase):
    def test_free_hard_cap_no_overage(self):
        g = CostGuard(daily_budget_inr=1000, monthly_budget_inr=10000, trailing_revenue_inr=100000)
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
        self.assertEqual(g.revenue_cap_inr, 0)
        d = g.authorize(Plan.FREE, "u1", 0, 0.01, NOW)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "revenue_cap")
        self.assertFalse(g.budget_status(NOW)["paid_api_enabled"])
        self.assertFalse(g.budget_status(NOW)["overage_billing"])

    def test_budget_reservation_blocks_overshoot(self):
        g = CostGuard(daily_budget_inr=1.0, monthly_budget_inr=10.0, trailing_revenue_inr=100000)
        self.assertTrue(g.authorize(Plan.PLUS, "a", 0, 0.6, NOW).allowed)
        # Second concurrent call would overshoot the daily budget.
        d = g.authorize(Plan.PLUS, "b", 0, 0.6, NOW)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "budget")
        g.settle(0.6, 0.5)
        self.assertTrue(g.authorize(Plan.PLUS, "b", 0, 0.4, NOW).allowed)

    def test_monthly_budget_and_rollover(self):
        g = CostGuard(daily_budget_inr=100, monthly_budget_inr=1.0, trailing_revenue_inr=100000)
        self.assertTrue(g.authorize(Plan.PLUS, "a", 0, 0.9, NOW).allowed)
        g.settle(0.9, 0.9)
        self.assertFalse(g.authorize(Plan.PLUS, "a", 0, 0.2, NOW).allowed)
        nxt = NOW + timedelta(days=32)
        self.assertTrue(g.authorize(Plan.PLUS, "a", 0, 0.2, nxt).allowed)

    def test_release_frees_reservation(self):
        g = CostGuard(daily_budget_inr=1.0, monthly_budget_inr=1.0, trailing_revenue_inr=100000)
        self.assertTrue(g.authorize(Plan.PLUS, "a", 0, 1.0, NOW).allowed)
        g.release(1.0)
        self.assertTrue(g.authorize(Plan.PLUS, "a", 0, 1.0, NOW).allowed)


class RoutingRateCacheTests(unittest.TestCase):
    def test_free_cheapest_model_only(self):
        self.assertEqual(MODEL_TIER[Plan.FREE], "cheapest")
        g = CostGuard(daily_budget_inr=100, monthly_budget_inr=100, trailing_revenue_inr=100000)
        d = g.authorize(Plan.FREE, "u", 0, 0.01, NOW)
        self.assertEqual(d.model_tier, "cheapest")

    def test_free_rate_limit(self):
        g = CostGuard(daily_budget_inr=1000, monthly_budget_inr=1000, trailing_revenue_inr=100000)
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


class RevenueCapTests(unittest.TestCase):
    """Owner rule: revenue Rs100 -> spend max Rs10 (10% cap)."""

    def test_hundred_revenue_ten_rupee_cap(self):
        g = CostGuard(trailing_revenue_inr=100)
        self.assertEqual(COST_CAP_RATIO, 0.10)
        self.assertEqual(g.revenue_cap_inr, 10.0)
        self.assertEqual(g.effective_monthly_budget_inr, 10.0)
        st = g.budget_status(NOW)
        self.assertEqual(st["monthly_budget_inr"], 10.0)
        self.assertTrue(st["paid_api_enabled"])

    def test_owner_budget_cannot_raise_above_revenue_cap(self):
        g = CostGuard(daily_budget_inr=100000, monthly_budget_inr=100000,
                      trailing_revenue_inr=100)
        self.assertEqual(g.effective_monthly_budget_inr, 10.0)
        self.assertLessEqual(g.effective_daily_budget_inr, 10.0 / 30 + 1e-9)

    def test_no_revenue_no_paid_call_even_with_owner_budget(self):
        g = CostGuard(daily_budget_inr=1000, monthly_budget_inr=1000,
                      trailing_revenue_inr=0)
        d = g.authorize(Plan.PLUS, "u", 0, 0.01, NOW)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "revenue_cap")
        self.assertTrue(d.use_local_fallback)

    def test_spend_stops_at_cap_and_alerts(self):
        g = CostGuard(trailing_revenue_inr=300)  # cap Rs30, daily Rs1
        self.assertTrue(g.authorize(Plan.PLUS, "a", 0, 0.9, NOW).allowed)
        g.settle(0.9, 0.9, "a")
        self.assertEqual(g.budget_status(NOW)["alert"], "ok")
        # Daily share exhausted -> paid calls stop, local fallback.
        d = g.authorize(Plan.PLUS, "b", 0, 0.2, NOW)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "revenue_cap")

    def test_warning_and_critical_alert_levels(self):
        g = CostGuard(trailing_revenue_inr=3000)  # cap Rs300
        self.assertTrue(g.record_external_cost(240, NOW))   # 80%
        self.assertEqual(g.budget_status(NOW)["alert"], "warning")
        self.assertTrue(g.record_external_cost(60, NOW))    # 100%
        self.assertEqual(g.budget_status(NOW)["alert"], "critical")
        # Hosting beyond the cap is refused, nothing recorded.
        self.assertFalse(g.record_external_cost(1, NOW))
        self.assertEqual(g.budget_status(NOW)["monthly_spent_inr"], 300)

    def test_record_revenue_raises_cap(self):
        g = CostGuard(trailing_revenue_inr=0)
        self.assertFalse(g.authorize(Plan.PLUS, "u", 0, 0.01, NOW).allowed)
        self.assertEqual(g.record_revenue(1000), 100.0)
        self.assertTrue(g.authorize(Plan.PLUS, "u", 0, 0.01, NOW).allowed)

    def test_per_plan_cost_ceiling(self):
        self.assertEqual(PLAN_COST_CEILING_INR[Plan.PLUS], 29.90)
        self.assertEqual(PLAN_COST_CEILING_INR[Plan.PRO], 69.90)
        self.assertEqual(PLAN_COST_CEILING_INR[Plan.FREE], 1.0)
        g = CostGuard(trailing_revenue_inr=100000)
        # One Plus user can never cost more than 10% of Rs299.
        self.assertTrue(g.authorize(Plan.PLUS, "heavy", 0, 0.99, NOW).allowed)
        g.settle(0.99, 29.90, "heavy")
        d = g.authorize(Plan.PLUS, "heavy", 1, 0.01, NOW)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "plan_ceiling")
        # A different user is unaffected.
        self.assertTrue(g.authorize(Plan.PLUS, "other", 0, 0.01, NOW).allowed)

    def test_free_ceiling_tiny_and_cheapest(self):
        g = CostGuard(trailing_revenue_inr=100000)
        d = g.authorize(Plan.FREE, "f", 0, 1.01, NOW)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "plan_ceiling")
        d = g.authorize(Plan.FREE, "f", 0, 0.01, NOW)
        self.assertTrue(d.allowed)
        self.assertEqual(d.model_tier, "cheapest")
