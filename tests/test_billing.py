"""Play Billing server verification, RTDN and entitlement tests.

All Google responses are mocked: no network, no real purchase, Rs0.
"""
import base64
import json
import pathlib
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from rishu.billing import (
    BillingError, BillingNotConfigured, BillingService, GooglePlayVerifier,
    parse_subscription_v2, product_catalogue)
from rishu.cost_guard import CostGuard
from rishu.subscriptions import Plan, SubscriptionStatus

ROOT = pathlib.Path(__file__).resolve().parent.parent
FUTURE = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()


def sub_payload(state="SUBSCRIPTION_STATE_ACTIVE", product="rishu_plus",
                base="monthly", ack="ACKNOWLEDGEMENT_STATE_PENDING",
                order="GPA.1234-5678", test=False):
    payload = {
        "subscriptionState": state,
        "acknowledgementState": ack,
        "latestOrderId": order,
        "lineItems": [{
            "productId": product,
            "expiryTime": FUTURE,
            "autoRenewingPlan": {"autoRenewEnabled": True},
            "offerDetails": {"basePlanId": base},
        }],
    }
    if test:
        payload["testPurchase"] = {}
    return payload


class FakeVerifier:
    def __init__(self, payload=None):
        self.payload = payload or sub_payload()
        self.acknowledged = []

    def get_subscription(self, purchase_token):
        if purchase_token == "bad-token":
            raise BillingError("Play Developer API failed (404)")
        return self.payload

    def acknowledge(self, product_id, purchase_token):
        self.acknowledged.append((product_id, purchase_token))


def rtdn(notification, message_id="msg-1"):
    data = base64.b64encode(json.dumps(notification).encode()).decode()
    return {"message": {"messageId": message_id, "data": data}}


class CatalogueTests(unittest.TestCase):
    def test_products_and_base_plans(self):
        cat = {p["product_id"]: p for p in product_catalogue()}
        self.assertEqual(set(cat), {"rishu_plus", "rishu_pro"})
        plus = {b["base_plan_id"]: b["price_inr"]
                for b in cat["rishu_plus"]["base_plans"]}
        self.assertEqual(plus, {"monthly": 299, "yearly": 2499})
        pro = {b["base_plan_id"]: b["price_inr"]
               for b in cat["rishu_pro"]["base_plans"]}
        self.assertEqual(pro, {"monthly": 699, "yearly": 5999})


class ParseTests(unittest.TestCase):
    def test_active_plus_monthly(self):
        ent = parse_subscription_v2(sub_payload())
        self.assertEqual(ent.effective_plan, Plan.PLUS)
        self.assertFalse(ent.acknowledged)
        self.assertTrue(ent.auto_renew)

    def test_grace_keeps_access_hold_and_expired_fall_back(self):
        grace = parse_subscription_v2(
            sub_payload(state="SUBSCRIPTION_STATE_IN_GRACE_PERIOD"))
        self.assertEqual(grace.effective_plan, Plan.PLUS)
        for state in ("SUBSCRIPTION_STATE_ON_HOLD",
                      "SUBSCRIPTION_STATE_EXPIRED"):
            ent = parse_subscription_v2(sub_payload(state=state))
            self.assertEqual(ent.effective_plan, Plan.FREE)

    def test_unknown_product_rejected(self):
        with self.assertRaises(BillingError):
            parse_subscription_v2(sub_payload(product="someone_elses"))
        with self.assertRaises(BillingError):
            parse_subscription_v2(sub_payload(base="weekly"))


class ServiceTests(unittest.TestCase):
    def test_verify_acknowledges_and_unlocks(self):
        verifier = FakeVerifier()
        service = BillingService(verifier)
        ent = service.verify_and_apply("u1", "token-1")
        self.assertEqual(ent.effective_plan, Plan.PLUS)
        self.assertTrue(ent.acknowledged)
        self.assertEqual(verifier.acknowledged, [("rishu_plus", "token-1")])
        manager = service.subscription_manager("u1")
        self.assertEqual(manager.spec.messages_per_month, 2000)

    def test_unconfigured_backend_never_unlocks(self):
        service = BillingService(None)
        self.assertFalse(service.configured)
        with self.assertRaises(BillingNotConfigured):
            service.verify_and_apply("u1", "token-1")
        self.assertEqual(service.entitlement("u1").effective_plan, Plan.FREE)

    def test_bad_token_rejected(self):
        service = BillingService(FakeVerifier())
        with self.assertRaises(BillingError):
            service.verify_and_apply("u1", "bad-token")

    def test_revenue_recorded_once_per_order_into_cost_guard(self):
        guard = CostGuard(daily_budget_inr=0, monthly_budget_inr=0,
                          trailing_revenue_inr=0)
        service = BillingService(FakeVerifier(), cost_guard=guard)
        service.verify_and_apply("u1", "token-1")
        service.verify_and_apply("u1", "token-1")  # same order again
        # Rs299 verified revenue -> 10% cap = Rs29.90, counted once.
        self.assertAlmostEqual(guard.revenue_cap_inr, 29.9)

    def test_test_purchase_is_not_revenue(self):
        guard = CostGuard(daily_budget_inr=0, monthly_budget_inr=0,
                          trailing_revenue_inr=0)
        service = BillingService(
            FakeVerifier(sub_payload(test=True)), cost_guard=guard)
        service.verify_and_apply("u1", "token-1")
        self.assertEqual(guard.revenue_cap_inr, 0)

    def test_restore_picks_best_entitlement(self):
        service = BillingService(FakeVerifier(
            sub_payload(product="rishu_pro", base="yearly",
                        ack="ACKNOWLEDGEMENT_STATE_ACKNOWLEDGED")))
        ent = service.restore("u1", ["token-1"])
        self.assertEqual(ent.effective_plan, Plan.PRO)

    def test_persistence_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "billing.json"
            BillingService(FakeVerifier(), store_path=path) \
                .verify_and_apply("u1", "token-1")
            reloaded = BillingService(FakeVerifier(), store_path=path)
            self.assertEqual(
                reloaded.entitlement("u1").effective_plan, Plan.PLUS)


