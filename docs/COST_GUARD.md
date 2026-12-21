# Rishu Cost Guard — revenue ₹100, selavu max ₹10

Owner rules, enforced in code (`rishu/cost_guard.py`,
`rishu/subscriptions.py`, web `usageGate()`), not just promised:

1. **No surprise bill** — free-tier use never charges owner or user.
2. **10% cost cap** — total API + hosting spend never exceeds **10% of
   trailing-30-day subscription revenue**. Revenue ₹100 → spend max
   ₹10. No revenue yet → cap **₹0**, paid API off, local fallback only.

## The gates (checked BEFORE any paid API call)

1. **Per-user hard cap** — Free stops at 30 messages/month (Plus 2,000).
   At the cap the app shows upgrade / wait-for-reset. There is **no
   overage, no auto-charge, no pay-later** on any plan
   (`hard_cap=True`, `overage_allowed=False`).
2. **Per-plan cost ceiling** — one user can never cost more than 10% of
   their plan price per month: Free ₹1 (cheapest model only), Plus
   ₹29.90 (10% of ₹299), Pro ₹69.90 (10% of ₹699).
3. **Revenue-linked budget kill-switch** — effective monthly budget =
   `min(owner monthly budget, 10% × trailing revenue)`; effective daily
   budget = `min(owner daily budget, revenue cap ÷ 30)`. Owner budgets
   (`RISHU_API_DAILY_BUDGET_INR`, `RISHU_API_MONTHLY_BUDGET_INR`) can
   only **lower** spend, never raise it above the 10% cap. Trailing
   revenue comes from verified Play Billing receipts
   (`record_revenue()` / `RISHU_TRAILING_30D_REVENUE_INR`, default ₹0).
   Estimated cost is reserved before each call and settled after, so
   concurrent calls cannot overshoot.
4. **Hosting counts too** — `record_external_cost()` books hosting and
   other external spend against the same 10% cap and refuses (returns
   `False`) anything that would exceed it: that spend must not be
   committed.
5. **Abuse rate limits** — Free: 5/minute, 10/day (web demo mirrors
   10/day + cooldown). Plus/Pro get higher, still bounded, limits.
6. **Cheapest-first routing** — Free only ever reaches the cheapest
   model tier; identical prompts hit the response cache (₹0); any
   refusal degrades to the local/on-device reply instead of a paid call.

## Alerts

`CostGuard.budget_status()` reports trailing revenue, the 10% cap,
spent/reserved, `cap_used_ratio`, and `alert`:

- `ok` — under 80% of cap
- `warning` — 80–100% of cap (watch spend, push subscriptions)
- `critical` — cap reached; paid calls stop automatically and replies
  fall back to local until revenue grows or the month rolls over

## Owner setup (when the real backend launches)

- Feed verified subscription revenue into the guard
  (`RISHU_TRAILING_30D_REVENUE_INR` / `record_revenue()`). Until then
  the cap stays ₹0 and nothing can be spent.
- Optionally set owner daily/monthly budgets **below** the cap for
  extra safety; they cannot raise spend above 10% of revenue.
- Also set a hard spending cap in the model provider's own console —
  belt and braces, so even a bug cannot bill beyond it.
- Profit rule: at least 90% of subscription revenue is never touched
  by API/hosting costs.

## What users see

"Indha month free limit mudinjiduchu (30 messages). Overage charge
edhuvum illa… Plus-ku upgrade pannunga, illa reset varai wait pannunga."
