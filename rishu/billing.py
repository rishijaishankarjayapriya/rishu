"""Google Play Billing: server verification, RTDN and entitlements.

Zero-cost design: this runs on the owner's free backend next to the
connector service. No third-party billing SaaS, no paid dependency in the
core (stdlib only; RS256 service-account signing uses the optional
``cryptography`` package from the ``billing`` extra).

Trust model — never trust the client:
  * The Android app (Capacitor plugin ``RishuBilling``) only *starts* the
    Play purchase flow and forwards the purchase token here.
  * :class:`BillingService.verify_and_apply` re-checks the token with the
    Play Developer API (``purchases.subscriptionsv2.get``), derives the
    entitlement from Google's answer, acknowledges the purchase
    server-side (Play auto-refunds unacknowledged purchases after
    3 days), and only then unlocks Plus/Pro.
  * Real-time Developer Notifications (RTDN, Pub/Sub push) keep the
    entitlement in sync for renewals, grace, hold, cancel, revoke and
    expiry. Every RTDN triggers a fresh server verification.
  * Verified revenue is fed into the cost guard exactly once per Play
    order, so the owner's 10%-of-revenue spend cap rises only on real
    money (revenue Rs100 -> spend max Rs10; Rs0 before revenue).

Products (create exactly these in Play Console, see docs/SUBSCRIPTIONS.md):
  rishu_plus  base plans: monthly Rs299 / yearly Rs2,499
  rishu_pro   base plans: monthly Rs699 / yearly Rs5,999
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import threading
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Protocol

from .subscriptions import (
    BASE_PLAN_IDS,
    PLANS,
    PLAY_PRODUCTS,
    BillingPeriod,
    Plan,
    Subscription,
    SubscriptionManager,
    SubscriptionStatus,
    plan_for_product,
)

PACKAGE_NAME = "com.rishijaishankarjayapriya.rishu"
ANDROID_PUBLISHER_SCOPE = "https://www.googleapis.com/auth/androidpublisher"
_API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"


class BillingError(Exception):
    """Verification or configuration problem; entitlement unchanged."""


class BillingNotConfigured(BillingError):
    """Play service account / package not configured on this backend."""


# ---------------------------------------------------------------------------
# Catalogue
# ---------------------------------------------------------------------------

def product_catalogue() -> list[dict]:
    """Play products + base plans the app/paywall must mirror."""
    out = []
    for plan in (Plan.PLUS, Plan.PRO):
        spec = PLANS[plan]
        out.append({
            "product_id": PLAY_PRODUCTS[plan],
            "plan": plan.value,
            "name": f"Rishu {spec.name}",
            "base_plans": [
                {"base_plan_id": BASE_PLAN_IDS[period],
                 "period": period.value,
                 "price_inr": spec.price_inr(period)}
                for period in (BillingPeriod.MONTHLY, BillingPeriod.YEARLY)
            ],
        })
    return out


# ---------------------------------------------------------------------------
# Entitlement derived from a verified Play subscription
# ---------------------------------------------------------------------------

# subscriptionsv2 subscriptionState -> our lifecycle status.
_STATE_MAP = {
    "SUBSCRIPTION_STATE_ACTIVE": SubscriptionStatus.ACTIVE,
    "SUBSCRIPTION_STATE_IN_GRACE_PERIOD": SubscriptionStatus.GRACE,
    "SUBSCRIPTION_STATE_ON_HOLD": SubscriptionStatus.HOLD,
    "SUBSCRIPTION_STATE_PAUSED": SubscriptionStatus.HOLD,
    "SUBSCRIPTION_STATE_CANCELED": SubscriptionStatus.CANCELLED,
    "SUBSCRIPTION_STATE_EXPIRED": SubscriptionStatus.EXPIRED,
    "SUBSCRIPTION_STATE_PENDING_PURCHASE_CANCELED":
        SubscriptionStatus.EXPIRED,
}


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


@dataclass
class Entitlement:
    plan: Plan = Plan.FREE
    period: BillingPeriod = BillingPeriod.MONTHLY
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE
    product_id: str | None = None
    base_plan_id: str | None = None
    expiry_time: datetime | None = None
    auto_renew: bool = False
    acknowledged: bool = True
    latest_order_id: str | None = None
    source: str = "free"  # free | server_verified | rtdn_verified | revoked
    test_purchase: bool = False

    @property
    def effective_plan(self) -> Plan:
        sub = Subscription(plan=self.plan, period=self.period,
                           status=self.status,
                           current_period_end=self.expiry_time)
        return sub.effective_plan

    def to_dict(self) -> dict:
        return {
            "plan": self.plan.value,
            "effective_plan": self.effective_plan.value,
            "period": self.period.value,
            "status": self.status.value,
            "product_id": self.product_id,
            "base_plan_id": self.base_plan_id,
            "expiry_time": (self.expiry_time.isoformat()
                            if self.expiry_time else None),
            "auto_renew": self.auto_renew,
            "acknowledged": self.acknowledged,
            "source": self.source,
            "test_purchase": self.test_purchase,
        }


def parse_subscription_v2(payload: dict) -> Entitlement:
    """Pure mapping of a subscriptionsv2.get response to an entitlement.

    Raises BillingError for unknown products / malformed payloads so a
    forged or foreign token can never unlock a plan.
    """
    state = payload.get("subscriptionState", "")
    status = _STATE_MAP.get(state)
    if status is None:
        raise BillingError(f"unknown subscriptionState: {state!r}")
    items = payload.get("lineItems") or []
    if not items:
        raise BillingError("subscription has no line items")
    # Latest expiry wins if a plan change left two line items.
    item = max(items, key=lambda i: i.get("expiryTime", ""))
    product_id = item.get("productId", "")
    offer = item.get("offerDetails") or {}
    base_plan_id = offer.get("basePlanId", "")
    mapped = plan_for_product(product_id, base_plan_id)
    if mapped is None:
        raise BillingError(
            f"unknown Play product/base plan: {product_id}/{base_plan_id}")
    plan, period = mapped
    auto = item.get("autoRenewingPlan") or {}
    return Entitlement(
        plan=plan, period=period, status=status,
        product_id=product_id, base_plan_id=base_plan_id,
        expiry_time=_parse_time(item.get("expiryTime")),
        auto_renew=bool(auto.get("autoRenewEnabled")),
        acknowledged=payload.get("acknowledgementState")
        == "ACKNOWLEDGEMENT_STATE_ACKNOWLEDGED",
        latest_order_id=payload.get("latestOrderId"),
        source="server_verified",
        # Google sends testPurchase as an empty object for license tests.
        test_purchase="testPurchase" in payload,
    )


# ---------------------------------------------------------------------------
# Play Developer API client (injectable for tests)
# ---------------------------------------------------------------------------

class PlayVerifier(Protocol):
    def get_subscription(self, purchase_token: str) -> dict: ...
    def acknowledge(self, product_id: str, purchase_token: str) -> None: ...


HttpFn = Callable[[str, str, dict, bytes | None], tuple[int, dict]]


def _urllib_http(method: str, url: str, headers: dict,
                 body: bytes | None) -> tuple[int, dict]:
    req = urllib.request.Request(url, data=body, headers=headers,
                                 method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:  # pragma: no cover - network
        raw = exc.read()
        try:
            return exc.code, json.loads(raw) if raw else {}
        except ValueError:
            return exc.code, {}


class GooglePlayVerifier:
    """subscriptionsv2.get + acknowledge via the Play Developer API."""

    def __init__(self, package_name: str,
                 access_token: Callable[[], str],
                 http: HttpFn = _urllib_http):
        self.package_name = package_name
        self._access_token = access_token
        self._http = http

    def _call(self, method: str, path: str,
              body: dict | None = None) -> dict:
        url = f"{_API}/{urllib.parse.quote(self.package_name)}{path}"
        headers = {"Authorization": f"Bearer {self._access_token()}",
                   "Content-Type": "application/json"}
        status, data = self._http(
            method, url, headers,
            json.dumps(body).encode() if body is not None else None)
        if status >= 400:
            raise BillingError(
                f"Play Developer API {method} failed ({status}): "
                f"{str(data)[:200]}")
        return data

    def get_subscription(self, purchase_token: str) -> dict:
        token = urllib.parse.quote(purchase_token, safe="")
        return self._call(
            "GET", f"/purchases/subscriptionsv2/tokens/{token}")

    def acknowledge(self, product_id: str, purchase_token: str) -> None:
        token = urllib.parse.quote(purchase_token, safe="")
        product = urllib.parse.quote(product_id, safe="")
        self._call(
            "POST",
            f"/purchases/subscriptions/{product}/tokens/{token}"
            ":acknowledge", {})


class ServiceAccountTokenProvider:
    """OAuth2 access token from a Play service-account JSON key.

    Signing needs RS256; uses the optional ``cryptography`` package
    (``pip install "rishu[billing]"``, free). The key JSON itself is read
    from an env var / file on the owner's backend only — never shipped
    in the app, never committed.
    """

    def __init__(self, key_info: dict, http: HttpFn = _urllib_http):
        self._key = key_info
        self._http = http
        self._cached: tuple[str, float] | None = None

    @classmethod
    def from_env(cls, http: HttpFn = _urllib_http) -> "ServiceAccountTokenProvider":
        raw = os.environ.get("RISHU_PLAY_SERVICE_ACCOUNT_JSON", "")
        path = os.environ.get("RISHU_PLAY_SERVICE_ACCOUNT_FILE", "")
        if path:
            raw = Path(path).read_text(encoding="utf-8")
        if not raw:
            raise BillingNotConfigured(
                "Set RISHU_PLAY_SERVICE_ACCOUNT_JSON or "
                "RISHU_PLAY_SERVICE_ACCOUNT_FILE on the backend "
                "(see docs/SUBSCRIPTIONS.md).")
        return cls(json.loads(raw), http=http)

    def __call__(self) -> str:
        now = time.time()
        if self._cached and self._cached[1] > now + 60:
            return self._cached[0]
        assertion = self._signed_jwt(now)
        body = urllib.parse.urlencode({
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": assertion}).encode()
        status, data = self._http(
            "POST", "https://oauth2.googleapis.com/token",
            {"Content-Type": "application/x-www-form-urlencoded"}, body)
        if status >= 400 or "access_token" not in data:
            raise BillingError(f"service-account token exchange failed "
                               f"({status})")
        self._cached = (data["access_token"],
                        now + float(data.get("expires_in", 3600)))
        return self._cached[0]

    def _signed_jwt(self, now: float) -> str:
        try:
            from cryptography.hazmat.primitives import hashes, serialization
            from cryptography.hazmat.primitives.asymmetric import padding
        except ImportError as exc:
            raise BillingNotConfigured(
                'Install the free billing extra: pip install "rishu[billing]"'
            ) from exc
        def b64(obj: dict) -> str:
            return base64.urlsafe_b64encode(
                json.dumps(obj, separators=(",", ":")).encode()
            ).rstrip(b"=").decode()
        header = {"alg": "RS256", "typ": "JWT",
                  "kid": self._key.get("private_key_id", "")}
        claims = {"iss": self._key["client_email"],
                  "scope": ANDROID_PUBLISHER_SCOPE,
                  "aud": "https://oauth2.googleapis.com/token",
                  "iat": int(now), "exp": int(now) + 3600}
        signing_input = f"{b64(header)}.{b64(claims)}".encode()
        key = serialization.load_pem_private_key(
            self._key["private_key"].encode(), password=None)
        signature = key.sign(signing_input, padding.PKCS1v15(),
                             hashes.SHA256())
        return (signing_input.decode() + "." +
                base64.urlsafe_b64encode(signature).rstrip(b"=").decode())


def verifier_from_env() -> GooglePlayVerifier:
    package = os.environ.get("RISHU_PLAY_PACKAGE_NAME", PACKAGE_NAME)
    return GooglePlayVerifier(package, ServiceAccountTokenProvider.from_env())


# ---------------------------------------------------------------------------
# Billing service: entitlements, restore, RTDN, revenue -> cost guard
# ---------------------------------------------------------------------------

# RTDN subscriptionNotification.notificationType values.
RTDN_TYPES = {
    1: "recovered", 2: "renewed", 3: "canceled", 4: "purchased",
    5: "on_hold", 6: "in_grace_period", 7: "restarted",
    8: "price_change_confirmed", 9: "deferred", 10: "paused",
    11: "pause_schedule_changed", 12: "revoked", 13: "expired",
    20: "pending_purchase_canceled",
}


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@dataclass
class _Record:
    user_id: str
    purchase_token: str
    entitlement: Entitlement
    revenue_orders: set = field(default_factory=set)


class BillingService:
    """Server-side entitlement store + verification + RTDN handling.

    ``store_path`` (optional) persists records as JSON on the owner's
    backend (0600). Purchase tokens stay server-side and are never
    returned by any API. ``cost_guard`` (optional) receives verified
    revenue once per Play order.
    """

    def __init__(self, verifier: PlayVerifier | None = None,
                 store_path: str | Path | None = None,
                 cost_guard: Any = None):
        self._verifier = verifier
        self._store_path = Path(store_path) if store_path else None
        self._cost_guard = cost_guard
        self._records: dict[str, _Record] = {}       # user_id -> record
        self._by_token: dict[str, str] = {}          # token hash -> user
        self._seen_rtdn: set[str] = set()
        self._lock = threading.Lock()
        self._load()

    # -- configuration ---------------------------------------------------
    @property
    def configured(self) -> bool:
        return self._verifier is not None

    def _require(self) -> PlayVerifier:
        if self._verifier is None:
            raise BillingNotConfigured(
                "Play Billing verification is not configured on this "
                "backend yet (service account missing). Purchases stay "
                "unverified and no plan is unlocked server-side.")
        return self._verifier

    # -- persistence -------------------------------------------------------
    def _load(self) -> None:
        if not self._store_path or not self._store_path.exists():
            return
        try:
            data = json.loads(self._store_path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            return
        for user_id, rec in (data.get("records") or {}).items():
            ent = rec["entitlement"]
            entitlement = Entitlement(
                plan=Plan(ent["plan"]), period=BillingPeriod(ent["period"]),
                status=SubscriptionStatus(ent["status"]),
                product_id=ent.get("product_id"),
                base_plan_id=ent.get("base_plan_id"),
                expiry_time=_parse_time(ent.get("expiry_time")),
                auto_renew=bool(ent.get("auto_renew")),
                acknowledged=bool(ent.get("acknowledged", True)),
                latest_order_id=ent.get("latest_order_id"),
                source=ent.get("source", "server_verified"),
                test_purchase=bool(ent.get("test_purchase")))
            record = _Record(user_id, rec["purchase_token"], entitlement,
                             set(rec.get("revenue_orders") or []))
            self._records[user_id] = record
            self._by_token[_token_hash(record.purchase_token)] = user_id
        self._seen_rtdn = set(data.get("seen_rtdn") or [])

    def _save(self) -> None:
        if not self._store_path:
            return
        data = {"records": {}, "seen_rtdn": sorted(self._seen_rtdn)[-500:]}
        for user_id, rec in self._records.items():
            ent = rec.entitlement.to_dict()
            ent["latest_order_id"] = rec.entitlement.latest_order_id
            data["records"][user_id] = {
                "purchase_token": rec.purchase_token,
                "entitlement": ent,
                "revenue_orders": sorted(rec.revenue_orders)}
        self._store_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._store_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        os.chmod(tmp, 0o600)
        tmp.replace(self._store_path)

    # -- entitlement -------------------------------------------------------
    def entitlement(self, user_id: str) -> Entitlement:
        with self._lock:
            record = self._records.get(user_id)
            return record.entitlement if record else Entitlement()

    def subscription_manager(self, user_id: str,
                             usage: Any = None) -> SubscriptionManager:
        """Entitlement synced into quota/cost-guard enforcement."""
        ent = self.entitlement(user_id)
        return SubscriptionManager(
            Subscription(plan=ent.plan, period=ent.period,
                         status=ent.status,
                         current_period_end=ent.expiry_time,
                         auto_renew=ent.auto_renew), usage)

    # -- verify / restore ----------------------------------------------------
    def verify_and_apply(self, user_id: str, purchase_token: str,
                         source: str = "server_verified") -> Entitlement:
        """Verify a token with Google, acknowledge, unlock, record revenue."""
        if not purchase_token or len(purchase_token) > 4096:
            raise BillingError("purchase token missing or implausible")
        verifier = self._require()
        payload = verifier.get_subscription(purchase_token)
        entitlement = parse_subscription_v2(payload)
        entitlement.source = source
        if (not entitlement.acknowledged
                and entitlement.status in (SubscriptionStatus.ACTIVE,
                                           SubscriptionStatus.GRACE,
                                           SubscriptionStatus.CANCELLED)):
            # Acknowledge within 3 days or Play auto-refunds. Server-side
            # ack also covers purchases made while the app was closed.
            verifier.acknowledge(entitlement.product_id or "",
                                 purchase_token)
            entitlement.acknowledged = True
        with self._lock:
            previous = self._records.get(user_id)
            orders = previous.revenue_orders if previous else set()
            record = _Record(user_id, purchase_token, entitlement, orders)
            self._records[user_id] = record
            self._by_token[_token_hash(purchase_token)] = user_id
            self._record_revenue_locked(record)
            self._save()
        return entitlement

    def restore(self, user_id: str,
                purchase_tokens: list[str]) -> Entitlement:
        """Restore Purchases: verify every owned token, keep the best."""
        best: Entitlement | None = None
        errors = []
        for token in purchase_tokens[:10]:
            try:
                ent = self.verify_and_apply(user_id, token)
            except BillingError as exc:
                errors.append(str(exc))
                continue
            rank = (ent.effective_plan is not Plan.FREE,
                    ent.expiry_time or datetime.min.replace(
                        tzinfo=timezone.utc))
            if best is None or rank > (
                    best.effective_plan is not Plan.FREE,
                    best.expiry_time or datetime.min.replace(
                        tzinfo=timezone.utc)):
                best = ent
        if best is None:
            if errors and self.configured:
                raise BillingError("; ".join(errors))
            return self.entitlement(user_id)
        return best

    def _record_revenue_locked(self, record: _Record) -> None:
        """Feed verified revenue to the cost guard once per Play order.

        Amount is the catalogue INR price (Play order total may differ by
        region/tax; the guard only needs a conservative revenue signal,
        and test purchases never count as revenue).
        """
        ent = record.entitlement
        if (self._cost_guard is None or ent.test_purchase
                or not ent.latest_order_id
                or ent.latest_order_id in record.revenue_orders
                or ent.status not in (SubscriptionStatus.ACTIVE,
                                      SubscriptionStatus.GRACE,
                                      SubscriptionStatus.CANCELLED)):
            return
        record.revenue_orders.add(ent.latest_order_id)
        self._cost_guard.record_revenue(
            float(PLANS[ent.plan].price_inr(ent.period)))

    # -- RTDN ------------------------------------------------------------------
    def handle_rtdn(self, push_payload: dict) -> dict:
        """Handle one Pub/Sub push message (RTDN). Idempotent by messageId.

        Returns a small status dict; never raises for unknown/test
        notifications so Pub/Sub does not retry forever.
        """
        message = push_payload.get("message") or {}
        message_id = str(message.get("messageId") or
                         push_payload.get("messageId") or "")
        with self._lock:
            if message_id and message_id in self._seen_rtdn:
                return {"status": "duplicate", "message_id": message_id}
            if message_id:
                self._seen_rtdn.add(message_id)
        try:
            raw = base64.b64decode(message.get("data") or "")
            notification = json.loads(raw) if raw else {}
        except (ValueError, TypeError):
            return {"status": "ignored", "reason": "undecodable data"}
        if "testNotification" in notification:
            self._save()
            return {"status": "test_ok"}
        voided = notification.get("voidedPurchaseNotification")
        if voided:
            return self._handle_voided(voided)
        sub = notification.get("subscriptionNotification")
        if not sub:
            self._save()
            return {"status": "ignored", "reason": "unknown notification"}
        kind = RTDN_TYPES.get(int(sub.get("notificationType", 0)),
                              "unknown")
        token = sub.get("purchaseToken", "")
        with self._lock:
            user_id = self._by_token.get(_token_hash(token))
        if user_id is None:
            # Token we have never verified (e.g. bought before backend
            # existed). The app's next restore/verify will sync it.
            self._save()
            return {"status": "unknown_token", "type": kind}
        if kind == "revoked":
            return self._revoke(user_id, kind)
        entitlement = self.verify_and_apply(user_id, token,
                                            source="rtdn_verified")
        return {"status": "applied", "type": kind,
                "entitlement": entitlement.to_dict()}

    def _handle_voided(self, voided: dict) -> dict:
        token = voided.get("purchaseToken", "")
        with self._lock:
            user_id = self._by_token.get(_token_hash(token))
        if user_id is None:
            self._save()
            return {"status": "unknown_token", "type": "voided"}
        return self._revoke(user_id, "voided")

    def _revoke(self, user_id: str, kind: str) -> dict:
        with self._lock:
            record = self._records.get(user_id)
            if record:
                record.entitlement.status = SubscriptionStatus.EXPIRED
                record.entitlement.auto_renew = False
                record.entitlement.source = "revoked"
            self._save()
            ent = record.entitlement if record else Entitlement()
        return {"status": "applied", "type": kind,
                "entitlement": ent.to_dict()}


def billing_service_from_env(cost_guard: Any = None) -> BillingService:
    """Build from env; unconfigured backends stay honest (no unlock)."""
    store = os.environ.get("RISHU_BILLING_STORE",
                           str(Path.home() / ".rishu" / "billing.json"))
    try:
        verifier: PlayVerifier | None = verifier_from_env()
    except (BillingNotConfigured, ValueError, OSError, KeyError):
        verifier = None
    return BillingService(verifier, store_path=store, cost_guard=cost_guard)
