# 7-Day Sales Performance Analytics Dashboard Schedule

**Project:** Sales Performance Analytics Dashboard (`MySQL | Python | Pandas | Power BI`)
**Repository:** `https://github.com/skumar5605/Sales_Dashboard.git`
**Schedule Window:** 2026-12-16 to 2026-12-22 (Daily GitHub Push)

## Progress Tracker

- [x] **Day 1 (2026-12-16):** Project setup, 7-day schedule, MySQL 3-table schema (`sales`, `product`, `customer`), and raw dataset generator (with realistic dirty data)
- [ ] **Day 2 (2026-12-17):** SQL extraction and multi-table `JOIN` pipeline (`sales` + `product` + `customer`), raw data audit, and local/MySQL extraction runner
- [ ] **Day 3 (2026-12-18):** Pandas data cleaning pipeline (missing values, duplicates, inconsistent date/text/currency formats), star-schema CSV exports, data quality report, and unit tests
- [ ] **Day 4 (2026-12-19):** Exploratory Data Analysis (EDA) across revenue, regional performance, product categories, and monthly sales trends + business insights report & charts
- [ ] **Day 5 (2026-12-20):** Power BI star-schema data model documentation, DAX measures for 4 core KPIs (Total Sales, Total Profit, Sales Growth, Top Products), metric definitions, Power Query M, and theme JSON
- [ ] **Day 6 (2026-12-21):** Interactive dashboard build (Power BI `.pbip` scaffold + slicer spec + interactive HTML dashboard preview with slicers for Date, Region, Category, Segment)
- [ ] **Day 7 (2026-12-22):** End-to-end pipeline script (`src/run_pipeline.py`), full test suite run, final `README.md` polish, and portfolio QA

---

## Detailed Daily Deliverables

### Day 1 — Foundation, MySQL Schema & Raw Dirty Dataset (`2026-12-16`)
- Directory structure: `data/raw/`, `data/interim/`, `data/cleaned/`, `data/analytics/`, `sql/`, `src/`, `powerbi/`, `docs/`, `reports/figures/`, `tests/`
- `sql/01_schema.sql`: MySQL 8.0 DDL for `customer`, `product`, and `sales` tables with constraints and indexes
- `src/generate_raw_data.py`: Reproducible generator creating `data/raw/raw_customers.csv`, `data/raw/raw_products.csv`, `data/raw/raw_sales.csv` with intentional nulls, duplicate rows, inconsistent date strings, currency symbols, and casing/whitespace noise
- `src/load_to_mysql.py`: Script to create database/tables and load raw CSVs into MySQL (plus `sql/02_verify_raw_counts.sql`)
- Commit & push Day 1 to `main`

### Day 2 — SQL Extraction & Multi-Table Joins (`2026-12-17`)
- `sql/03_extract_joined_sales.sql`: Join `sales`, `product`, and `customer` tables into an analytical base view/query
- `sql/04_raw_kpi_checks.sql`: Raw SQL checks for orphan keys, null counts, and duplicate transaction IDs
- `src/sql_extractor.py`: Executes the SQL joins against MySQL (with deterministic SQLite fallback using the exact same SQL schema & raw CSVs if MySQL server is offline) and writes `data/interim/joined_sales_raw.csv`
- Commit & push Day 2 to `main`

### Day 3 — Pandas Cleaning & Star-Schema Preparation (`2026-12-18`)
- `src/clean_data.py`: Standardizes dates (`YYYY-MM-DD`), parses currency strings, normalizes region/category/segment text, deduplicates records, handles missing values with documented rules, and computes `revenue`, `cost`, `profit`, and `profit_margin`
- Outputs `data/cleaned/sales_cleaned.csv`, `data/cleaned/dim_customer.csv`, `data/cleaned/dim_product.csv`, `data/cleaned/fact_sales.csv`
- `docs/data_quality_report.md`: Before/after audit table of every anomaly resolved
- `tests/test_cleaning.py`: Automated tests verifying zero duplicates, valid dates, non-negative quantities, and expected schemas
- Commit & push Day 3 to `main`

### Day 4 — Revenue, Regional, Category & Monthly Trend Analysis (`2026-12-19`)
- `src/analyze_sales.py`: Computes summary tables for overall KPIs, regional performance, category/sub-category profitability, monthly revenue & MoM growth trends, and top/bottom products
- Generates publication-ready charts in `reports/figures/` (`monthly_revenue_trend.png`, `regional_performance.png`, `category_profit_margin.png`, `top_products.png`)
- `docs/business_insights.md`: Executive summary of key findings and actionable business recommendations
- Commit & push Day 4 to `main`

### Day 5 — Power BI Data Model, DAX Measures & Metric Definitions (`2026-12-20`)
- `docs/data_model.md`: Star schema documentation (`fact_sales`, `dim_customer`, `dim_product`, `dim_date`)
- `docs/metric_definitions.md`: Formal definitions, formulas, grain, and edge cases for **Total Sales**, **Total Profit**, **Sales Growth %**, and **Top Products** (plus supporting KPIs)
- `powerbi/measures.dax`: Complete DAX measure definitions
- `powerbi/power_query_m.pq` & `powerbi/dashboard_theme.json`: Power Query ingestion & custom corporate theme
- Commit & push Day 5 to `main`

### Day 6 — Interactive Dashboard & Slicers (`2026-12-21`)
- `powerbi/README.md`: Step-by-step guide to open/bind the star-schema CSVs and DAX measures in Power BI Desktop (`PBIDesktopStore.exe`) and export `.pbix`
- `powerbi/Sales_Performance_Dashboard.pbip` (or PBIR/TMDL report definition if supported cleanly) + slicer & layout specification
- `reports/interactive_dashboard.html`: Interactive self-contained HTML dashboard tracking the 4 core KPIs (Total Sales, Profit, Growth, Top Products) with working slicers (Year/Month, Region, Category, Segment)
- Commit & push Day 6 to `main`

### Day 7 — End-to-End Pipeline, Testing & Final Portfolio Polish (`2026-12-22`)
- `src/run_pipeline.py`: Single CLI entry point running extraction -> cleaning -> analysis -> validation
- `requirements.txt` & `.gitignore`: Clean dependency manifest and ignored temp files
- `tests/test_pipeline.py`: Integration test for the full pipeline
- Final `README.md` update with architecture overview, insights, dashboard preview, and setup guide
- Commit & push Day 7 to `main`
