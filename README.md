# Sales Performance Analytics Dashboard

**Tech Stack:** `MySQL` | `Python` | `Pandas` | `Power BI`

An end-to-end sales analytics project that extracts and joins operational tables (`sales`, `product`, `customer`) using SQL, cleans and transforms real-world data anomalies with Pandas, uncovers revenue/regional/category/monthly insights, and delivers an interactive Power BI dashboard tracking **Total Sales**, **Profit**, **Sales Growth**, and **Top Products** with dynamic slicers and documented metric definitions.

---

## 7-Day Build Schedule

See [PROJECT_SCHEDULE.md](PROJECT_SCHEDULE.md) for full daily deliverables and status:

| Day | Date | Milestone | Status |
| :--- | :--- | :--- | :--- |
| Day 1 | 2026-12-16 | Project setup, 7-day schedule, MySQL 3-table schema & raw dataset generator | Done |
| Day 2 | 2026-12-17 | SQL extraction & multi-table `JOIN` pipeline (`sales` + `product` + `customer`) | Pending |
| Day 3 | 2026-12-18 | Pandas cleaning (missing values, duplicates, inconsistent formats) & tests | Pending |
| Day 4 | 2026-12-19 | Revenue, regional, category & monthly trend EDA + business insights | Pending |
| Day 5 | 2026-12-20 | Power BI star-schema model, DAX measures & formal metric definitions | Pending |
| Day 6 | 2026-12-21 | Interactive Power BI & HTML dashboard build with slicers | Pending |
| Day 7 | 2026-12-22 | End-to-end pipeline orchestration, full QA & final portfolio polish | Pending |

---

## Current Repository Structure

```text
Sales_analysis/
├── data/
│   └── raw/
│       ├── raw_customers.csv      # 495 raw customer rows (with duplicates, nulls, casing noise)
│       ├── raw_products.csv       # 34 raw product rows (with duplicates, missing costs, $ strings)
│       └── raw_sales.csv          # 5,330 raw transactions (mixed date formats, missing values, duplicates)
├── sql/
│   ├── 01_schema.sql              # MySQL 8.0 DDL for customer, product, sales tables
│   └── 02_verify_raw_counts.sql   # Sanity-check row count query
├── src/
│   ├── generate_raw_data.py       # Reproducible raw dataset generator
│   └── load_to_mysql.py           # Loads raw CSVs into MySQL `sales_analytics` database
├── PROJECT_SCHEDULE.md            # 7-day execution tracker
├── requirements.txt               # Python dependencies
└── README.md
```

---

## Day 1 Quick Start

```bash
pip install -r requirements.txt
python src/generate_raw_data.py
# Optional (when local MySQL server is running & env vars are configured):
python src/load_to_mysql.py
```
