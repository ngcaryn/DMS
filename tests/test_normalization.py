import unittest
from decimal import Decimal

from msrp_crawler.normalization import clean_price, normalize_trim_name


class NormalizationTests(unittest.TestCase):
    def test_clean_price_with_commas(self) -> None:
        self.assertEqual(clean_price("RM 129,900"), Decimal("129900"))

    def test_clean_price_with_decimal_comma(self) -> None:
        self.assertEqual(clean_price("EUR 47,5"), Decimal("47.5"))

    def test_normalize_trim(self) -> None:
        self.assertEqual(normalize_trim_name("1.5 TC-P"), "1.5 Turbo Premium")


if __name__ == "__main__":
    unittest.main()
