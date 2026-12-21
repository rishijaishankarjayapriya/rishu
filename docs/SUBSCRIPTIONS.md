# Rishu Subscriptions — Plans, Pricing & Play Billing

Rishu uses premium-agent style tiers. **Single source of truth:**
[`rishu/subscriptions.py`](../rishu/subscriptions.py) — the paywall and the
Play Console catalogue mirror it exactly. Play Billing integration code is
built end to end (Android plugin + server verification + RTDN, see below);
it activates once the Play developer identity verification completes and
the products are created in Play Console. On web the paywall is an honest
preview — no purchase and no demo upgrade.

## Plans (India anchor + global purchasing-power pricing)

India: Plus Rs299 / Pro Rs699. Other countries are priced by
purchasing power (developed markets higher, e.g. US Plus USD 7.99/mo,
UK GBP 6.99, Gulf AED 29.99; neighbours lower, e.g. Pakistan
PKR 799, Bangladesh BDT 399) — full table and Play Console regional
price guidance in [GLOBAL_PRICING.md](GLOBAL_PRICING.md), code in
`rishu/pricing.py`. Play may round/add tax/re-convert; the localized
price Play returns is always what the user sees and pays.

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
payment goes through Google Play Billing, which supports UPI and other
Play payment methods in India. Until the Play products below are created
and activated, the Android purchase sheet simply has nothing to sell and
the web paywall stays preview-only — no payment is taken anywhere.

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

## Google Play Billing — built, activation pending identity approval

Code that already exists (all Rs0, no billing SaaS):

- **Android:** `RishuBillingPlugin.java` (Capacitor plugin, Play Billing
  Library 9.2.1) — product query with localized prices, purchase sheet,
  owned-purchase query (restore), on-device acknowledge fallback.
- **Web bridge:** `web/billing.js` — native purchase/restore flow;
  web/PWA is preview-only, never a fake success.
- **Server:** `rishu/billing.py` — `subscriptionsv2.get` verification,
  server-side acknowledgement (within Play's 3-day window), entitlement
  store, RTDN (Pub/Sub) handling for renew/cancel/grace/hold/revoke/
  expire/voided, restore, and verified-revenue feed into the cost guard
  (once per Play order; license-test purchases never count as revenue).
- **API:** `GET /billing/products`, `GET /billing/entitlement`,
  `POST /billing/verify`, `POST /billing/restore`, `POST /billing/rtdn`.

### Play Console product setup (after identity verification approves)

1. Play Console -> Monetize -> Products -> Subscriptions -> create:
   | Product ID | Base plan ID | Period | Price (IN) |
   | --- | --- | --- | --- |
   | `rishu_plus` | `monthly` | Monthly | Rs299 |
   | `rishu_plus` | `yearly` | Yearly | Rs2,499 |
   | `rishu_pro` | `monthly` | Monthly | Rs699 |
   | `rishu_pro` | `yearly` | Yearly | Rs5,999 |
   Then set per-region prices from docs/GLOBAL_PRICING.md (do not
   accept Play's auto-conversion of the INR price).
2. Offers: 7-day free trial on yearly base plans (one per user).
   Grace period 7-14 days on; account hold after grace.
3. Payments profile: add the owner's own bank account (name must match
   the payments profile) + tax info, or payouts stay held.
4. Service account for server verification: Google Cloud (free) ->
   enable Play Developer API -> service account + JSON key -> Play
   Console -> Users and permissions -> invite the service-account email
   with "View financial data" + "Manage orders and subscriptions".
   Put the key only in backend env (`RISHU_PLAY_SERVICE_ACCOUNT_FILE`),
   install the free extra `pip install "rishu[billing]"`.
5. RTDN: Play Console -> Monetize setup -> Real-time developer
   notifications -> Pub/Sub topic (free tier) -> push subscription to
   `https://<backend>/billing/rtdn?token=<RISHU_RTDN_SECRET>`.
   Send a test notification; the endpoint answers `test_ok`.
6. License testers: Play Console -> Settings -> License testing -> add
   tester emails; test purchase/restore/cancel/grace with test cards
   in the closed-testing track before production.
7. Only after products are active and a license-test purchase verifies
   end to end: update the Play listing/Data safety in-app-purchases
   declaration to match the shipped build.

### Lifecycle rules enforced in code

- **Grace:** entitlements stay paid (`GRACE`). **Hold/pause:** fall back
  to Free, data retained, fix-payment prompt. **Cancelled:** access to
  period end, then `EXPIRED` -> Free. **Revoked/voided:** immediate Free.
- **Restore Purchases:** owned subscriptions queried on launch + visible
  button; every token re-verified server-side before unlocking.
- **Upgrades/downgrades:** Play replacement modes
  (`WITH_TIME_PRORATION` up, `DEFERRED` down); `upgrade_quote_inr()`
  mirrors the maths for display.
- **Never trust the client:** a purchase token unlocks nothing until
  Google's `subscriptionsv2.get` confirms product, base plan and state.

## Paywall design rules

- Show price, period, and per-month equivalent for yearly plans; show the
  saving honestly (30% / 28%).
- "Cancel anytime in Google Play" + downgrade promise visible before purchase.
- No dark patterns: no fake countdowns, no pre-ticked trials, no hidden
  renewal price. Web preview labels itself preview; Android shows Play's
  own price/trial/renewal sheet.
