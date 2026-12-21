# Rishu — How Subscription Money Reaches Rishi

**Status today: Play Billing code is built (Android plugin + server
verification + RTDN in `rishu/billing.py`); no real money can be collected
until activation below completes.** Developer account is created and the
US$25 fee paid; identity verification is in Google review. Real
subscription income starts only after ALL of these:
1. Identity verification approved + contact phone verified,
2. Payments profile created with bank account + tax information,
3. App published on Google Play (closed testing passed for a new personal
   account: 12 testers opted in for 14 continuous days),
4. Subscription products created and activated in Play Console,
5. Real users subscribe through Google Play Billing.

**Never put bank details, PAN, or tax IDs in chat, this repo, or the app.**
They are entered only inside Google Play Console / Google Payments Center.

## The money flow

```
User taps Subscribe in Rishu
  → Google Play Billing sheet (Google collects payment: UPI/card/etc.)
  → Google deducts its service fee + applicable taxes (e.g. GST handling)
  → Net amount accrues in your Google Payments profile balance
  → Monthly payout to YOUR bank account (see schedule below)
```

You never collect card/UPI details yourself; Google is the merchant of
record for Play Billing purchases.

## Subscription products to create in Play Console

Play Console → Monetize → Products → Subscriptions. One product per plan,
each with monthly + yearly **base plans** (auto-renewing), plus optional
introductory **offers** (free trial / intro price) per base plan.

| Product ID | Plan | Base plan ID | Period | Price (INR) | Offer (optional) |
| --- | --- | --- | --- | --- | --- |
| `rishu_plus` | Plus | `monthly` | 1 month | ₹299 | 7-day free trial |
| `rishu_plus` | Plus | `yearly` | 1 year | ₹2,499 | 7-day free trial |
| `rishu_pro` | Pro | `monthly` | 1 month | ₹699 | 7-day free trial |
| `rishu_pro` | Pro | `yearly` | 1 year | ₹5,999 | 7-day free trial |

Notes:
- Set prices per region; INR above is the India price, let Play convert
  for other countries or set them manually.
- Add grace period (recommended 7–30 days) + account hold in Play Console
  subscription settings so failed renewals don't instantly cancel users.
- Enable resubscribe, and upgrade/downgrade (Plus↔Pro) replacement modes.
- These product/base-plan IDs must match the app's billing code and
  `docs/SUBSCRIPTIONS.md` entitlements exactly.

## Payments profile, bank, tax (Rishi does this himself)

Play Console → Setup → Payments profile:
1. Create/link a Google Payments merchant profile (legal name must match
   the developer account identity and bank account holder name).
2. Add payout bank account (Indian bank, IFSC + account number) — entered
   only in Google Payments Center, verified by Google.
3. Complete tax information: Indian tax profile (PAN etc. as Google asks)
   and the US tax form Google requests for non-US developers (W-8BEN for
   an individual) so withholding is correct. Take a CA's advice for GST /
   income-tax treatment of app income; keep Play earnings reports.
4. Payouts are blocked until identity, bank and tax checks pass — do this
   during closed testing, not after launch.

## Google's service fee

- Auto-renewing subscriptions sold through Play Billing: **15%** service
  fee in India/rest-of-world schedule currently in effect (verify in Play
  Console at launch; Google has announced regional fee changes rolling
  out through 2026–2027, and India alternative-billing rules differ).
- Taxes: prices shown to Indian users are GST-inclusive as configured;
  Google handles/remits GST on Play purchases in India per its policies —
  confirm the exact treatment in the payments profile and with a CA.

## Payout schedule & threshold

- Earnings for a calendar month are paid out **around the 15th of the
  following month** (e.g. January earnings → ~15 Feb), then a few more
  business days for the bank to credit.
- Minimum payout threshold: **US$1** for local-currency (INR) payouts
  (US$100 only for USD wire transfers). Below threshold, balance rolls
  over to the next month.
- Earnings report appears in Play Console by ~5th of the following month.

## Revenue example (illustrative, before tax/GST adjustments)

100 Plus monthly subscribers at ₹299:
- Gross: 100 × ₹299 = **₹29,900/month**
- Google service fee 15%: −₹4,485
- **Net to payments profile: ≈ ₹25,415/month**, paid ~15th of next month.

10 Pro yearly subscribers at ₹5,999:
- Gross ₹59,990 → after 15% fee ≈ **₹50,992** in that month's payout cycle.

This is an example calculation only — actual income depends on real
subscribers, refunds, taxes and exchange rates. No income is guaranteed.

## Server verification, RTDN, refunds, cancellations

- **Never trust the client alone.** Verify every purchase token on a
  server with the Google Play Developer API
  (`purchases.subscriptionsv2.get`), acknowledge purchases within 3 days
  or Google auto-refunds them.
- **Real-time Developer Notifications (RTDN):** Pub/Sub topic → server
  webhook for renewals, cancellations, grace/hold, refunds, revocations;
  update entitlements from server state, not local flags.
- **Cancellations:** user cancels in Play Store; access continues until
  period end, then falls back to Free (data is never deleted).
- **Refunds:** users request via Google Play (48-hour window via Google,
  longer via developer discretion in Play Console order management);
  refunded/revoked subscriptions lose entitlement via RTDN. Refunds and
  chargebacks are deducted from the payout cycle.
- **Restore purchases:** query existing entitlements on sign-in/new device
  (already modelled in `rishu/subscriptions.py`).

## Launch order (money checklist)

1. Pay US$25, verify identity (Rishi).
2. Payments profile + bank + tax (Rishi, in Google only).
3. Upload signed AAB to closed testing; 12 testers / 14 days.
4. Create subscription products/base plans/offers above; test with license
   testers (test purchases are free, no real money).
5. Server verification + RTDN live before production.
6. Production release → real users subscribe → payout ~15th next month.
