# Sales Performance Analytics Dashboard

**Tech Stack:** `MySQL` | `Python` | `Pandas` | `Power BI`

An end-to-end sales analytics project that extracts and joins operational tables (`sales`, `product`, `customer`) using SQL, cleans and transforms real-world data anomalies with Pandas, uncovers revenue/regional/category/monthly insights, and delivers an interactive Power BI dashboard tracking **Total Sales**, **Profit**, **Sales Growth**, and **Top Products** with dynamic slicers and documented metric definitions.

---

## Current Repository Structure

```text
Sales_analysis/
├── data/
│   ├── raw/
│   │   ├── raw_customers.csv           # 495 raw customer rows (duplicates, nulls, casing noise)
│   │   ├── raw_products.csv            # 34 raw product rows (duplicates, missing costs, $ strings)
│   │   └── raw_sales.csv               # 5,330 raw transactions (mixed date formats, nulls, duplicates)
│   ├── interim/
│   │   └── joined_sales_raw.csv        # 5,330 SQL-joined rows (26 columns across 3 tables)
│   ├── cleaned/
│   │   ├── sales_cleaned.csv           # 5,200 deduplicated & standardized transactions
│   │   ├── fact_sales.csv              # Star-schema fact table with revenue, cost & profit
│   │   ├── dim_customer.csv            # Deduplicated customer dimension (480 customers)
│   │   ├── dim_product.csv             # Deduplicated product dimension (30 products)
│   │   └── dim_date.csv                # Continuous calendar dimension for time-intelligence DAX
│   └── analytics/
│       ├── overall_kpis.csv            # Top-level revenue, profit, AOV & growth KPIs
│       ├── regional_performance.csv    # Regional revenue, profit, margin & share breakdown
│       ├── category_performance.csv    # Category revenue & profitability summary
│       ├── subcategory_performance.csv # Sub-category performance summary
│       ├── top_products.csv            # All 30 products ranked by revenue & profit
│       ├── segment_performance.csv     # Customer segment breakdown
│       ├── channel_performance.csv     # Sales channel breakdown
│       └── monthly_sales_trends.csv    # Monthly revenue, profit, MoM & YoY growth trends
├── docs/
│   ├── sql_extraction_audit.md         # SQL key-uniqueness, join completeness & anomaly audit
│   ├── data_quality_report.md          # Before/after Pandas cleaning & standardization audit
│   └── business_insights.md            # Executive findings & actionable recommendations
├── reports/
│   └── figures/
│       ├── monthly_revenue_trend.png   # Monthly revenue, profit & 3-month rolling trend
│       ├── regional_performance.png    # Regional revenue vs. profit with margin labels
│       ├── category_profit_margin.png  # Category revenue vs. profit margin %
│       └── top_products.png            # Top 10 products by net revenue & profit
├── sql/
│   ├── 01_schema.sql                   # MySQL 8.0 DDL for customer, product, sales tables
│   ├── 02_verify_raw_counts.sql        # Sanity-check row count query
│   ├── 03_extract_joined_sales.sql     # Deduplicated 3-table SQL JOIN extraction query
│   └── 04_raw_kpi_checks.sql           # Raw SQL integrity, orphan FK & anomaly checks
├── src/
│   ├── generate_raw_data.py            # Reproducible raw dataset generator
│   ├── load_to_mysql.py                # Loads raw CSVs into MySQL `sales_analytics` database
│   ├── sql_extractor.py                # Runs SQL joins (MySQL or local SQLite mirror) & audit
│   ├── clean_data.py                   # Pandas data cleaning & star-schema CSV exporter
│   └── analyze_sales.py                # Exploratory data analysis, chart & insight generator
├── tests/
│   ├── test_sql_extraction.py          # Unit tests for multi-table SQL extraction
│   ├── test_cleaning.py                # Unit tests for Pandas normalization & invariants
│   └── test_analysis.py                # Unit tests for analytics aggregations & charts
├── PROJECT_SCHEDULE.md
├── requirements.txt                    # Python dependencies
└── README.md
```

---

## Quick Start

```bash
pip install -r requirements.txt

# 1. Generate raw datasets
python src/generate_raw_data.py

# 2. Optional: load raw tables into a local MySQL 8.0 server
python src/load_to_mysql.py

# 3. Extract joined sales + product + customer dataset & audit report
python src/sql_extractor.py --source auto

# 4. Clean anomalies & build star-schema CSVs
python src/clean_data.py

# 5. Run EDA tables, charts & business insights report
python src/analyze_sales.py

# 6. Run unit tests
python -m unittest discover -s tests -v
```
