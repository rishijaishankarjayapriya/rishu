"""Global purchasing-power pricing tests."""
import unittest

from rishu.pricing import COUNTRY_PRICES, price_for_country, tiers
from rishu.subscriptions import BillingPeriod, Plan

class GlobalPricingTests(unittest.TestCase):


    def test_india_anchor_unchanged(self):
        india = price_for_country("IN")
        assert india.currency == "INR"
        assert india.price(Plan.PLUS, BillingPeriod.MONTHLY) == 299
        assert india.price(Plan.PLUS, BillingPeriod.YEARLY) == 2499
        assert india.price(Plan.PRO, BillingPeriod.MONTHLY) == 699
        assert india.price(Plan.PRO, BillingPeriod.YEARLY) == 5999
        assert india.price(Plan.FREE, BillingPeriod.MONTHLY) == 0


    def test_developed_markets_pay_more_than_india_in_usd_terms(self):
        # Rough USD equivalents must sit well above India's ~USD 3.50.
        assert price_for_country("US").plus_monthly == 7.99
        assert price_for_country("GB").plus_monthly == 6.99
        assert price_for_country("DE").plus_monthly == 7.99
        assert price_for_country("AE").plus_monthly == 29.99
        assert price_for_country("JP").plus_monthly == 1100
        assert price_for_country("SG").plus_monthly > 10


    def test_neighbours_pay_less(self):
        assert price_for_country("PK").plus_monthly == 799
        assert price_for_country("BD").plus_monthly == 399
        assert price_for_country("NP").plus_monthly == 499
        assert price_for_country("LK").plus_monthly == 1299


    def test_yearly_saving_and_pro_ratio_everywhere(self):
        for c in COUNTRY_PRICES:
            for plan in (Plan.PLUS, Plan.PRO):
                monthly = c.price(plan, BillingPeriod.MONTHLY)
                yearly = c.price(plan, BillingPeriod.YEARLY)
                saving = 1 - yearly / (monthly * 12)
                assert 0.20 <= saving <= 0.40, (c.country_code, plan, saving)
            assert 2.0 <= c.pro_monthly / c.plus_monthly <= 2.6, c.country_code


    def test_all_tiers_present_and_fallback(self):
        names = set(tiers())
        for expected in ("India (anchor)", "South Asia", "SE Asia",
                         "Latin America", "Eastern Europe", "Gulf", "UK/EU",
                         "US/Canada", "Australia/NZ", "Japan/Korea/Singapore"):
            assert expected in names
        assert price_for_country("ZZ").country_code == "US"
        assert price_for_country("").country_code == "US"
        assert price_for_country("in").country_code == "IN"
        codes = [c.country_code for c in COUNTRY_PRICES]
        assert len(codes) == len(set(codes))

if __name__ == "__main__":
    unittest.main()
