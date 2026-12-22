# Rishu — Automatic Payment Confirmation → Access (Plus / Pro)

Owner requirement (2026-12-22): Free stays limited; when a customer pays for
Plus/Pro, payment confirmation must be automatic, the access code must go
automatically to their registered email ID, and entering it must unlock
access immediately — even while the owner is asleep or at work. No manual
approval step. Zero cost: no Razorpay/Stripe/payment-gateway fees.

## Plans

| Plan | India price | Limit |
|---|---|---|
| Free | ₹0 | 30 messages/month hard cap (10/day), 50 memories, 10 voice min/month, 1 proactive task, no overage charge ever |
| Plus | ₹299/mo · ₹2,499/yr (Play) | 2,000 messages, 5,000 memories, 600 voice min, 25 proactive tasks, 10 integrations |
| Pro | ₹699/mo · ₹5,999/yr (Play) | Unlimited* (fair use), all integrations, highest priority |

Other countries: purchasing-power prices (see GLOBAL_PRICING.md); Play shows
the exact local price before payment. Web UPI is monthly only; yearly is
Android Play Billing.

## Web flow (live in `web/autopay.js`)

1. Customer signs up (local account: name + Indian mobile + email +
   password) or continues as guest; payment ties to the registered email.
2. Plans page → enters registered email, picks Plus/Pro → app creates an
   order ID and a unique-paise exact amount (Plus ₹299.xx / Pro ₹699.xx)
   and persists the order locally before payment (reload-safe, resumable,
   cancellable while unpaid).
3. Customer pays the exact amount by UPI to `9047070597@fam` (QR via
   api.qrserver.com, UPI-app intent link, or copy-UPI fallback).
4. Customer submits the 12-digit UTR → status becomes **Pending
   Verification**; access does **not** unlock on UTR alone. Duplicate
   UTRs are rejected on-device and deduped by the checker.
5. Customer taps **Email order record (required)** → a structured
   `PAYVERIFY` record (APP, ORDER_ID, ITEM, AMOUNT_PAISE, EMAIL, UTR) is
   emailed to the verification mailbox (`rishijayapriya@gmail.com`).
   WhatsApp record is an optional backup only.
6. The checker (about every 5 minutes) matches the FamApp payment alert
   (`no-reply@famapp.in`) on exact amountPaise + UTR, then emails a
   signed (ECDSA P-256) access code to the customer's registered email.
7. Customer pastes email + code in the app → signature, app, plan,
   expiry, order, amount and email/UTR hashes are verified in-browser →
   Plus/Pro unlocks for up to 30 days (never past the code's expiry).
   The pending order must exist in the same browser profile, so the code
   is entered on the device/browser used for checkout.

Honest labels in-app: pending verification is not access; screenshot
proof is not accepted; Free hard cap with no overage charge ever.

## Android flow

Subscriptions go through Google Play Billing (`rishu_plus` / `rishu_pro`,
monthly/yearly base plans; see `web/billing.js`). Purchase tokens are
verified on the owner's backend (`/billing/verify`) when one is set;
without a backend the purchase is acknowledged on-device and marked
verification-pending. A web UPI entitlement is never wiped by a Play
restore that finds no subscription.

## Activation / operations checklist

- [ ] Checker running: PAYVERIFY mailbox + FamApp alerts monitored ~5 min,
      UTR dedupe store, signing key held only by the checker
- [ ] Confirm the verification mailbox above is the one the checker reads
- [ ] Play Console subscription products + base plans + regional prices
- [ ] Bank account in owner's own name + tax in payments profile
- [ ] License-test purchase in closed testing, end-to-end auto-unlock verify
- [ ] Cost guard stays: spend ≤10% of revenue, ₹0 before revenue