class RtdnTests(unittest.TestCase):
    def setUp(self):
        self.verifier = FakeVerifier()
        self.service = BillingService(self.verifier)
        self.service.verify_and_apply("u1", "token-1")

    def test_renewed_reverifies_and_applies(self):
        self.verifier.payload = sub_payload(
            order="GPA.9999", ack="ACKNOWLEDGEMENT_STATE_ACKNOWLEDGED")
        result = self.service.handle_rtdn(rtdn({
            "subscriptionNotification": {
                "notificationType": 2, "purchaseToken": "token-1",
                "subscriptionId": "rishu_plus"}}))
        self.assertEqual(result["status"], "applied")
        self.assertEqual(result["type"], "renewed")
        self.assertEqual(result["entitlement"]["source"], "rtdn_verified")

    def test_duplicate_message_ignored(self):
        payload = rtdn({"testNotification": {"version": "1.0"}})
        self.assertEqual(self.service.handle_rtdn(payload)["status"],
                         "test_ok")
        self.assertEqual(self.service.handle_rtdn(payload)["status"],
                         "duplicate")

    def test_revoked_and_voided_drop_to_free(self):
        result = self.service.handle_rtdn(rtdn({
            "subscriptionNotification": {
                "notificationType": 12, "purchaseToken": "token-1"}}))
        self.assertEqual(result["entitlement"]["effective_plan"], "free")
        self.service.verify_and_apply("u1", "token-1")
        result = self.service.handle_rtdn(rtdn({
            "voidedPurchaseNotification": {"purchaseToken": "token-1"}},
            message_id="msg-2"))
        self.assertEqual(result["entitlement"]["effective_plan"], "free")

    def test_unknown_token_does_not_crash(self):
        result = self.service.handle_rtdn(rtdn({
            "subscriptionNotification": {
                "notificationType": 4, "purchaseToken": "never-seen"}}))
        self.assertEqual(result["status"], "unknown_token")


class GoogleClientTests(unittest.TestCase):
    def test_subscriptionsv2_and_acknowledge_urls(self):
        calls = []

        def http(method, url, headers, body):
            calls.append((method, url, headers.get("Authorization")))
            return 200, sub_payload()

        verifier = GooglePlayVerifier(
            "com.rishijaishankarjayapriya.rishu", lambda: "access-1",
            http=http)
        verifier.get_subscription("tok/en+special")
        verifier.acknowledge("rishu_plus", "tok/en+special")
        self.assertIn("/purchases/subscriptionsv2/tokens/tok%2Fen%2Bspecial",
                      calls[0][1])
        self.assertIn("/purchases/subscriptions/rishu_plus/tokens/"
                      "tok%2Fen%2Bspecial:acknowledge", calls[1][1])
        self.assertEqual(calls[0][2], "Bearer access-1")


class StaticWiringTests(unittest.TestCase):
    """Android plugin + web bridge exist; web has no fake purchase."""

    def test_android_billing_plugin(self):
        java = (ROOT / "android/app/src/main/java/com/"
                "rishijaishankarjayapriya/rishu/RishuBillingPlugin.java") \
            .read_text(encoding="utf-8")
        for needle in ("rishu_plus", "rishu_pro", "launchBillingFlow",
                       "queryPurchasesAsync", "acknowledgePurchase",
                       "queryProductDetailsAsync"):
            self.assertIn(needle, java)
        gradle = (ROOT / "android/app/build.gradle").read_text(
            encoding="utf-8")
        self.assertIn("com.android.billingclient:billing:9.2.1", gradle)
        main = (ROOT / "android/app/src/main/java/com/"
                "rishijaishankarjayapriya/rishu/MainActivity.java") \
            .read_text(encoding="utf-8")
        self.assertIn("registerPlugin(RishuBillingPlugin.class)", main)

    def test_web_preview_has_no_demo_upgrade(self):
        app = (ROOT / "web/app.js").read_text(encoding="utf-8")
        self.assertNotIn("Demo upgrade to", app)
        self.assertNotIn("demo active", app.lower())
        billing = (ROOT / "web/billing.js").read_text(encoding="utf-8")
        self.assertIn("rishu_plus", billing)
        self.assertIn("/billing/verify", billing)
        self.assertIn('"preview"', billing)
        index = (ROOT / "web/index.html").read_text(encoding="utf-8")
        self.assertIn("billing.js", index)


if __name__ == "__main__":
    unittest.main()
