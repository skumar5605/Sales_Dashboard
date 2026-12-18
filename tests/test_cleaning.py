"""Unit tests for Day 3 Pandas data cleaning and star-schema exports."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.clean_data import (
    clean_joined_sales,
    normalize_text_series,
    parse_currency_series,
    parse_discount_series,
    parse_mixed_date_series,
)


class TestCleaningHelpers(unittest.TestCase):
    """Verify individual normalization helpers."""

    def test_parse_currency_series(self) -> None:
        raw = pd.Series(["$1,299.00", "USD 45.50", " 199.5 ", None])
        parsed = parse_currency_series(raw)
        self.assertAlmostEqual(float(parsed.iloc[0]), 1299.00)
        self.assertAlmostEqual(float(parsed.iloc[1]), 45.50)
        self.assertAlmostEqual(float(parsed.iloc[2]), 199.50)
        self.assertTrue(pd.isna(parsed.iloc[3]))

    def test_parse_discount_series(self) -> None:
        raw = pd.Series(["15%", "0.10", "0%", None])
        parsed = parse_discount_series(raw)
        self.assertAlmostEqual(float(parsed.iloc[0]), 0.15)
        self.assertAlmostEqual(float(parsed.iloc[1]), 0.10)
        self.assertAlmostEqual(float(parsed.iloc[2]), 0.00)
        self.assertTrue(pd.isna(parsed.iloc[3]))

    def test_normalize_text_series(self) -> None:
        raw = pd.Series(["  NORTH ", "south  ", "home   office"])
        norm = normalize_text_series(raw)
        self.assertEqual(list(norm), ["North", "South", "Home Office"])

    def test_parse_mixed_date_series(self) -> None:
        raw = pd.Series(["2025-03-14", "03/14/2025", "14-Mar-2025", "2025/03/14"])
        parsed = parse_mixed_date_series(raw)
        self.assertTrue((parsed == pd.Timestamp("2025-03-14")).all())


class TestCleanPipeline(unittest.TestCase):
    """Verify end-to-end Pandas cleaning outputs and data quality invariants."""

    def test_clean_joined_sales_outputs_and_invariants(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            cleaned_dir = tmp_path / "cleaned"
            report_md = tmp_path / "data_quality_report.md"

            audit = clean_joined_sales(cleaned_dir=cleaned_dir, report_md=report_md)

            self.assertEqual(audit["duplicate_transactions_removed"], 130)
            self.assertEqual(audit["cleaned_rows"], 5200)
            self.assertEqual(audit["unparsed_dates"], 0)
            self.assertTrue(report_md.exists())

            fact = pd.read_csv(cleaned_dir / "fact_sales.csv")
            dim_cust = pd.read_csv(cleaned_dir / "dim_customer.csv")
            dim_prod = pd.read_csv(cleaned_dir / "dim_product.csv")
            dim_date = pd.read_csv(cleaned_dir / "dim_date.csv")

            self.assertEqual(len(fact), 5200)
            self.assertEqual(fact["transaction_id"].nunique(), 5200)
            self.assertEqual(dim_cust["customer_id"].nunique(), len(dim_cust))
            self.assertEqual(dim_prod["product_id"].nunique(), len(dim_prod))
            self.assertEqual(int(fact.isna().sum().sum()), 0)
            self.assertEqual(int(dim_cust.isna().sum().sum()), 0)
            self.assertEqual(int(dim_prod.isna().sum().sum()), 0)
            self.assertTrue((fact["quantity"] >= 1).all())
            self.assertTrue((fact["revenue"] > 0).all())
            self.assertTrue((fact["shipping_days"] >= 0).all())
            self.assertTrue(set(fact["order_date"]).issubset(set(dim_date["date"])))


if __name__ == "__main__":
    unittest.main()
