# Rishu Subscriptions — Plans, Pricing & Play Billing

Rishu uses premium-agent style tiers. **Single source of truth:**
[`rishu/subscriptions.py`](../rishu/subscriptions.py) — the web paywall and the
Play Console catalogue mirror it exactly. No real payment happens in the
demo; the upgrade flow is simulated.

## Plans (INR, India-first pricing)

| | **Free** | **Plus** ⭐ | **Pro** |
| --- | --- | --- | --- |
| Monthly | ₹0 | **₹299/mo** | **₹699/mo** |
| Yearly | ₹0 | **₹2,499/yr** (₹208/mo, save 30%) | **₹5,999/yr** (₹500/mo, save 28%) |
| Messages / month | 30 | 2,000 | Unlimited* |
| Memory items | 50 | 5,000 | Unlimited |
| Voice minutes / month | 10 | 600 | Unlimited* |
| Proactive tasks | 1 | 25 | Unlimited |
| Integrations | 0 (previews only) | 10 | All |
| Models | Standard | Advanced | Advanced |
| Priority / speed | Standard speed | Priority | Highest |
| Early access | — | — | ✅ |
| Support | Community | Email | Priority |

\* Fair-use: generous soft ceilings protect against abuse; normal heavy use
never hits them. Limits are enforced in code by `SubscriptionManager`
(`consume_message`, `consume_voice_minutes`, `check`, feature gates) and
covered by `tests/test_subscriptions.py`.

Free is intentionally tight (30 messages, 50 memories, 10 voice
minutes, 1 proactive task, connector previews only, standard speed):
free use still costs real API money, so the free tier is a taste of
Rishu, not the full companion. Prices are India-first in INR (₹);
when subscriptions launch, payment goes through Google Play Billing,
which supports UPI and other Play payment methods in India. In this
version Plus/Pro are a preview only — nothing can be purchased and no
payment is taken.

**No-surprise-bill hard cap:** at 30 free messages/month chat stops
with an upgrade / wait-for-reset message. No overage, no auto-charge
to user or owner, ever. **10% cost cap:** total API + hosting spend
never exceeds 10% of trailing subscription revenue (revenue ₹100 →
spend max ₹10; before any revenue the cap is ₹0 = paid API off, local
fallback), with per-plan cost ceilings (Free ₹1, Plus ₹29.90, Pro
₹69.90 per user/month), abuse rate limits and cheapest-model/cache
routing enforced in `rishu/cost_guard.py` — see
[COST_GUARD.md](COST_GUARD.md). At least 90% of revenue stays profit
before tax/Google commission.

**Downgrade promise:** cancelling or expiring never deletes memory or data —
entitlements fall back to Free, everything stays readable/exportable.

## Google Play Billing setup (at launch)

Create these subscription products in Play Console (Monetize → Products →
Subscriptions), each with monthly/yearly base plans as named:

| Product ID | Plan | Period | Price (IN) |
| --- | --- | --- | --- |
| `rishu_plus_monthly` | Plus | Monthly | ₹299 |
| `rishu_plus_yearly` | Plus | Yearly | ₹2,499 |
| `rishu_pro_monthly` | Pro | Monthly | ₹699 |
| `rishu_pro_yearly` | Pro | Yearly | ₹5,999 |

- Set prices per-region from the INR base (Play auto-converts; review
  PPP-sensitive markets manually).
- **Free trial / intro offer (recommended):** 7-day free trial on yearly
  plans, one per user, via Play offers.
- **Grace period:** enable 7–14 days. During grace, entitlements stay paid
  (`SubscriptionStatus.GRACE`).
- **Account hold:** after grace, Play puts the subscription on hold —
  entitlements fall back to Free, data retained (`HOLD`), and the app shows
  a fix-payment prompt.
- **Restore Purchases:** query owned subscriptions on launch + a visible
  "Restore purchases" button (already in the paywall UI); map product ID →
  plan via `SubscriptionManager.restore()`.
- **Server verification:** never trust the client. Verify purchase tokens
  with the Play Developer API server-side, acknowledge within 3 days, and
  consume RTDN (Real-time Developer Notifications) to drive
  renew/cancel/grace/hold/expire transitions into `set_status()`.
- **Upgrades/downgrades:** use Play replacement modes
  (`WITH_TIME_PRORATION` for upgrades, `DEFERRED` for downgrades).
  `upgrade_quote_inr()` mirrors the proration maths for UI display.
- **Cancellation:** users cancel in Play; access continues to period end
  (`CANCELLED` status), then `EXPIRED` → Free.
- **Refunds/voided purchases:** RTDN voided-purchase notifications revoke
  entitlements immediately.

## Paywall design rules

- Show price, period, and per-month equivalent for yearly plans; show the
  saving honestly (30% / 28%).
- "Cancel anytime in Google Play" + downgrade promise visible before purchase.
- No dark patterns: no fake countdowns, no pre-ticked trials, no hidden
  renewal price. The demo labels itself a demo everywhere.
