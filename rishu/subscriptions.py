"""Subscription plans, entitlements and quota enforcement for Rishu.

Premium-agent style tiers (Free / Plus / Pro) with India-first INR pricing.
This module is the single source of truth for plan limits: the web paywall,
the API layer and the Play Billing product catalogue all mirror these values
(see docs/SUBSCRIPTIONS.md). No real payment happens here — purchase
verification (Google Play Billing) will call :meth:`SubscriptionManager.activate`
after server-side receipt validation.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

UNLIMITED = -1  # sentinel for "no hard cap" (fair-use applies, see docs)


class Plan(enum.Enum):
    FREE = "free"
    PLUS = "plus"
    PRO = "pro"


class BillingPeriod(enum.Enum):
    MONTHLY = "monthly"
    YEARLY = "yearly"


class SubscriptionStatus(enum.Enum):
    ACTIVE = "active"        # paid & current (or free tier)
    GRACE = "grace"          # payment failed, Play grace period — keep access
    HOLD = "hold"            # account hold — access paused, data retained
    CANCELLED = "cancelled"  # cancelled but paid period not yet over
    EXPIRED = "expired"      # period over — falls back to Free entitlements


class QuotaExceeded(Exception):
    """Raised when a usage counter would pass the plan limit."""

    def __init__(self, feature: str, limit: int, plan: Plan):
        self.feature, self.limit, self.plan = feature, limit, plan
        super().__init__(
            f"{feature} limit reached on {plan.value} plan ({limit}). "
            "Hard cap: no overage charge. Upgrade or wait for reset.")


class FeatureNotAvailable(Exception):
    """Raised when a feature is not included in the current plan."""


@dataclass(frozen=True)
class PlanSpec:
    plan: Plan
    name: str
    tagline: str
    price_inr_monthly: int
    price_inr_yearly: int
    messages_per_month: int
    memory_items: int
    voice_minutes_per_month: int
    proactive_tasks: int
    integrations: int
    priority: str               # "standard" | "priority" | "highest"
    advanced_models: bool
    early_access: bool
    support: str
    hard_cap: bool = True        # at the limit usage stops, never bills
    overage_allowed: bool = False  # no overage/auto-charge on any plan

    @property
    def yearly_per_month_inr(self) -> int:
        return round(self.price_inr_yearly / 12) if self.price_inr_yearly else 0

    @property
    def yearly_discount_percent(self) -> int:
        if not self.price_inr_monthly:
            return 0
        full = self.price_inr_monthly * 12
        return round((full - self.price_inr_yearly) / full * 100)

    def price_inr(self, period: BillingPeriod) -> int:
        return (self.price_inr_monthly if period is BillingPeriod.MONTHLY
                else self.price_inr_yearly)

    def limit(self, feature: str) -> int:
        return {
            "messages": self.messages_per_month,
            "memory": self.memory_items,
            "voice_minutes": self.voice_minutes_per_month,
            "proactive_tasks": self.proactive_tasks,
            "integrations": self.integrations,
        }[feature]


PLANS: dict[Plan, PlanSpec] = {
    Plan.FREE: PlanSpec(
        plan=Plan.FREE, name="Free", tagline="Meet Rishu",
        price_inr_monthly=0, price_inr_yearly=0,
        messages_per_month=30, memory_items=50,
        voice_minutes_per_month=10, proactive_tasks=1, integrations=0,
        priority="standard", advanced_models=False, early_access=False,
        support="community"),
    Plan.PLUS: PlanSpec(
        plan=Plan.PLUS, name="Plus", tagline="Your daily companion",
        price_inr_monthly=299, price_inr_yearly=2499,
        messages_per_month=2000, memory_items=5000,
        voice_minutes_per_month=600, proactive_tasks=25, integrations=10,
        priority="priority", advanced_models=True, early_access=False,
        support="email"),
    Plan.PRO: PlanSpec(
        plan=Plan.PRO, name="Pro", tagline="Full power, no ceilings",
        price_inr_monthly=699, price_inr_yearly=5999,
        messages_per_month=UNLIMITED, memory_items=UNLIMITED,
        voice_minutes_per_month=UNLIMITED, proactive_tasks=UNLIMITED,
        integrations=UNLIMITED,
        priority="highest", advanced_models=True, early_access=True,
        support="priority"),
}

# Google Play Billing catalogue (create exactly these in Play Console):
# one subscription product per plan, monthly/yearly base plans under it.
PLAY_PRODUCTS: dict[Plan, str] = {
    Plan.PLUS: "rishu_plus",
    Plan.PRO: "rishu_pro",
}
BASE_PLAN_IDS: dict[BillingPeriod, str] = {
    BillingPeriod.MONTHLY: "monthly",
    BillingPeriod.YEARLY: "yearly",
}
PLAY_PRODUCT_IDS: dict[tuple[Plan, BillingPeriod], tuple[str, str]] = {
    (plan, period): (PLAY_PRODUCTS[plan], BASE_PLAN_IDS[period])
    for plan in (Plan.PLUS, Plan.PRO)
    for period in (BillingPeriod.MONTHLY, BillingPeriod.YEARLY)
}


def plan_for_product(product_id: str,
                     base_plan_id: str) -> tuple[Plan, BillingPeriod] | None:
    """Map a Play productId + basePlanId back to (plan, period)."""
    for (plan, period), (pid, base) in PLAY_PRODUCT_IDS.items():
        if pid == product_id and base == base_plan_id:
            return plan, period
    return None


@dataclass
class Subscription:
    plan: Plan = Plan.FREE
    period: BillingPeriod = BillingPeriod.MONTHLY
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE
    current_period_end: datetime | None = None
    auto_renew: bool = False
    purchase_token: str | None = None  # Play purchase token, server-verified

    @property
    def effective_plan(self) -> Plan:
        """Plan whose entitlements apply right now.

        Grace and cancelled-but-not-ended keep paid access; hold/expired
        fall back to Free (data is retained, never deleted on downgrade).
        """
        if self.status in (SubscriptionStatus.HOLD,
                           SubscriptionStatus.EXPIRED):
            return Plan.FREE
        if (self.current_period_end is not None
                and self.status is not SubscriptionStatus.GRACE
                and datetime.now(timezone.utc) > self.current_period_end):
            return Plan.FREE
        return self.plan

    def is_paid(self) -> bool:
        return self.effective_plan is not Plan.FREE


@dataclass
class Usage:
    """Monthly usage counters; reset by the billing-cycle job."""
    messages: int = 0
    voice_minutes: int = 0
    period_start: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc))

    def reset(self, now: datetime | None = None) -> None:
        self.messages = 0
        self.voice_minutes = 0
        self.period_start = now or datetime.now(timezone.utc)


class SubscriptionManager:
    """Entitlement checks + lifecycle transitions for one user."""

    def __init__(self, subscription: Subscription | None = None,
                 usage: Usage | None = None):
        self.subscription = subscription or Subscription()
        self.usage = usage or Usage()

    # -- catalogue ------------------------------------------------------
    @staticmethod
    def catalogue() -> list[PlanSpec]:
        return [PLANS[p] for p in (Plan.FREE, Plan.PLUS, Plan.PRO)]

    @property
    def spec(self) -> PlanSpec:
        return PLANS[self.subscription.effective_plan]

    # -- entitlement enforcement ----------------------------------------
    def check(self, feature: str, current: int, amount: int = 1) -> None:
        """Raise QuotaExceeded if using `amount` more would pass the limit."""
        if amount < 0 or current < 0:
            raise ValueError("usage amounts must be non-negative")
        limit = self.spec.limit(feature)
        if limit != UNLIMITED and current + amount > limit:
            raise QuotaExceeded(feature, limit, self.spec.plan)

    def remaining(self, feature: str, current: int) -> int:
        limit = self.spec.limit(feature)
        return UNLIMITED if limit == UNLIMITED else max(0, limit - current)

    def consume_message(self) -> None:
        self.check("messages", self.usage.messages)
        self.usage.messages += 1

    def consume_voice_minutes(self, minutes: int) -> None:
        if minutes < 0:
            raise ValueError("minutes must be >= 0")
        self.check("voice_minutes", self.usage.voice_minutes, minutes)
        self.usage.voice_minutes += minutes

    def require_advanced_models(self) -> None:
        if not self.spec.advanced_models:
            raise FeatureNotAvailable(
                "Advanced models need Plus or Pro.")

    def require_early_access(self) -> None:
        if not self.spec.early_access:
            raise FeatureNotAvailable("Early access is a Pro feature.")

    # -- lifecycle (called after Play receipt verification) --------------
    def activate(self, plan: Plan, period: BillingPeriod,
                 purchase_token: str, now: datetime | None = None) -> None:
        if plan is Plan.FREE:
            raise ValueError("Free tier needs no purchase")
        now = now or datetime.now(timezone.utc)
        days = 30 if period is BillingPeriod.MONTHLY else 365
        self.subscription = Subscription(
            plan=plan, period=period, status=SubscriptionStatus.ACTIVE,
            current_period_end=now + timedelta(days=days),
            auto_renew=True, purchase_token=purchase_token)
        self.usage.reset(now)

    def restore(self, product_id: str, base_plan_id: str,
                purchase_token: str,
                now: datetime | None = None) -> Plan:
        """Restore Purchases: map Play product/base plan to entitlements.

        Only call this with a server-verified purchase (see
        rishu/billing.py); the mapping alone proves nothing.
        """
        mapped = plan_for_product(product_id, base_plan_id)
        if mapped is None:
            raise ValueError(
                f"Unknown product/base plan: {product_id}/{base_plan_id}")
        plan, period = mapped
        self.activate(plan, period, purchase_token, now)
        return plan

    def cancel(self) -> None:
        """Cancel auto-renew; access continues until period end."""
        if self.subscription.plan is not Plan.FREE:
            self.subscription.status = SubscriptionStatus.CANCELLED
            self.subscription.auto_renew = False

    def set_status(self, status: SubscriptionStatus) -> None:
        """Apply a Play RTDN state (grace / hold / expired …)."""
        self.subscription.status = status
        if status is SubscriptionStatus.EXPIRED:
            self.subscription.auto_renew = False

    def upgrade_quote_inr(self, target: Plan, period: BillingPeriod,
                          now: datetime | None = None) -> int:
        """Demo proration: unused value of current plan offsets the new one.

        Real proration is handled by Play Billing replacement modes; this
        mirrors the maths for UI display and tests.
        """
        now = now or datetime.now(timezone.utc)
        new_price = PLANS[target].price_inr(period)
        sub = self.subscription
        if sub.plan is Plan.FREE or not sub.current_period_end:
            return new_price
        total_days = 30 if sub.period is BillingPeriod.MONTHLY else 365
        remaining = max(0, (sub.current_period_end - now).days)
        credit = PLANS[sub.plan].price_inr(sub.period) * remaining // total_days
        return max(0, new_price - credit)
