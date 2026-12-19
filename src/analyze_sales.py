"""Exploratory Data Analysis across revenue, regions, categories, and trends.

Reads data/cleaned/sales_cleaned.csv, exports summary tables to data/analytics/,
generates charts in reports/figures/, and writes docs/business_insights.md.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEANED_SALES_CSV = PROJECT_ROOT / "data" / "cleaned" / "sales_cleaned.csv"
ANALYTICS_DIR = PROJECT_ROOT / "data" / "analytics"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"
INSIGHTS_MD = PROJECT_ROOT / "docs" / "business_insights.md"

PALETTE = {
    "navy": "#1B365D",
    "teal": "#008080",
    "amber": "#D97706",
    "slate": "#475569",
    "light_bg": "#F8FAFC",
}


def _add_share_and_margin(df: pd.DataFrame, total_rev: float) -> pd.DataFrame:
    """Attach profit_margin_pct and revenue_share_pct columns consistently."""
    out = df.copy()
    out["profit_margin_pct"] = ((out["profit"] / out["revenue"]) * 100.0).round(2)
    out["revenue_share_pct"] = ((out["revenue"] / total_rev) * 100.0).round(2)
    return out


def compute_overall_kpis(df: pd.DataFrame) -> pd.DataFrame:
    """Compute top-level financial KPIs and YTD/annual growth benchmarks."""
    total_rev = float(df["revenue"].sum())
    total_cost = float(df["cost"].sum())
    total_profit = float(df["profit"].sum())
    total_orders = int(df["order_id"].nunique())
    total_tx = len(df)
    total_units = int(df["quantity"].sum())

    yearly = df.groupby("order_year")["revenue"].sum().to_dict()
    rev_2024 = float(yearly.get(2024, 0.0))
    rev_2025 = float(yearly.get(2025, 0.0))
    yoy_2025_vs_2024 = ((rev_2025 - rev_2024) / rev_2024 * 100.0) if rev_2024 else 0.0

    # Fair YTD comparison for 2026 (Jan-Nov 2026 vs Jan-Nov 2025)
    max_2026_month = int(df.loc[df["order_year"] == 2026, "order_month"].max())
    ytd_2026 = float(
        df.loc[(df["order_year"] == 2026) & (df["order_month"] <= max_2026_month), "revenue"].sum()
    )
    ytd_2025 = float(
        df.loc[(df["order_year"] == 2025) & (df["order_month"] <= max_2026_month), "revenue"].sum()
    )
    ytd_growth_2026 = ((ytd_2026 - ytd_2025) / ytd_2025 * 100.0) if ytd_2025 else 0.0

    metrics = [
        ("Total Net Sales (Revenue)", round(total_rev, 2), "USD"),
        ("Total Cost", round(total_cost, 2), "USD"),
        ("Total Profit", round(total_profit, 2), "USD"),
        ("Overall Profit Margin", round(total_profit / total_rev * 100.0, 2), "%"),
        ("Total Orders", total_orders, "count"),
        ("Total Transactions", total_tx, "count"),
        ("Total Units Sold", total_units, "units"),
        ("Average Order Value (AOV)", round(total_rev / total_orders, 2), "USD"),
        ("Full-Year YoY Growth (2025 vs 2024)", round(yoy_2025_vs_2024, 2), "%"),
        (f"YTD YoY Growth (Jan-Nov 2026 vs 2025)", round(ytd_growth_2026, 2), "%"),
    ]
    return pd.DataFrame(metrics, columns=["metric", "value", "unit"])


def compute_grouped_performance(
    df: pd.DataFrame, group_cols: list[str], total_rev: float
) -> pd.DataFrame:
    """Aggregate revenue, cost, profit, orders, units, and share for dimensions."""
    grouped = (
        df.groupby(group_cols, as_index=False)
        .agg(
            revenue=("revenue", "sum"),
            cost=("cost", "sum"),
            profit=("profit", "sum"),
            units_sold=("quantity", "sum"),
            orders=("order_id", "nunique"),
            transactions=("transaction_id", "count"),
            avg_discount_pct=("discount_pct", "mean"),
        )
        .sort_values("revenue", ascending=False)
        .reset_index(drop=True)
    )
    grouped["revenue"] = grouped["revenue"].round(2)
    grouped["cost"] = grouped["cost"].round(2)
    grouped["profit"] = grouped["profit"].round(2)
    grouped["avg_discount_pct"] = (grouped["avg_discount_pct"] * 100.0).round(2)
    grouped["avg_order_value"] = (grouped["revenue"] / grouped["orders"]).round(2)
    return _add_share_and_margin(grouped, total_rev)


def compute_monthly_trends(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate monthly revenue, profit, MoM growth %, and YoY growth %."""
    monthly = (
        df.groupby(["order_year", "order_month", "order_year_month"], as_index=False)
        .agg(
            revenue=("revenue", "sum"),
            cost=("cost", "sum"),
            profit=("profit", "sum"),
            orders=("order_id", "nunique"),
            units_sold=("quantity", "sum"),
        )
        .sort_values(["order_year", "order_month"])
        .reset_index(drop=True)
    )
    monthly["revenue"] = monthly["revenue"].round(2)
    monthly["cost"] = monthly["cost"].round(2)
    monthly["profit"] = monthly["profit"].round(2)
    monthly["profit_margin_pct"] = ((monthly["profit"] / monthly["revenue"]) * 100.0).round(2)
    monthly["mom_growth_pct"] = (monthly["revenue"].pct_change(1) * 100.0).round(2)
    monthly["yoy_growth_pct"] = (monthly["revenue"].pct_change(12) * 100.0).round(2)
    monthly["rolling_3m_revenue"] = monthly["revenue"].rolling(3, min_periods=1).mean().round(2)
    return monthly


