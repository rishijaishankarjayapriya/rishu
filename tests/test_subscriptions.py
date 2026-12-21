"""Subscription plans, pricing, entitlements and lifecycle tests."""
import unittest
from datetime import datetime, timedelta, timezone

from rishu.subscriptions import (
    PLANS, PLAY_PRODUCT_IDS, UNLIMITED, BillingPeriod, FeatureNotAvailable,
    Plan, QuotaExceeded, Subscription, SubscriptionManager,
    SubscriptionStatus)

NOW = datetime(2026, 12, 21, tzinfo=timezone.utc)


class PricingTests(unittest.TestCase):
    def test_india_pricing(self):
        self.assertEqual(PLANS[Plan.FREE].price_inr_monthly, 0)
        self.assertEqual(PLANS[Plan.PLUS].price_inr_monthly, 299)
        self.assertEqual(PLANS[Plan.PLUS].price_inr_yearly, 2499)
        self.assertEqual(PLANS[Plan.PRO].price_inr_monthly, 699)
        self.assertEqual(PLANS[Plan.PRO].price_inr_yearly, 5999)

    def test_yearly_discount_and_per_month(self):
        self.assertEqual(PLANS[Plan.PLUS].yearly_discount_percent, 30)
        self.assertEqual(PLANS[Plan.PRO].yearly_discount_percent, 28)
        self.assertEqual(PLANS[Plan.PLUS].yearly_per_month_inr, 208)
        self.assertEqual(PLANS[Plan.PRO].yearly_per_month_inr, 500)

    def test_limits_increase_with_tier(self):
        for f in ("messages", "memory", "voice_minutes",
                  "proactive_tasks", "integrations"):
            self.assertLess(PLANS[Plan.FREE].limit(f), PLANS[Plan.PLUS].limit(f))
        self.assertEqual(PLANS[Plan.PRO].limit("messages"), UNLIMITED)

    def test_play_product_ids_unique_and_named(self):
        ids = list(PLAY_PRODUCT_IDS.values())
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn(("rishu_plus", "monthly"), ids)
        self.assertIn(("rishu_pro", "yearly"), ids)


class EntitlementTests(unittest.TestCase):
    def test_free_tier_is_tight_india_first(self):
        free = PLANS[Plan.FREE]
        self.assertEqual(free.messages_per_month, 30)
        self.assertEqual(free.memory_items, 50)
        self.assertEqual(free.voice_minutes_per_month, 10)
        self.assertEqual(free.proactive_tasks, 1)
        self.assertEqual(free.integrations, 0)
        self.assertEqual(free.priority, "standard")

    def test_free_message_quota_enforced(self):
        m = SubscriptionManager()
        for _ in range(30):
            m.consume_message()
        with self.assertRaises(QuotaExceeded):
            m.consume_message()

    def test_plus_raises_quota(self):
        m = SubscriptionManager()
        m.activate(Plan.PLUS, BillingPeriod.MONTHLY, "tok", NOW)
        for _ in range(150):
            m.consume_message()
        self.assertEqual(m.remaining("messages", m.usage.messages), 1850)

    def test_pro_unlimited(self):
        m = SubscriptionManager()
        m.activate(Plan.PRO, BillingPeriod.YEARLY, "tok", NOW)
        for _ in range(500):
            m.consume_message()
        self.assertEqual(m.remaining("messages", 99999), UNLIMITED)
        m.check("memory", 10**6)  # no raise

    def test_voice_and_memory_limits(self):
        m = SubscriptionManager()
        m.consume_voice_minutes(10)
        with self.assertRaises(QuotaExceeded):
            m.consume_voice_minutes(1)
        with self.assertRaises(ValueError):
            m.consume_voice_minutes(-1)
        with self.assertRaises(QuotaExceeded):
            m.check("memory", 50)
        m.check("memory", 49)

    def test_feature_gates(self):
        m = SubscriptionManager()
        with self.assertRaises(FeatureNotAvailable):
            m.require_advanced_models()
        with self.assertRaises(FeatureNotAvailable):
            m.require_early_access()
        m.activate(Plan.PLUS, BillingPeriod.MONTHLY, "tok", NOW)
        m.require_advanced_models()
        with self.assertRaises(FeatureNotAvailable):
            m.require_early_access()


class LifecycleTests(unittest.TestCase):
    def test_activate_sets_period_and_resets_usage(self):
        m = SubscriptionManager()
        m.usage.messages = 90
        m.activate(Plan.PLUS, BillingPeriod.YEARLY, "tok", NOW)
        self.assertEqual(m.subscription.current_period_end,
                         NOW + timedelta(days=365))
        self.assertTrue(m.subscription.auto_renew)
        self.assertEqual(m.usage.messages, 0)
        self.assertTrue(m.subscription.is_paid())

    def test_free_cannot_be_purchased(self):
        with self.assertRaises(ValueError):
            SubscriptionManager().activate(
                Plan.FREE, BillingPeriod.MONTHLY, "tok", NOW)

    def test_cancel_keeps_access_until_period_end(self):
        m = SubscriptionManager()
        m.activate(Plan.PRO, BillingPeriod.MONTHLY, "tok", NOW)
        m.cancel()
        self.assertEqual(m.subscription.effective_plan, Plan.PRO)
        self.assertFalse(m.subscription.auto_renew)

    def test_grace_keeps_access_hold_and_expired_fall_back(self):
        m = SubscriptionManager()
        m.activate(Plan.PLUS, BillingPeriod.MONTHLY, "tok", NOW)
        m.set_status(SubscriptionStatus.GRACE)
        self.assertEqual(m.spec.plan, Plan.PLUS)
        m.set_status(SubscriptionStatus.HOLD)
        self.assertEqual(m.spec.plan, Plan.FREE)
        m.set_status(SubscriptionStatus.EXPIRED)
        self.assertEqual(m.spec.plan, Plan.FREE)
        self.assertFalse(m.subscription.is_paid())

    def test_restore_purchases(self):
        m = SubscriptionManager()
        plan = m.restore("rishu_pro", "yearly", "tok", NOW)
        self.assertEqual(plan, Plan.PRO)
        self.assertEqual(m.subscription.period, BillingPeriod.YEARLY)
        with self.assertRaises(ValueError):
            m.restore("unknown_product", "monthly", "tok", NOW)

    def test_upgrade_quote_proration(self):
        m = SubscriptionManager()
        self.assertEqual(
            m.upgrade_quote_inr(Plan.PLUS, BillingPeriod.MONTHLY, NOW), 299)
        m.activate(Plan.PLUS, BillingPeriod.MONTHLY, "tok", NOW)
        # Half the month left -> ~half of ₹299 credited against Pro ₹699.
        quote = m.upgrade_quote_inr(
            Plan.PRO, BillingPeriod.MONTHLY, NOW + timedelta(days=15))
        self.assertEqual(quote, 699 - 299 * 15 // 30)

    def test_catalogue_order(self):
        names = [s.name for s in SubscriptionManager.catalogue()]
        self.assertEqual(names, ["Free", "Plus", "Pro"])


if __name__ == "__main__":
    unittest.main()
