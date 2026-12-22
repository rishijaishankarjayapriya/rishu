# Rishu — Automatic Payment Confirmation → Access (Plus / Pro)

Owner requirement (2026-12-22): Free stays limited; when a customer pays for
Plus/Pro, payment confirmation must be automatic, the access code must go
automatically to their registered email ID / number, and entering it (or the
same device) must unlock access immediately — worldwide, even while the
owner is asleep or at work. No manual approval step.

## Plans

| Plan | India price | Limit |
|---|---|---|
| Free | ₹0 | 30 messages/month hard cap, 50 memories, 10 voice min, 1 proactive task, no overage charge ever |
| Plus | ₹299/mo · ₹2,499/yr | 2,000 messages, 5,000 memories, 600 voice min, 25 proactive tasks, 10 integrations |
| Pro | ₹699/mo · ₹5,999/yr | Unlimited* (fair use), all integrations, highest priority |

Other countries: purchasing-power prices (see GLOBAL_PRICING.md); Play shows
the exact local price before payment.

## Demo flow (live on web now)

Plans page → "Automatic payment confirmation → access":

1. Customer enters registered email, picks Plus/Pro + method
   (Play Billing UPI/GPay, Razorpay UPI/GPay/FamPay, Stripe worldwide cards).
2. Pay (demo) → payment confirmed → access code auto-generated, tied to the
   registered email (`RISHU-PLUS-XXXXXX-XXXXXX` / `RISHU-PRO-…`).
3. Code receipt options: email (mailto), WhatsApp, copy.
4. Plus/Pro auto-unlocks on this device for 30 days (demo entitlement);
   same email + code unlocks on any other device worldwide.
5. "Back to Free" resets. Free hard cap applies again immediately.

Honest label in-app: demo only, no real amount is cut on web.

## Real flow (activation)

### Android — Google Play Billing (primary)
1. Customer subscribes in-app (`rishu_plus` / `rishu_pro`, monthly/yearly).
2. App sends purchase token to backend `/billing/verify`; server verifies via
   `subscriptionsv2.get`, acknowledges within 3 days (code ready:
   `rishu/billing.py`, `web/billing.js`).
3. RTDN (Real-time Developer Notifications) webhook keeps entitlement in
   sync: renew / cancel / grace / hold / revoke / expire — automatic.
4. On verified activation, backend auto-sends confirmation email + WhatsApp
   with the access code to the registered email/number; app unlocks
   automatically. Refund/revoke → auto-deactivate.

### Web worldwide — Razorpay / Stripe (optional later)
1. Checkout (Razorpay: India UPI/GPay/FamPay; Stripe: worldwide cards).
2. Payment webhook signature-verified on backend → entitlement created →
   access code auto-emailed/WhatsApp'd → unlock. Failed/refunded payment →
   no access / auto-deactivate.

### Activation checklist (zero cost until revenue)
- [ ] Play Console subscription products + base plans + regional prices
- [ ] Bank account in owner's own name + tax in payments profile
- [ ] Free backend deploy + service account + RTDN Pub/Sub
- [ ] Transactional email (free tier) + WhatsApp Business API for code sends
- [ ] License-test purchase in closed testing, end-to-end auto-unlock verify
- [ ] Cost guard stays: spend ≤10% of revenue, ₹0 before revenue

Until activation, never claim real payment/auto-email is live; the web demo
is labelled demo everywhere it appears.
