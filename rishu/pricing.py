"""Global purchasing-power pricing tiers for Rishu subscriptions.

India stays the anchor (Plus Rs299 / Pro Rs699 per month). Developed
markets pay more, lower-income markets pay less, in local currency.
These are *target* prices to enter per-region in Play Console: Google
Play may round to its own price points, add tax, and re-convert with
exchange rates, so the exact price a user sees is always the localized
price Play returns at purchase time -- never a number hardcoded here.
See docs/GLOBAL_PRICING.md.
"""
from __future__ import annotations

from dataclasses import dataclass

from .subscriptions import BillingPeriod, Plan


@dataclass(frozen=True)
class CountryPrice:
    country_code: str          # ISO 3166-1 alpha-2
    country: str
    tier: str                  # purchasing-power tier label
    currency: str              # ISO 4217
    plus_monthly: float
    pro_monthly: float
    # India keeps its exact published yearly prices; elsewhere yearly is
    # derived (~30% saving) unless overridden here.
    plus_yearly: float | None = None
    pro_yearly: float | None = None

    def price(self, plan: Plan, period: BillingPeriod) -> float:
        if plan is Plan.FREE:
            return 0
        monthly = self.plus_monthly if plan is Plan.PLUS else self.pro_monthly
        if period is BillingPeriod.MONTHLY:
            return monthly
        override = self.plus_yearly if plan is Plan.PLUS else self.pro_yearly
        return override if override is not None else _yearly(monthly)


def _yearly(monthly: float) -> float:
    """Yearly target price: ~30% saving vs 12x monthly, charm-rounded."""
    raw = monthly * 8.4
    if raw >= 10000:
        return round(raw / 1000) * 1000 - 1000 if raw % 1000 else raw - 1000
    if raw >= 1000:
        return round(raw / 100) * 100 - 1
    if raw >= 100:
        return round(raw / 10) * 10 - 0.01
    return round(raw) - 0.01


def _c(code, country, tier, currency, plus, pro, **kw):
    return CountryPrice(code, country, tier, currency, plus, pro, **kw)


# fmt: off
COUNTRY_PRICES: tuple[CountryPrice, ...] = (
    # Anchor market
    _c("IN", "India", "India (anchor)", "INR", 299, 699,
       plus_yearly=2499, pro_yearly=5999),
    # South Asia neighbours -- lower purchasing power than India
    _c("PK", "Pakistan", "South Asia", "PKR", 799, 1849),
    _c("BD", "Bangladesh", "South Asia", "BDT", 399, 899),
    _c("NP", "Nepal", "South Asia", "NPR", 499, 1149),
    _c("LK", "Sri Lanka", "South Asia", "LKR", 1299, 2999),
    # South-East Asia
    _c("ID", "Indonesia", "SE Asia", "IDR", 49000, 109000),
    _c("PH", "Philippines", "SE Asia", "PHP", 199, 449),
    _c("VN", "Vietnam", "SE Asia", "VND", 79000, 179000),
    _c("TH", "Thailand", "SE Asia", "THB", 149, 349),
    _c("MY", "Malaysia", "SE Asia", "MYR", 19.90, 44.90),
    # Latin America
    _c("BR", "Brazil", "Latin America", "BRL", 24.90, 54.90),
    _c("MX", "Mexico", "Latin America", "MXN", 99, 219),
    _c("CO", "Colombia", "Latin America", "COP", 19900, 44900),
    _c("CL", "Chile", "Latin America", "CLP", 5990, 13490),
    _c("PE", "Peru", "Latin America", "PEN", 24.90, 54.90),
    _c("AR", "Argentina", "Latin America", "ARS", 4990, 10990),
    # Eastern Europe / Turkiye
    _c("PL", "Poland", "Eastern Europe", "PLN", 24.99, 54.99),
    _c("RO", "Romania", "Eastern Europe", "RON", 34.99, 79.99),
    _c("TR", "Turkiye", "Eastern Europe", "TRY", 149.99, 349.99),
    _c("UA", "Ukraine", "Eastern Europe", "UAH", 249, 549),
    _c("CZ", "Czechia", "Eastern Europe", "CZK", 169, 379),
    _c("HU", "Hungary", "Eastern Europe", "HUF", 2990, 6790),
    # Gulf -- high income, price near US level
    _c("AE", "UAE", "Gulf", "AED", 29.99, 69.99),
    _c("SA", "Saudi Arabia", "Gulf", "SAR", 29.99, 69.99),
    _c("QA", "Qatar", "Gulf", "QAR", 29.99, 69.99),
    _c("KW", "Kuwait", "Gulf", "KWD", 2.49, 5.49),
    _c("OM", "Oman", "Gulf", "OMR", 2.99, 6.99),
    _c("BH", "Bahrain", "Gulf", "BHD", 2.99, 6.99),
    # UK / EU
    _c("GB", "United Kingdom", "UK/EU", "GBP", 6.99, 15.99),
    _c("DE", "Germany (EU)", "UK/EU", "EUR", 7.99, 17.99),
    _c("FR", "France (EU)", "UK/EU", "EUR", 7.99, 17.99),
    _c("ES", "Spain (EU)", "UK/EU", "EUR", 7.99, 17.99),
    _c("IT", "Italy (EU)", "UK/EU", "EUR", 7.99, 17.99),
    _c("NL", "Netherlands (EU)", "UK/EU", "EUR", 7.99, 17.99),
    # North America
    _c("US", "United States", "US/Canada", "USD", 7.99, 17.99),
    _c("CA", "Canada", "US/Canada", "CAD", 10.99, 24.99),
    # Oceania
    _c("AU", "Australia", "Australia/NZ", "AUD", 11.99, 26.99),
    _c("NZ", "New Zealand", "Australia/NZ", "NZD", 12.99, 29.99),
    # Developed Asia
    _c("JP", "Japan", "Japan/Korea/Singapore", "JPY", 1100, 2500),
    _c("KR", "South Korea", "Japan/Korea/Singapore", "KRW", 10900, 24900),
    _c("SG", "Singapore", "Japan/Korea/Singapore", "SGD", 10.98, 24.98),
)
# fmt: on

_BY_CODE = {c.country_code: c for c in COUNTRY_PRICES}

# Markets not listed above: start from the US price and let Play convert,
# then review PPP manually before scaling ads there.
FALLBACK = _BY_CODE["US"]


def price_for_country(country_code: str) -> CountryPrice:
    """Target local pricing for an ISO country code (fallback: US tier)."""
    return _BY_CODE.get((country_code or "").upper(), FALLBACK)


def tiers() -> dict[str, list[CountryPrice]]:
    out: dict[str, list[CountryPrice]] = {}
    for c in COUNTRY_PRICES:
        out.setdefault(c.tier, []).append(c)
    return out
