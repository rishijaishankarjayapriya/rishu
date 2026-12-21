"""No-surprise-bill cost guard for Rishu API/LLM calls.

Owner rule: free-tier use must never create an unexpected charge for the
owner or the user. Therefore every paid API call must pass ALL gates
*before* it is made:

1. Per-user hard cap (Free = 30 messages/month). At the cap the call is
   refused -- there is no overage, no auto-charge, no "pay later".
2. Revenue-linked budget kill-switch: effective monthly budget is
   min(owner budget, 10% of trailing-30-day subscription revenue);
   effective daily budget is min(owner daily budget, monthly cap / 30).
   Before any revenue the cap is INR 0 (paid API disabled, local
   fallback only). Owner budgets (RISHU_API_DAILY_BUDGET_INR /
   RISHU_API_MONTHLY_BUDGET_INR) can only lower the cap, never raise it
   above 10% of revenue. Hosting/external costs count against the same
   cap via record_external_cost(). Estimated cost is reserved before
   the call and settled after, so concurrent calls cannot overshoot.
   budget_status() raises alert="warning" at >=80% of cap and
   "critical" at >=100%, when paid calls stop.
3. Abuse rate limits (per-minute and per-day, tightest on Free).
4. Cheapest-model routing + response cache + local fallback: Free users
   only ever reach the cheapest model tier, cache hits cost nothing,
   and any refusal degrades to the on-device/local reply instead of a
   paid call.

This module is pure logic (no network, no keys) so it is unit-testable
offline; the future backend wraps every provider call with
:meth:`CostGuard.authorize` / :meth:`CostGuard.settle`.
"""
from __future__ import annotations

import hashlib
import os
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .subscriptions import PLANS, UNLIMITED, Plan

# Abuse limits per plan: (messages per minute, messages per day).
RATE_LIMITS: dict[Plan, tuple[int, int]] = {
    Plan.FREE: (5, 10),
    Plan.PLUS: (20, 300),
    Plan.PRO: (30, 1000),
}

# Model routing: Free never touches an expensive model.
MODEL_TIER: dict[Plan, str] = {
    Plan.FREE: "cheapest",
    Plan.PLUS: "standard",
    Plan.PRO: "advanced",
}

# Owner rule: spend <= 10% of trailing subscription revenue.
COST_CAP_RATIO = 0.10

# Per-user monthly paid-cost ceiling (INR). Plus/Pro ceilings are 10% of
# the plan's monthly price, so one subscriber can never cost more than
# 10% of what they pay. Free is a token cheapest-model allowance, still
# bounded by the global revenue cap (INR 0 before revenue).
PLAN_COST_CEILING_INR: dict[Plan, float] = {
    Plan.FREE: 1.0,
    Plan.PLUS: round(0.10 * PLANS[Plan.PLUS].price_inr_monthly, 2),
    Plan.PRO: round(0.10 * PLANS[Plan.PRO].price_inr_monthly, 2),
}


@dataclass(frozen=True)
class CostDecision:
    """Result of authorizing one potential paid API call."""

    allowed: bool
    reason: str  # ok|hard_cap|budget|revenue_cap|plan_ceiling|rate_limit|cache
    model_tier: str             # cheapest|standard|advanced|local
    use_local_fallback: bool    # True -> answer on-device, spend nothing
    overage_charge_inr: int = 0  # always 0: overage billing does not exist


@dataclass
class _Window:
    key: str = ""
    spent_inr: float = 0.0
    reserved_inr: float = 0.0


