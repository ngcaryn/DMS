import json
import tempfile
import unittest
from pathlib import Path

from msrp_crawler.brand_country import TOP_30_PASSENGER_CAR_BRANDS, TOP_50_OPERATING_COUNTRIES
from msrp_crawler.sources import build_target_matrix


class MatrixTests(unittest.TestCase):
    def test_target_matrix_size(self) -> None:
        config = Path("config/sources.sample.json")
        targets = build_target_matrix(config)
        self.assertEqual(len(targets), len(TOP_30_PASSENGER_CAR_BRANDS) * len(TOP_50_OPERATING_COUNTRIES))

    def test_country_slugging(self) -> None:
        payload = {
            "brands": {
                "Toyota": {
                    "source_type": "oem",
                    "extraction_mode": "api",
                    "url_template": "https://x.example/{country}",
                }
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "sources.json"
            config.write_text(json.dumps(payload))
            targets = build_target_matrix(config)
            malaysia = [t for t in targets if t.country == "Malaysia"]
            self.assertEqual(malaysia[0].url, "https://x.example/malaysia")


if __name__ == "__main__":
    unittest.main()
