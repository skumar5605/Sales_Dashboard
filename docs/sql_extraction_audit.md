# SQL Extraction & Raw Data Audit

- **Execution Engine:** `SQLite 3 mirror (from data/raw/*.csv)`
- **Join Query:** `sql/03_extract_joined_sales.sql`
- **Audit Query:** `sql/04_raw_kpi_checks.sql`
- **Extracted Joined Rows:** `5,330`
- **Extracted Columns:** `26`

## 1. Raw Table Row Counts & Duplicate Keys

| table_name | total_rows | distinct_keys | duplicate_key_rows |
| --- | --- | --- | --- |
| customer | 495 | 480 | 15 |
| product | 34 | 30 | 4 |
| sales | 5330 | 5200 | 130 |

## 2. Foreign Key Join Completeness

| missing_customer_match | missing_product_match |
| --- | --- |
| 0 | 0 |

## 3. Raw Sales Anomalies Identified Prior to Cleaning

| total_sales_rows | null_quantity_rows | negative_quantity_rows | null_discount_rows | region_override_rows |
| --- | --- | --- | --- | --- |
| 5330 | 89 | 32 | 211 | 271 |
