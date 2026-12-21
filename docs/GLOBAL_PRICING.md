# Rishu Global Pricing — purchasing-power tiers

Owner rule (2026-12-21): India Plus **Rs299/mo** stays; developed
countries pay more, lower-income countries pay less, by purchasing
power. Source of truth in code: [`rishu/pricing.py`](../rishu/pricing.py).

## How to read this table

These are **target prices to enter per-region in Play Console**, not a
guarantee of the exact shelf price. Google Play rounds to its own
price points, may add local tax/VAT on top or include it depending on
the market, and re-converts with exchange rates over time. The price a
user actually pays is always the **localized price Play returns** in
the purchase sheet (`ProductDetails` / `formattedPrice`) — the app
shows that, never a hardcoded conversion. Yearly = ~30% saving vs
12x monthly everywhere.

## Country pricing table (Plus / Pro, monthly / yearly)

| Country | Tier | Plus /mo | Plus /yr | Pro /mo | Pro /yr |
| --- | --- | --- | --- | --- | --- |
| India | India (anchor) | INR 299 | INR 2,499 | INR 699 | INR 5,999 |
| Pakistan | South Asia | PKR 799 | PKR 6,699 | PKR 1,849 | PKR 15,000 |
| Bangladesh | South Asia | BDT 399 | BDT 3,399 | BDT 899 | BDT 7,599 |
| Nepal | South Asia | NPR 499 | NPR 4,199 | NPR 1,149 | NPR 9,699 |
| Sri Lanka | South Asia | LKR 1,299 | LKR 10,000 | LKR 2,999 | LKR 24,000 |
| Indonesia | SE Asia | IDR 49,000 | IDR 411,000 | IDR 109,000 | IDR 915,000 |
| Philippines | SE Asia | PHP 199 | PHP 1,699 | PHP 449 | PHP 3,799 |
| Vietnam | SE Asia | VND 79,000 | VND 663,000 | VND 179,000 | VND 1,503,000 |
| Thailand | SE Asia | THB 149 | THB 1,299 | THB 349 | THB 2,899 |
| Malaysia | SE Asia | MYR 19.9 | MYR 169.99 | MYR 44.9 | MYR 379.99 |
| Brazil | Latin America | BRL 24.9 | BRL 209.99 | BRL 54.9 | BRL 459.99 |
| Mexico | Latin America | MXN 99 | MXN 829.99 | MXN 219 | MXN 1,799 |
| Colombia | Latin America | COP 19,900 | COP 166,000 | COP 44,900 | COP 376,000 |
| Chile | Latin America | CLP 5,990 | CLP 49,000 | CLP 13,490 | CLP 112,000 |
| Peru | Latin America | PEN 24.9 | PEN 209.99 | PEN 54.9 | PEN 459.99 |
| Argentina | Latin America | ARS 4,990 | ARS 41,000 | ARS 10,990 | ARS 91,000 |
| Poland | Eastern Europe | PLN 24.99 | PLN 209.99 | PLN 54.99 | PLN 459.99 |
| Romania | Eastern Europe | RON 34.99 | RON 289.99 | RON 79.99 | RON 669.99 |
| Turkiye | Eastern Europe | TRY 149.99 | TRY 1,299 | TRY 349.99 | TRY 2,899 |
| Ukraine | Eastern Europe | UAH 249 | UAH 2,099 | UAH 549 | UAH 4,599 |
| Czechia | Eastern Europe | CZK 169 | CZK 1,399 | CZK 379 | CZK 3,199 |
| Hungary | Eastern Europe | HUF 2,990 | HUF 24,000 | HUF 6,790 | HUF 56,000 |
| UAE | Gulf | AED 29.99 | AED 249.99 | AED 69.99 | AED 589.99 |
| Saudi Arabia | Gulf | SAR 29.99 | SAR 249.99 | SAR 69.99 | SAR 589.99 |
| Qatar | Gulf | QAR 29.99 | QAR 249.99 | QAR 69.99 | QAR 589.99 |
| Kuwait | Gulf | KWD 2.49 | KWD 20.99 | KWD 5.49 | KWD 45.99 |
| Oman | Gulf | OMR 2.99 | OMR 24.99 | OMR 6.99 | OMR 58.99 |
| Bahrain | Gulf | BHD 2.99 | BHD 24.99 | BHD 6.99 | BHD 58.99 |
| United Kingdom | UK/EU | GBP 6.99 | GBP 58.99 | GBP 15.99 | GBP 129.99 |
| Germany (EU) | UK/EU | EUR 7.99 | EUR 66.99 | EUR 17.99 | EUR 149.99 |
| France (EU) | UK/EU | EUR 7.99 | EUR 66.99 | EUR 17.99 | EUR 149.99 |
| Spain (EU) | UK/EU | EUR 7.99 | EUR 66.99 | EUR 17.99 | EUR 149.99 |
| Italy (EU) | UK/EU | EUR 7.99 | EUR 66.99 | EUR 17.99 | EUR 149.99 |
| Netherlands (EU) | UK/EU | EUR 7.99 | EUR 66.99 | EUR 17.99 | EUR 149.99 |
| United States | US/Canada | USD 7.99 | USD 66.99 | USD 17.99 | USD 149.99 |
| Canada | US/Canada | CAD 10.99 | CAD 91.99 | CAD 24.99 | CAD 209.99 |
| Australia | Australia/NZ | AUD 11.99 | AUD 99.99 | AUD 26.99 | AUD 229.99 |
| New Zealand | Australia/NZ | NZD 12.99 | NZD 109.99 | NZD 29.99 | NZD 249.99 |
| Japan | Japan/Korea/Singapore | JPY 1,100 | JPY 9,199 | JPY 2,500 | JPY 20,000 |
| South Korea | Japan/Korea/Singapore | KRW 10,900 | KRW 91,000 | KRW 24,900 | KRW 208,000 |
| Singapore | Japan/Korea/Singapore | SGD 10.98 | SGD 91.99 | SGD 24.98 | SGD 209.99 |

EU row uses EUR for eurozone markets (DE/FR/ES/IT/NL shown; apply the
same EUR price to other eurozone countries). Markets not listed:
start from the US tier (USD 7.99 / 17.99), let Play convert, then
review purchasing power manually before spending on growth there.
Argentina/Turkiye prices need frequent review (inflation/FX).

## Play Console setup guidance

1. Create products `rishu_plus` / `rishu_pro` with `monthly` / `yearly`
   base plans (see SUBSCRIPTIONS.md). Set India first: Rs299/Rs2,499
   and Rs699/Rs5,999.
2. For each base plan, open **regional prices** and enter the table
   above country by country instead of accepting Play's automatic
   conversion of the INR price (auto-conversion would price the US at
   ~USD 3.50 and leave money on the table; it would also overprice
   Pakistan/Bangladesh).
3. Keep "price includes tax" handling per Play's per-market default;
   verify a few markets (US, DE, AE, PK) in the price preview.
4. Re-check FX-sensitive markets quarterly; Play does not auto-update
   manually set regional prices when exchange rates move.
5. Existing subscribers keep their price until Play's price-change
   flow (with user consent where required) — never silently raise a
   renewing subscriber.

## Revenue note

Higher developed-market prices protect the 10% cost cap
(COST_GUARD.md): one US Plus subscriber (USD 7.99) funds roughly
2.3x the API budget of one India Plus subscriber, while the free
hard cap stays identical worldwide.