@dataclass
class CostGuard:
    """Global budget kill-switch + per-user hard caps + rate limits.

    Budgets are in INR. ``None`` reads the owner-set environment values;
    unset/invalid means no owner budget set. Either way the effective
    budget is capped at 10% of ``trailing_revenue_inr`` (trailing 30-day
    subscription revenue, env RISHU_TRAILING_30D_REVENUE_INR, default
    0), so paid calls stay disabled until real revenue exists.
    """

    daily_budget_inr: float | None = None
    monthly_budget_inr: float | None = None
    trailing_revenue_inr: float | None = None
    _day: _Window = field(default_factory=_Window)
    _month: _Window = field(default_factory=_Window)
    _hits: dict[str, list[float]] = field(default_factory=dict)
    _user_month: dict[str, tuple[str, float]] = field(default_factory=dict)
    _cache: dict[str, str] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def __post_init__(self) -> None:
        if self.daily_budget_inr is None:
            self.daily_budget_inr = _env_budget("RISHU_API_DAILY_BUDGET_INR")
        if self.monthly_budget_inr is None:
            self.monthly_budget_inr = _env_budget(
                "RISHU_API_MONTHLY_BUDGET_INR")
        if self.trailing_revenue_inr is None:
            self.trailing_revenue_inr = _env_budget(
                "RISHU_TRAILING_30D_REVENUE_INR")
        if min(self.daily_budget_inr, self.monthly_budget_inr,
               self.trailing_revenue_inr) < 0:
            raise ValueError("budgets and revenue must be >= 0")

    # -- revenue-linked cap -------------------------------------------------
    @property
    def revenue_cap_inr(self) -> float:
        """Max monthly API+hosting spend: 10% of trailing revenue."""
        return round(COST_CAP_RATIO * self.trailing_revenue_inr, 4)

    @property
    def effective_monthly_budget_inr(self) -> float:
        owner = self.monthly_budget_inr
        return self.revenue_cap_inr if not owner else min(
            owner, self.revenue_cap_inr)

    @property
    def effective_daily_budget_inr(self) -> float:
        daily_share = self.revenue_cap_inr / 30
        owner = self.daily_budget_inr
        return daily_share if not owner else min(owner, daily_share)

    def record_revenue(self, amount_inr: float) -> float:
        """Add verified subscription revenue; returns new 10% cap."""
        if amount_inr < 0:
            raise ValueError("revenue must be >= 0")
        with self._lock:
            self.trailing_revenue_inr += amount_inr
            return self.revenue_cap_inr

    def record_external_cost(self, amount_inr: float,
                             now: datetime | None = None) -> bool:
        """Count hosting/other spend against the same 10% cap.

        Returns False (and records nothing) if it would exceed the cap:
        the owner must not commit that spend.
        """
        if amount_inr < 0:
            raise ValueError("cost must be >= 0")
        now = now or datetime.now(timezone.utc)
        with self._lock:
            self._roll(now)
            if (self._month.spent_inr + self._month.reserved_inr
                    + amount_inr > self.effective_monthly_budget_inr):
                return False
            self._month.spent_inr += amount_inr
            self._day.spent_inr += amount_inr
            return True

    # -- cache (a hit is a free answer) -----------------------------------
    @staticmethod
    def cache_key(plan: Plan, prompt: str) -> str:
        norm = " ".join(prompt.lower().split())
        return hashlib.sha256(f"{plan.value}:{norm}".encode()).hexdigest()

    def cache_get(self, plan: Plan, prompt: str) -> str | None:
        return self._cache.get(self.cache_key(plan, prompt))

    def cache_put(self, plan: Plan, prompt: str, reply: str) -> None:
        if len(self._cache) >= 500:      # bounded memory
            self._cache.clear()
        self._cache[self.cache_key(plan, prompt)] = reply

    # -- authorization ------------------------------------------------------
    def authorize(self, plan: Plan, user_id: str, used_this_month: int,
                  estimated_cost_inr: float,
                  now: datetime | None = None) -> CostDecision:
        """Decide BEFORE any paid call. Refusal = local fallback, ₹0."""
        now = now or datetime.now(timezone.utc)
        tier = MODEL_TIER[plan]
        if estimated_cost_inr < 0:
            raise ValueError("estimated cost must be >= 0")

        # 1) Per-user hard cap: stop, never overage-charge.
        cap = PLANS[plan].messages_per_month
        if cap != UNLIMITED and used_this_month >= cap:
            return CostDecision(False, "hard_cap", "local", True)

        with self._lock:
            # 2) Abuse rate limits.
            per_min, per_day = RATE_LIMITS[plan]
            ts = now.timestamp()
            hits = [t for t in self._hits.get(user_id, [])
                    if ts - t < 86400]
            if (sum(1 for t in hits if ts - t < 60) >= per_min
                    or len(hits) >= per_day):
                self._hits[user_id] = hits
                return CostDecision(False, "rate_limit", "local", True)

            # 3) Per-plan per-user monthly cost ceiling.
            self._roll(now)
            month_key = now.strftime("%Y-%m")
            u_key, u_spent = self._user_month.get(user_id, (month_key, 0.0))
            if u_key != month_key:
                u_spent = 0.0
            if u_spent + estimated_cost_inr > PLAN_COST_CEILING_INR[plan]:
                return CostDecision(False, "plan_ceiling", "local", True)

            # 4) Revenue-linked budget kill-switch (reserve first).
            if (self._day.spent_inr + self._day.reserved_inr
                    + estimated_cost_inr
                    > self.effective_daily_budget_inr
                    or self._month.spent_inr + self._month.reserved_inr
                    + estimated_cost_inr
                    > self.effective_monthly_budget_inr):
                reason = ("revenue_cap" if self.revenue_cap_inr <= 0
                          or self.effective_monthly_budget_inr
                          >= self.revenue_cap_inr else "budget")
                return CostDecision(False, reason, "local", True)

            self._day.reserved_inr += estimated_cost_inr
            self._month.reserved_inr += estimated_cost_inr
            self._user_month[user_id] = (month_key,
                                         u_spent + estimated_cost_inr)
            hits.append(ts)
            self._hits[user_id] = hits
        return CostDecision(True, "ok", tier, False)

    def settle(self, estimated_cost_inr: float,
               actual_cost_inr: float,
               user_id: str | None = None) -> None:
        """Settle a reservation with the real cost (never above budget
        by more than one call's estimate error; excess is clamped and
        further calls are refused by the kill-switch)."""
        with self._lock:
            for w in (self._day, self._month):
                w.reserved_inr = max(0.0, w.reserved_inr
                                     - estimated_cost_inr)
                w.spent_inr += max(0.0, actual_cost_inr)
            if user_id is not None and user_id in self._user_month:
                key, spent = self._user_month[user_id]
                self._user_month[user_id] = (
                    key, max(0.0, spent - estimated_cost_inr
                             + max(0.0, actual_cost_inr)))

    def release(self, estimated_cost_inr: float,
                user_id: str | None = None) -> None:
        """Release a reservation when the call never happened."""
        self.settle(estimated_cost_inr, 0.0, user_id)

    # -- status ---------------------------------------------------------------
    def budget_status(self, now: datetime | None = None) -> dict:
        now = now or datetime.now(timezone.utc)
        with self._lock:
            self._roll(now)
            cap = self.effective_monthly_budget_inr
            used = self._month.spent_inr + self._month.reserved_inr
            ratio = (used / cap) if cap > 0 else (1.0 if used else 0.0)
            return {
                "trailing_revenue_inr": round(self.trailing_revenue_inr, 2),
                "cost_cap_ratio": COST_CAP_RATIO,
                "revenue_cap_inr": self.revenue_cap_inr,
                "daily_budget_inr": round(
                    self.effective_daily_budget_inr, 4),
                "daily_spent_inr": round(self._day.spent_inr, 4),
                "monthly_budget_inr": round(cap, 4),
                "monthly_spent_inr": round(self._month.spent_inr, 4),
                "cap_used_ratio": round(ratio, 4),
                "alert": ("critical" if ratio >= 1.0 else
                          "warning" if ratio >= 0.8 else "ok"),
                "paid_api_enabled": bool(cap > 0),
                "overage_billing": False,
            }

    def _roll(self, now: datetime) -> None:
        day_key, month_key = now.strftime("%Y-%m-%d"), now.strftime("%Y-%m")
        if self._day.key != day_key:
            self._day = _Window(day_key)
        if self._month.key != month_key:
            self._month = _Window(month_key)


def _env_budget(name: str) -> float:
    try:
        return max(0.0, float(os.environ.get(name, "0") or 0))
    except ValueError:
        return 0.0
