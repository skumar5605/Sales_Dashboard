# Data Quality & Pandas Cleaning Report

Summary of data anomalies detected in `data/interim/joined_sales_raw.csv` and resolved in `src/clean_data.py`.

## 1. Cleaning & Standardization Audit

| Check / Anomaly | Count Handled | Resolution Strategy |
| --- | ---: | --- |
| Raw joined input rows | 5,330 | Extracted via `sql/03_extract_joined_sales.sql` |
| Duplicate `transaction_id` rows removed | 130 | Kept earliest `sales_record_id` per `transaction_id` |
| Missing `customer_email` | 428 | Filled with `not_provided@example.com` and lowercased |
| Missing `customer_region` | 119 | Imputed via `(city, state)` mapping from valid records |
| Explicit `region_override` applied | 264 | Derived `sales_region` preferring normalized override |
| Missing `unit_cost` | 265 | Imputed from category median cost-to-price ratio |
| Missing `discount_raw` | 205 | Imputed as `0.00` (no discount); parsed `%` and decimals |
| Negative `quantity` sign flips | 31 | Converted erroneous negative values via `abs(quantity)` |
| Missing `quantity` | 87 | Imputed with product-level median quantity (`>= 1`) |
| Unparsed dates after standardization | 0 | Normalized mixed date formats to ISO `YYYY-MM-DD` |

## 2. Cleaned Star-Schema Outputs

| Output File | Rows | Purpose |
| --- | ---: | --- |
| `data/cleaned/sales_cleaned.csv` | 5,200 | Full cleaned flat table for Python EDA |
| `data/cleaned/fact_sales.csv` | 5,200 | Fact table for Power BI star schema |
| `data/cleaned/dim_customer.csv` | 480 | Deduplicated customer dimension |
| `data/cleaned/dim_product.csv` | 30 | Deduplicated product dimension |
| `data/cleaned/dim_date.csv` | 1,065 | Continuous calendar table for time-intelligence DAX |

## 3. Financial Baseline Totals (Post-Cleaning)

- **Total Net Sales (Revenue):** `$4,424,112.72`
- **Total Profit:** `$1,224,777.82`