def _style_axis(ax: plt.Axes) -> None:
    """Apply clean publication styling to a Matplotlib axis."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.35)


def generate_charts(
    monthly: pd.DataFrame,
    regional: pd.DataFrame,
    category: pd.DataFrame,
    products: pd.DataFrame,
    figures_dir: Path,
) -> list[Path]:
    """Create four analytical figures in reports/figures/."""
    os.makedirs(figures_dir, exist_ok=True)
    created: list[Path] = []

    # 1. Monthly Revenue & Profit Trend
    fig, ax = plt.subplots(figsize=(12, 5.2))
    x = range(len(monthly))
    ax.plot(x, monthly["revenue"], color=PALETTE["navy"], linewidth=2.2, label="Monthly Revenue")
    ax.plot(
        x,
        monthly["rolling_3m_revenue"],
        color=PALETTE["amber"],
        linestyle="--",
        linewidth=1.8,
        label="3-Month Rolling Avg",
    )
    ax.fill_between(x, monthly["profit"], color=PALETTE["teal"], alpha=0.22, label="Monthly Profit")
    tick_idx = list(range(0, len(monthly), 3))
    ax.set_xticks(tick_idx)
    ax.set_xticklabels([monthly.loc[i, "order_year_month"] for i in tick_idx], rotation=35, ha="right")
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax.set_title("Monthly Revenue, Profit & 3-Month Rolling Trend (2024–2026)", fontsize=13, fontweight="bold")
    ax.set_ylabel("USD ($)")
    _style_axis(ax)
    ax.legend(frameon=False)
    p1 = figures_dir / "monthly_revenue_trend.png"
    fig.tight_layout()
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    created.append(p1)

    # 2. Regional Performance
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    idx = range(len(regional))
    width = 0.38
    bars_rev = ax.bar([i - width / 2 for i in idx], regional["revenue"], width=width, color=PALETTE["navy"], label="Revenue")
    ax.bar([i + width / 2 for i in idx], regional["profit"], width=width, color=PALETTE["teal"], label="Profit")
    for bar, margin in zip(bars_rev, regional["profit_margin_pct"]):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() * 1.015,
            f"{margin:.1f}% margin",
            ha="center",
            va="bottom",
            fontsize=8.5,
            color=PALETTE["slate"],
        )
    ax.set_xticks(list(idx))
    ax.set_xticklabels(regional["sales_region"])
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax.set_title("Regional Sales Revenue vs. Profit", fontsize=13, fontweight="bold")
    ax.set_ylabel("USD ($)")
    _style_axis(ax)
    ax.legend(frameon=False)
    p2 = figures_dir / "regional_performance.png"
    fig.tight_layout()
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    created.append(p2)

    # 3. Category Revenue & Profit Margin
    fig, ax1 = plt.subplots(figsize=(9.5, 5.2))
    cat_idx = range(len(category))
    ax1.bar(cat_idx, category["revenue"], width=0.5, color=PALETTE["navy"], alpha=0.9, label="Revenue")
    ax1.set_xticks(list(cat_idx))
    ax1.set_xticklabels(category["category"])
    ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax1.set_ylabel("Revenue (USD)", color=PALETTE["navy"])
    _style_axis(ax1)

    ax2 = ax1.twinx()
    ax2.plot(
        cat_idx,
        category["profit_margin_pct"],
        color=PALETTE["amber"],
        marker="o",
        linewidth=2.4,
        label="Profit Margin %",
    )
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax2.set_ylabel("Profit Margin (%)", color=PALETTE["amber"])
    ax2.spines["top"].set_visible(False)
    ax1.set_title("Category Revenue vs. Profit Margin %", fontsize=13, fontweight="bold")
    p3 = figures_dir / "category_profit_margin.png"
    fig.tight_layout()
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    created.append(p3)

    # 4. Top 10 Products by Revenue
    top10 = products.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10.5, 5.6))
    y_pos = range(len(top10))
    ax.barh(y_pos, top10["revenue"], color=PALETTE["navy"], alpha=0.9, label="Revenue")
    ax.barh(y_pos, top10["profit"], color=PALETTE["teal"], alpha=0.95, label="Profit")
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(top10["product_name"], fontsize=9)
    ax.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax.set_xlabel("USD ($)")
    ax.set_title("Top 10 Products by Net Revenue & Profit", fontsize=13, fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.legend(frameon=False)
    p4 = figures_dir / "top_products.png"
    fig.tight_layout()
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    created.append(p4)

    return created


def write_business_insights(
    insights_path: Path,
    kpis: pd.DataFrame,
    regional: pd.DataFrame,
    category: pd.DataFrame,
    monthly: pd.DataFrame,
    products: pd.DataFrame,
    segment: pd.DataFrame,
) -> None:
    """Write data-backed executive summary and recommendations to Markdown."""
    os.makedirs(insights_path.parent, exist_ok=True)
    kpi_map = dict(zip(kpis["metric"], kpis["value"]))

    top_region = regional.iloc[0]
    bottom_region = regional.iloc[-1]
    top_cat = category.iloc[0]
    highest_margin_cat = category.sort_values("profit_margin_pct", ascending=False).iloc[0]
    peak_month = monthly.sort_values("revenue", ascending=False).iloc[0]
    top_prod = products.iloc[0]
    top5_share = float(products.head(5)["revenue_share_pct"].sum())
    top_seg = segment.iloc[0]

    lines = [
        "# Sales Performance & Business Insights Report",
        "",
        "Generated from cleaned multi-table sales data (`data/cleaned/sales_cleaned.csv`).",
        "",
        "## 1. Executive KPI Summary",
        "",
        f"- **Total Net Sales (Revenue):** `${kpi_map['Total Net Sales (Revenue)']:,.2f}` across `{int(kpi_map['Total Orders']):,}` orders (`{int(kpi_map['Total Units Sold']):,}` units)",
        f"- **Total Profit & Margin:** `${kpi_map['Total Profit']:,.2f}` (`{kpi_map['Overall Profit Margin']:.2f}%` overall margin)",
        f"- **Average Order Value (AOV):** `${kpi_map['Average Order Value (AOV)']:,.2f}`",
        f"- **Annual Growth Trajectory:** `+{kpi_map['Full-Year YoY Growth (2025 vs 2024)']:.2f}%` (2025 vs 2024) and `+{kpi_map['YTD YoY Growth (Jan-Nov 2026 vs 2025)']:.2f}%` (Jan–Nov 2026 vs 2025)",
        "",
        "## 2. Regional Performance",
        "",
        f"- **Leading Region:** **{top_region['sales_region']}** generated `${top_region['revenue']:,.2f}` (`{top_region['revenue_share_pct']:.2f}%` of total revenue) with `${top_region['profit']:,.2f}` profit (`{top_region['profit_margin_pct']:.2f}%` margin).",
        f"- **Lowest Revenue Region:** **{bottom_region['sales_region']}** contributed `${bottom_region['revenue']:,.2f}` (`{bottom_region['revenue_share_pct']:.2f}%` share), representing a clear expansion opportunity.",
        "",
        "| Region | Revenue ($) | Profit ($) | Margin (%) | Revenue Share (%) | Orders | AOV ($) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for _, row in regional.iterrows():
        lines.append(
            f"| {row['sales_region']} | ${row['revenue']:,.2f} | ${row['profit']:,.2f} | "
            f"{row['profit_margin_pct']:.2f}% | {row['revenue_share_pct']:.2f}% | "
            f"{int(row['orders']):,} | ${row['avg_order_value']:,.2f} |"
        )

    lines.extend(
        [
            "",
            "## 3. Product Category & Top Product Insights",
            "",
            f"- **Top Revenue Category:** **{top_cat['category']}** led with `${top_cat['revenue']:,.2f}` (`{top_cat['revenue_share_pct']:.2f}%` of revenue) and `${top_cat['profit']:,.2f}` profit.",
            f"- **Highest Margin Category:** **{highest_margin_cat['category']}** achieved a `{highest_margin_cat['profit_margin_pct']:.2f}%` profit margin.",
            f"- **Top Product:** **{top_prod['product_name']}** generated `${top_prod['revenue']:,.2f}` (`{top_prod['revenue_share_pct']:.2f}%` of total sales).",
            f"- **Product Concentration:** The **Top 5 products** account for `{top5_share:.2f}%` of total company revenue.",
            "",
            "## 4. Monthly Trends & Customer Segment Highlights",
            "",
            f"- **Peak Sales Month:** **{peak_month['order_year_month']}** reached `${peak_month['revenue']:,.2f}` in revenue (`${peak_month['profit']:,.2f}` profit), driven by Q4 seasonal demand.",
            f"- **Primary Customer Segment:** **{top_seg['customer_segment']}** delivered `${top_seg['revenue']:,.2f}` (`{top_seg['revenue_share_pct']:.2f}%` share).",
            "",
            "## 5. Actionable Business Recommendations",
            "",
            f"1. **Protect Top-SKU Inventory Ahead of Q4:** Allocate safety stock for the Top 5 products (which drive `{top5_share:.1f}%` of revenue) before October–November seasonal spikes.",
            f"2. **Promote High-Margin Categories as Bundles:** Cross-sell **{highest_margin_cat['category']}** (`{highest_margin_cat['profit_margin_pct']:.1f}%` margin) alongside high-ticket **{top_cat['category']}** hardware to lift blended margin.",
            f"3. **Targeted Regional Growth Campaign:** Replicate successful account playbooks from **{top_region['sales_region']}** in **{bottom_region['sales_region']}** to balance regional revenue share.",
            "",
        ]
    )
    insights_path.write_text("\n".join(lines), encoding="utf-8")


def run_analysis(
    input_csv: Path = CLEANED_SALES_CSV,
    analytics_dir: Path = ANALYTICS_DIR,
    figures_dir: Path = FIGURES_DIR,
    insights_md: Path = INSIGHTS_MD,
) -> dict[str, Any]:
    """Execute full EDA pipeline and persist tables, charts, and insights."""
    df = pd.read_csv(input_csv)
    total_rev = float(df["revenue"].sum())

    os.makedirs(analytics_dir, exist_ok=True)

    kpis = compute_overall_kpis(df)
    regional = compute_grouped_performance(df, ["sales_region"], total_rev)
    category = compute_grouped_performance(df, ["category"], total_rev)
    subcategory = compute_grouped_performance(df, ["category", "sub_category"], total_rev)
    products = compute_grouped_performance(
        df, ["product_id", "product_name", "category", "sub_category"], total_rev
    )
    segment = compute_grouped_performance(df, ["customer_segment"], total_rev)
    channel = compute_grouped_performance(df, ["sales_channel"], total_rev)
    monthly = compute_monthly_trends(df)

    tables = {
        "overall_kpis.csv": kpis,
        "regional_performance.csv": regional,
        "category_performance.csv": category,
        "subcategory_performance.csv": subcategory,
        "top_products.csv": products,
        "segment_performance.csv": segment,
        "channel_performance.csv": channel,
        "monthly_sales_trends.csv": monthly,
    }
    for filename, table_df in tables.items():
        table_df.to_csv(analytics_dir / filename, index=False)

    charts = generate_charts(monthly, regional, category, products, figures_dir)
    write_business_insights(insights_md, kpis, regional, category, monthly, products, segment)

    return {
        "tables_exported": len(tables),
        "charts_exported": len(charts),
        "total_revenue": round(total_rev, 2),
        "total_profit": round(float(df["profit"].sum()), 2),
        "top_region": str(regional.iloc[0]["sales_region"]),
        "top_category": str(category.iloc[0]["category"]),
        "top_product": str(products.iloc[0]["product_name"]),
    }


def main() -> None:
    summary = run_analysis()
    print(
        f"Exported {summary['tables_exported']} analytics tables -> {ANALYTICS_DIR}\n"
        f"Generated {summary['charts_exported']} figures -> {FIGURES_DIR}\n"
        f"Saved insights report -> {INSIGHTS_MD}\n"
        f"Top Region: {summary['top_region']} | Top Category: {summary['top_category']} | "
        f"Top Product: {summary['top_product']}"
    )


if __name__ == "__main__":
    main()
