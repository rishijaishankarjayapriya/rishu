# Rishu Cost Guard — no surprise bill, ever

Owner rule: free-tier use must never create an unexpected charge for
the owner or the user. Enforced in code (`rishu/cost_guard.py`,
`rishu/subscriptions.py`, web `usageGate()`), not just promised.

## The four gates (checked BEFORE any paid API call)

1. **Per-user hard cap** — Free stops at 30 messages/month (Plus 2,000).
   At the cap the app shows upgrade / wait-for-reset. There is **no
   overage, no auto-charge, no pay-later** on any plan
   (`hard_cap=True`, `overage_allowed=False`).
2. **Global budget kill-switch** — daily + monthly API budgets in INR.
   Default is **₹0**: paid API calls are disabled and replies use the
   local/on-device fallback until the owner explicitly sets
   `RISHU_API_DAILY_BUDGET_INR` and `RISHU_API_MONTHLY_BUDGET_INR`.
   Estimated cost is reserved before each call and settled after, so
   concurrent calls cannot overshoot the budget.
3. **Abuse rate limits** — Free: 5/minute, 10/day (web demo mirrors
   10/day + cooldown). Plus/Pro get higher, still bounded, limits.
4. **Cheapest-first routing** — Free only ever reaches the cheapest
   model tier; identical prompts hit the response cache (₹0); any
   refusal degrades to the local reply instead of a paid call.

## Owner setup (when the real backend launches)

- Set both budget env vars to amounts you are comfortable losing
  entirely (e.g. daily ₹100, monthly ₹1,000 to start).
- Also set a hard spending cap in the model provider's own console —
  belt and braces, so even a bug cannot bill beyond it.
- Watch `CostGuard.budget_status()`; raise budgets only from real
  subscription revenue, never ahead of it.

## What users see

"Indha month free limit mudinjiduchu (30 messages). Overage charge
edhuvum illa… Plus-ku upgrade pannunga, illa reset varai wait pannunga."
