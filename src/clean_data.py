"""Clean and standardize joined SQL sales data into star-schema tables.

Handles:
- Deduplication by transaction_id
- Mixed date formats (YYYY-MM-DD, MM/DD/YYYY, DD-Mon-YYYY, YYYY/MM/DD)
- Inconsistent currency strings ($, USD, commas, whitespace) and % discounts
- Casing and whitespace normalization on categorical dimensions
- Negative quantities and missing values with documented imputation rules
- Derived financial metrics (gross_sales, discount_amount, revenue, cost, profit)
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INTERIM_CSV = PROJECT_ROOT / "data" / "interim" / "joined_sales_raw.csv"
CLEANED_DIR = PROJECT_ROOT / "data" / "cleaned"
QUALITY_REPORT_MD = PROJECT_ROOT / "docs" / "data_quality_report.md"


def parse_currency_series(series: pd.Series) -> pd.Series:
    """Parse messy currency strings (e.g., '$1,299.00', 'USD 45.00') to floats."""
    cleaned = (
        series.astype("string")
        .str.replace(r"(?i)usd", "", regex=True)
        .str.replace(r"[$,\s]", "", regex=True)
    )
    cleaned = cleaned.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA, "<NA>": pd.NA})
    return pd.to_numeric(cleaned, errors="coerce")


def parse_discount_series(series: pd.Series) -> pd.Series:
    """Parse discount values formatted as decimals ('0.10') or percentages ('10%')."""
    raw = series.astype("string").str.strip()
    is_pct = raw.str.endswith("%", na=False)
    numeric = pd.to_numeric(raw.str.rstrip("%"), errors="coerce")
    return numeric.where(~is_pct, numeric / 100.0)


def normalize_text_series(series: pd.Series) -> pd.Series:
    """Trim whitespace, collapse internal spaces, and apply Title Case."""
    cleaned = (
        series.astype("string")
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .str.title()
    )
    return cleaned.replace({"Nan": pd.NA, "None": pd.NA, "": pd.NA})


def parse_mixed_date_series(series: pd.Series) -> pd.Series:
    """Parse heterogeneous date strings into pandas datetime64[ns]."""
    cleaned = series.astype("string").str.strip()
    return pd.to_datetime(cleaned, format="mixed", errors="coerce")


def _impute_customer_region(df: pd.DataFrame) -> tuple[pd.Series, int]:
    """Impute missing customer_region using (city, state) lookup from valid rows."""
    valid_map_df = (
        df.dropna(subset=["customer_region", "customer_city", "customer_state"])
        .drop_duplicates(subset=["customer_city", "customer_state"])
    )
    city_state_to_region = {
        (row.customer_city, row.customer_state): row.customer_region
        for row in valid_map_df.itertuples(index=False)
    }

    missing_mask = df["customer_region"].isna()
    imputed_count = int(missing_mask.sum())
    if imputed_count == 0:
        return df["customer_region"], 0

    fallback_region = str(df["customer_region"].mode(dropna=True).iloc[0])
    filled = df["customer_region"].copy()
    for idx in df.index[missing_mask]:
        key = (df.at[idx, "customer_city"], df.at[idx, "customer_state"])
        filled.at[idx] = city_state_to_region.get(key, fallback_region)
    return filled, imputed_count


def _impute_unit_cost(df: pd.DataFrame) -> tuple[pd.Series, int]:
    """Impute missing unit_cost using category median cost-to-price ratio."""
    missing_mask = df["unit_cost"].isna()
    imputed_count = int(missing_mask.sum())
    if imputed_count == 0:
        return df["unit_cost"], 0

    valid = df.dropna(subset=["unit_cost", "catalog_unit_price"]).copy()
    valid["cost_ratio"] = valid["unit_cost"] / valid["catalog_unit_price"]
    cat_ratio = valid.groupby("category")["cost_ratio"].median().to_dict()
    global_ratio = float(valid["cost_ratio"].median())

    filled = df["unit_cost"].copy()
    for idx in df.index[missing_mask]:
        cat = df.at[idx, "category"]
        ratio = cat_ratio.get(cat, global_ratio)
        filled.at[idx] = round(float(df.at[idx, "catalog_unit_price"]) * ratio, 2)
    return filled, imputed_count


def _build_dim_date(min_date: pd.Timestamp, max_date: pd.Timestamp) -> pd.DataFrame:
    """Create continuous daily calendar table for Power BI time intelligence."""
    dates = pd.date_range(start=min_date, end=max_date, freq="D")
    return pd.DataFrame(
        {
            "date": dates.strftime("%Y-%m-%d"),
            "year": dates.year,
            "quarter": dates.quarter,
            "quarter_label": [f"Q{q}-{y}" for y, q in zip(dates.year, dates.quarter)],
            "month": dates.month,
            "month_name": dates.strftime("%b"),
            "year_month": dates.strftime("%Y-%m"),
            "day_of_week": dates.strftime("%A"),
            "is_weekend": dates.dayofweek >= 5,
        }
    )


def clean_joined_sales(
    input_csv: Path = INTERIM_CSV,
    cleaned_dir: Path = CLEANED_DIR,
    report_md: Path = QUALITY_REPORT_MD,
) -> dict[str, Any]:
    """Run full Pandas cleaning pipeline and export star-schema CSVs + audit."""
    raw_df = pd.read_csv(input_csv)
    audit: dict[str, Any] = {"raw_rows": len(raw_df)}

    # 1. Deduplicate transactions while preserving deterministic order
    df = raw_df.sort_values("sales_record_id", ascending=True).copy()
    dup_tx_count = int(df.duplicated(subset=["transaction_id"], keep="first").sum())
    df = df.drop_duplicates(subset=["transaction_id"], keep="first").reset_index(drop=True)
    audit["duplicate_transactions_removed"] = dup_tx_count

    # 2. Standardize text dimensions
    text_cols = [
        "customer_name",
        "customer_segment",
        "customer_region",
        "customer_city",
        "customer_state",
        "product_name",
        "category",
        "sub_category",
        "supplier",
        "sales_channel",
        "payment_method",
        "region_override",
    ]
    for col in text_cols:
        df[col] = normalize_text_series(df[col])

    # 3. Handle missing customer emails and regions
    missing_emails = int(df["customer_email"].isna().sum())
    df["customer_email"] = df["customer_email"].fillna("not_provided@example.com").str.strip().str.lower()
    audit["missing_emails_imputed"] = missing_emails

    df["customer_region"], missing_regions = _impute_customer_region(df)
    audit["missing_customer_regions_imputed"] = missing_regions

    # Effective sales region honors explicit region_override when present
    df["sales_region"] = df["region_override"].fillna(df["customer_region"])
    audit["region_overrides_applied"] = int(df["region_override"].notna().sum())

    # 4. Standardize dates
    order_dt = parse_mixed_date_series(df["order_date_raw"])
    ship_dt = parse_mixed_date_series(df["ship_date_raw"])
    signup_dt = parse_mixed_date_series(df["signup_date_raw"])

    # Ensure ship_date is never earlier than order_date
    ship_dt = ship_dt.where(ship_dt >= order_dt, order_dt + pd.Timedelta(days=2))

    df["order_date"] = order_dt.dt.strftime("%Y-%m-%d")
    df["ship_date"] = ship_dt.dt.strftime("%Y-%m-%d")
    df["signup_date"] = signup_dt.dt.strftime("%Y-%m-%d")
    df["order_year"] = order_dt.dt.year
    df["order_month"] = order_dt.dt.month
    df["order_year_month"] = order_dt.dt.strftime("%Y-%m")
    df["order_quarter"] = "Q" + order_dt.dt.quarter.astype(str) + "-" + order_dt.dt.year.astype(str)
    df["shipping_days"] = (ship_dt - order_dt).dt.days.astype(int)
    audit["unparsed_dates"] = int(order_dt.isna().sum() + ship_dt.isna().sum() + signup_dt.isna().sum())

    # 5. Parse messy numeric/currency fields & discounts
    df["catalog_unit_price"] = parse_currency_series(df["catalog_unit_price_raw"]).round(2)
    df["unit_price"] = parse_currency_series(df["sale_unit_price_raw"]).round(2)
    df["unit_cost"] = parse_currency_series(df["unit_cost_raw"]).round(2)
    df["unit_cost"], imputed_costs = _impute_unit_cost(df)
    audit["missing_unit_costs_imputed"] = imputed_costs

    discount_parsed = parse_discount_series(df["discount_raw"])
    missing_discounts = int(discount_parsed.isna().sum())
    df["discount_pct"] = discount_parsed.fillna(0.0).clip(lower=0.0, upper=0.50).round(4)
    audit["missing_discounts_imputed"] = missing_discounts

    # 6. Fix negative & missing quantities
    qty_num = pd.to_numeric(df["quantity"], errors="coerce")
    neg_qty_count = int((qty_num < 0).sum())
    qty_num = qty_num.abs()
    missing_qty_count = int(qty_num.isna().sum())

    prod_median_qty = qty_num.groupby(df["product_id"]).transform("median")
    global_median_qty = float(qty_num.median())
    qty_filled = qty_num.fillna(prod_median_qty).fillna(global_median_qty).round().clip(lower=1)
    df["quantity"] = qty_filled.astype(int)
    audit["negative_quantities_corrected"] = neg_qty_count
    audit["missing_quantities_imputed"] = missing_qty_count

    # 7. Compute financial metrics
    df["gross_sales"] = (df["quantity"] * df["unit_price"]).round(2)
    df["discount_amount"] = (df["gross_sales"] * df["discount_pct"]).round(2)
    df["revenue"] = (df["gross_sales"] - df["discount_amount"]).round(2)
    df["cost"] = (df["quantity"] * df["unit_cost"]).round(2)
    df["profit"] = (df["revenue"] - df["cost"]).round(2)
    df["profit_margin"] = np.where(
        df["revenue"] > 0, (df["profit"] / df["revenue"]).round(4), 0.0
    )

    audit["cleaned_rows"] = len(df)
    audit["total_revenue"] = round(float(df["revenue"].sum()), 2)
    audit["total_profit"] = round(float(df["profit"].sum()), 2)

    # 8. Build clean flat table and star-schema tables
    os.makedirs(cleaned_dir, exist_ok=True)

    sales_cleaned_cols = [
        "transaction_id",
        "order_id",
        "order_date",
        "ship_date",
        "order_year",
        "order_month",
        "order_year_month",
        "order_quarter",
        "shipping_days",
        "customer_id",
        "customer_name",
        "customer_email",
        "customer_segment",
        "customer_region",
        "customer_city",
        "customer_state",
        "signup_date",
        "sales_region",
        "product_id",
        "product_name",
        "category",
        "sub_category",
        "supplier",
        "sales_channel",
        "payment_method",
        "quantity",
        "catalog_unit_price",
        "unit_price",
        "unit_cost",
        "discount_pct",
        "gross_sales",
        "discount_amount",
        "revenue",
        "cost",
        "profit",
        "profit_margin",
    ]
    sales_cleaned = df[sales_cleaned_cols].copy()
    sales_cleaned.to_csv(cleaned_dir / "sales_cleaned.csv", index=False)

    dim_customer = (
        df[
            [
                "customer_id",
                "customer_name",
                "customer_email",
                "customer_segment",
                "customer_region",
                "customer_city",
                "customer_state",
                "signup_date",
            ]
        ]
        .rename(
            columns={
                "customer_email": "email",
                "customer_segment": "segment",
                "customer_region": "region",
                "customer_city": "city",
                "customer_state": "state",
            }
        )
        .drop_duplicates(subset=["customer_id"])
        .sort_values("customer_id")
        .reset_index(drop=True)
    )
    dim_customer.to_csv(cleaned_dir / "dim_customer.csv", index=False)

    dim_product = (
        df[
            [
                "product_id",
                "product_name",
                "category",
                "sub_category",
                "catalog_unit_price",
                "unit_cost",
                "supplier",
            ]
        ]
        .drop_duplicates(subset=["product_id"])
        .sort_values("product_id")
        .reset_index(drop=True)
    )
    dim_product.to_csv(cleaned_dir / "dim_product.csv", index=False)

    fact_sales = df[
        [
            "transaction_id",
            "order_id",
            "order_date",
            "ship_date",
            "customer_id",
            "product_id",
            "sales_region",
            "sales_channel",
            "payment_method",
            "quantity",
            "unit_price",
            "unit_cost",
            "discount_pct",
            "gross_sales",
            "discount_amount",
            "revenue",
            "cost",
            "profit",
            "profit_margin",
            "shipping_days",
        ]
    ].copy()
    fact_sales.to_csv(cleaned_dir / "fact_sales.csv", index=False)

    dim_date = _build_dim_date(order_dt.min(), order_dt.max())
    dim_date.to_csv(cleaned_dir / "dim_date.csv", index=False)

    audit["dim_customer_rows"] = len(dim_customer)
    audit["dim_product_rows"] = len(dim_product)
    audit["dim_date_rows"] = len(dim_date)
    audit["fact_sales_rows"] = len(fact_sales)

    _write_quality_report(report_md, audit)
    return audit


def _write_quality_report(report_path: Path, audit: dict[str, Any]) -> None:
    """Write before/after Pandas data cleaning summary to Markdown."""
    os.makedirs(report_path.parent, exist_ok=True)
    lines = [
        "# Data Quality & Pandas Cleaning Report",
        "",
        "Summary of data anomalies detected in `data/interim/joined_sales_raw.csv` and resolved in `src/clean_data.py`.",
        "",
        "## 1. Cleaning & Standardization Audit",
        "",
        "| Check / Anomaly | Count Handled | Resolution Strategy |",
        "| --- | ---: | --- |",
        f"| Raw joined input rows | {audit['raw_rows']:,} | Extracted via `sql/03_extract_joined_sales.sql` |",
        f"| Duplicate `transaction_id` rows removed | {audit['duplicate_transactions_removed']:,} | Kept earliest `sales_record_id` per `transaction_id` |",
        f"| Missing `customer_email` | {audit['missing_emails_imputed']:,} | Filled with `not_provided@example.com` and lowercased |",
        f"| Missing `customer_region` | {audit['missing_customer_regions_imputed']:,} | Imputed via `(city, state)` mapping from valid records |",
        f"| Explicit `region_override` applied | {audit['region_overrides_applied']:,} | Derived `sales_region` preferring normalized override |",
        f"| Missing `unit_cost` | {audit['missing_unit_costs_imputed']:,} | Imputed from category median cost-to-price ratio |",
        f"| Missing `discount_raw` | {audit['missing_discounts_imputed']:,} | Imputed as `0.00` (no discount); parsed `%` and decimals |",
        f"| Negative `quantity` sign flips | {audit['negative_quantities_corrected']:,} | Converted erroneous negative values via `abs(quantity)` |",
        f"| Missing `quantity` | {audit['missing_quantities_imputed']:,} | Imputed with product-level median quantity (`>= 1`) |",
        f"| Unparsed dates after standardization | {audit['unparsed_dates']:,} | Normalized mixed date formats to ISO `YYYY-MM-DD` |",
        "",
        "## 2. Cleaned Star-Schema Outputs",
        "",
        "| Output File | Rows | Purpose |",
        "| --- | ---: | --- |",
        f"| `data/cleaned/sales_cleaned.csv` | {audit['cleaned_rows']:,} | Full cleaned flat table for Python EDA |",
        f"| `data/cleaned/fact_sales.csv` | {audit['fact_sales_rows']:,} | Fact table for Power BI star schema |",
        f"| `data/cleaned/dim_customer.csv` | {audit['dim_customer_rows']:,} | Deduplicated customer dimension |",
        f"| `data/cleaned/dim_product.csv` | {audit['dim_product_rows']:,} | Deduplicated product dimension |",
        f"| `data/cleaned/dim_date.csv` | {audit['dim_date_rows']:,} | Continuous calendar table for time-intelligence DAX |",
        "",
        "## 3. Financial Baseline Totals (Post-Cleaning)",
        "",
        f"- **Total Net Sales (Revenue):** `${audit['total_revenue']:,.2f}`",
        f"- **Total Profit:** `${audit['total_profit']:,.2f}`",
        "",
    ]
    report_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    audit = clean_joined_sales()
    print(
        f"Cleaned {audit['raw_rows']:,} raw rows -> {audit['cleaned_rows']:,} unique transactions "
        f"(removed {audit['duplicate_transactions_removed']} duplicates)."
    )
    print(
        f"Post-cleaning totals | Revenue: ${audit['total_revenue']:,.2f} | "
        f"Profit: ${audit['total_profit']:,.2f}"
    )
    print(f"Exported star-schema CSVs -> {CLEANED_DIR}")
    print(f"Saved data quality report -> {QUALITY_REPORT_MD}")


if __name__ == "__main__":
    main()
