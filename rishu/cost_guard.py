"""No-surprise-bill cost guard for Rishu API/LLM calls.

Owner rule: free-tier use must never create an unexpected charge for the
owner or the user. Therefore every paid API call must pass ALL gates
*before* it is made:

1. Per-user hard cap (Free = 30 messages/month). At the cap the call is
   refused -- there is no overage, no auto-charge, no "pay later".
2. Global daily + monthly API budget kill-switch. Budgets default to
   INR 0 (paid API disabled, local fallback only) until the owner
   explicitly sets RISHU_API_DAILY_BUDGET_INR /
   RISHU_API_MONTHLY_BUDGET_INR. Estimated cost is reserved before the
   call and settled after, so concurrent calls cannot overshoot.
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


@dataclass(frozen=True)
class CostDecision:
    """Result of authorizing one potential paid API call."""

    allowed: bool
    reason: str                 # ok|hard_cap|budget|rate_limit|cache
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
    unset/invalid means 0, i.e. paid API calls are disabled and every
    request uses the local fallback. The owner must opt in to spend.
    """

    daily_budget_inr: float | None = None
    monthly_budget_inr: float | None = None
    _day: _Window = field(default_factory=_Window)
    _month: _Window = field(default_factory=_Window)
    _hits: dict[str, list[float]] = field(default_factory=dict)
    _cache: dict[str, str] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def __post_init__(self) -> None:
        if self.daily_budget_inr is None:
            self.daily_budget_inr = _env_budget("RISHU_API_DAILY_BUDGET_INR")
        if self.monthly_budget_inr is None:
            self.monthly_budget_inr = _env_budget(
                "RISHU_API_MONTHLY_BUDGET_INR")
        if self.daily_budget_inr < 0 or self.monthly_budget_inr < 0:
            raise ValueError("budgets must be >= 0")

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

            # 3) Global budget kill-switch (reserve before spending).
            self._roll(now)
            if (self._day.spent_inr + self._day.reserved_inr
                    + estimated_cost_inr > self.daily_budget_inr
                    or self._month.spent_inr + self._month.reserved_inr
                    + estimated_cost_inr > self.monthly_budget_inr):
                return CostDecision(False, "budget", "local", True)

            self._day.reserved_inr += estimated_cost_inr
            self._month.reserved_inr += estimated_cost_inr
            hits.append(ts)
            self._hits[user_id] = hits
        return CostDecision(True, "ok", tier, False)

    def settle(self, estimated_cost_inr: float,
               actual_cost_inr: float) -> None:
        """Settle a reservation with the real cost (never above budget
        by more than one call's estimate error; excess is clamped and
        further calls are refused by the kill-switch)."""
        with self._lock:
            for w in (self._day, self._month):
                w.reserved_inr = max(0.0, w.reserved_inr
                                     - estimated_cost_inr)
                w.spent_inr += max(0.0, actual_cost_inr)

    def release(self, estimated_cost_inr: float) -> None:
        """Release a reservation when the call never happened."""
        self.settle(estimated_cost_inr, 0.0)

    # -- status ---------------------------------------------------------------
    def budget_status(self, now: datetime | None = None) -> dict:
        now = now or datetime.now(timezone.utc)
        with self._lock:
            self._roll(now)
            return {
                "daily_budget_inr": self.daily_budget_inr,
                "daily_spent_inr": round(self._day.spent_inr, 4),
                "monthly_budget_inr": self.monthly_budget_inr,
                "monthly_spent_inr": round(self._month.spent_inr, 4),
                "paid_api_enabled": bool(self.daily_budget_inr
                                         and self.monthly_budget_inr),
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
