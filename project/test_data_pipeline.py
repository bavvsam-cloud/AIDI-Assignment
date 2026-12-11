import unittest
from datetime import date
import sys
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_DIR))

from features import build_features
from pipeline import label_2025_rows


class DataPipelineTests(unittest.TestCase):
    def make_sales(self, sale_dates, sale_prices, zipcodes=None):
        if zipcodes is None:
            zipcodes = [11375] * len(sale_dates)
        return pd.DataFrame({
            "SALE DATE": pd.to_datetime(sale_dates),
            "SALE PRICE": sale_prices,
            "zipcode": zipcodes,
            "ADDRESS": ["Test Address"] * len(sale_dates),
            "BLOCK": [1] * len(sale_dates),
            "LOT": [1] * len(sale_dates),
        })

    def test_exactly_12_months_back_is_included(self):
        sale = self.make_sales(["2025-06-15"], [500000])
        historical = self.make_sales(
            pd.date_range("2024-06-15", periods=20, freq="14D").strftime("%Y-%m-%d").tolist(),
            [400000] * 20,
        )
        result = label_2025_rows(sale, historical)
        self.assertEqual(len(result), 1)
        self.assertEqual(result.iloc[0]["comparison_count"], 20)

    def test_day_before_sale_is_included(self):
        sale = self.make_sales(["2025-06-15"], [500000])
        sale["ADDRESS"] = ["Test Address"]
        sale["BLOCK"] = [1]
        sale["LOT"] = [1]
        historical = self.make_sales(
            ["2025-06-14"] * 20,
            [400000] * 20,
        )
        result = label_2025_rows(sale, historical)
        self.assertEqual(len(result), 1)

    def test_sale_day_is_excluded(self):
        sale = self.make_sales(["2025-06-15"], [500000])
        sale["ADDRESS"] = ["Test Address"]
        sale["BLOCK"] = [1]
        sale["LOT"] = [1]
        historical = self.make_sales(
            ["2025-06-15"] * 20,
            [400000] * 20,
        )
        result = label_2025_rows(sale, historical)
        self.assertEqual(len(result), 0)

    def test_fewer_than_20_comparisons_gives_no_label(self):
        sale = self.make_sales(["2025-06-15"], [500000])
        sale["ADDRESS"] = ["Test Address"]
        sale["BLOCK"] = [1]
        sale["LOT"] = [1]
        historical = self.make_sales(
            ["2025-05-01"] * 19,
            [400000] * 19,
        )
        result = label_2025_rows(sale, historical)
        self.assertEqual(len(result), 0)

    def test_equal_to_median_gets_label_zero(self):
        sale = self.make_sales(["2025-06-15"], [500000])
        sale["ADDRESS"] = ["Test Address"]
        sale["BLOCK"] = [1]
        sale["LOT"] = [1]
        historical = self.make_sales(
            ["2025-06-14"] * 20,
            [500000] * 20,
        )
        result = label_2025_rows(sale, historical)
        self.assertEqual(len(result), 1)
        self.assertEqual(int(result.iloc[0]["label"]), 0)

    def test_build_features_missing_placeholders(self):
        features = build_features(
            {
                "bldgarea": 0,
                "numfloors": 2,
                "bldgclass": "A1",
                "zipcode": 11375,
                "yearbuilt": 0,
            },
            date(2025, 6, 15),
        )
        self.assertIsNone(features["building_area"])
        self.assertIsNone(features["building_age"])

        features = build_features(
            {
                "bldgarea": 10001,
                "numfloors": 2,
                "bldgclass": "A1",
                "zipcode": 11375,
                "yearbuilt": 1950,
            },
            date(2025, 6, 15),
        )
        self.assertIsNone(features["building_area"])


if __name__ == "__main__":
    unittest.main()
