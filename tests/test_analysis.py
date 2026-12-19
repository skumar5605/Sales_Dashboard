"""Unit tests for Day 4 sales analytics, aggregations, and chart exports."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.analyze_sales import run_analysis


class TestSalesAnalysis(unittest.TestCase):
    """Verify EDA summary tables add up to cleaned dataset totals."""

    def test_run_analysis_exports_consistent_tables_and_charts(self) -> None:
        cleaned = pd.read_csv(Path("data/cleaned/sales_cleaned.csv"))
        expected_rev = round(float(cleaned["revenue"].sum()), 2)
        expected_profit = round(float(cleaned["profit"].sum()), 2)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            analytics_dir = tmp_path / "analytics"
            figures_dir = tmp_path / "figures"
            insights_md = tmp_path / "business_insights.md"

            summary = run_analysis(
                analytics_dir=analytics_dir,
                figures_dir=figures_dir,
                insights_md=insights_md,
            )

            self.assertEqual(summary["tables_exported"], 8)
            self.assertEqual(summary["charts_exported"], 4)
            self.assertAlmostEqual(summary["total_revenue"], expected_rev, places=2)
            self.assertAlmostEqual(summary["total_profit"], expected_profit, places=2)
            self.assertTrue(insights_md.exists())

            regional = pd.read_csv(analytics_dir / "regional_performance.csv")
            category = pd.read_csv(analytics_dir / "category_performance.csv")
            monthly = pd.read_csv(analytics_dir / "monthly_sales_trends.csv")
            products = pd.read_csv(analytics_dir / "top_products.csv")

            self.assertAlmostEqual(float(regional["revenue"].sum()), expected_rev, places=1)
            self.assertAlmostEqual(float(category["revenue"].sum()), expected_rev, places=1)
            self.assertAlmostEqual(float(monthly["revenue"].sum()), expected_rev, places=1)
            self.assertAlmostEqual(float(products["revenue"].sum()), expected_rev, places=1)
            self.assertAlmostEqual(float(regional["revenue_share_pct"].sum()), 100.0, places=1)

            for chart_name in (
                "monthly_revenue_trend.png",
                "regional_performance.png",
                "category_profit_margin.png",
                "top_products.png",
            ):
                chart_path = figures_dir / chart_name
                self.assertTrue(chart_path.exists())
                self.assertGreater(chart_path.stat().st_size, 1024)


if __name__ == "__main__":
    unittest.main()
