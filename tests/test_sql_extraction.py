"""Unit tests for Day 2 SQL extraction and multi-table join integrity."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.sql_extractor import extract_joined_sales


class TestSqlExtraction(unittest.TestCase):
    """Verify SQL joins preserve all sales rows without dimension fan-out."""

    def test_sqlite_joined_extraction_preserves_sales_row_count(self) -> None:
        raw_sales = pd.read_csv(Path("data/raw/raw_sales.csv"))

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            out_csv = tmp_path / "joined_sales_raw.csv"
            audit_md = tmp_path / "sql_extraction_audit.md"

            joined_df, engine = extract_joined_sales(
                source="sqlite",
                output_csv=out_csv,
                audit_md=audit_md,
            )

            self.assertIn("SQLite", engine)
            self.assertTrue(out_csv.exists())
            self.assertTrue(audit_md.exists())
            self.assertEqual(len(joined_df), len(raw_sales))

            expected_cols = {
                "transaction_id",
                "order_id",
                "customer_id",
                "customer_name",
                "customer_segment",
                "customer_region",
                "product_id",
                "product_name",
                "category",
                "sub_category",
                "unit_cost_raw",
                "quantity",
                "sale_unit_price_raw",
                "discount_raw",
            }
            self.assertTrue(expected_cols.issubset(set(joined_df.columns)))
            self.assertEqual(int(joined_df["product_name"].isna().sum()), 0)
            self.assertEqual(int(joined_df["customer_name"].isna().sum()), 0)


if __name__ == "__main__":
    unittest.main()
