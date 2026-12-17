-- ============================================================================
-- Day 2: Raw SQL Data Quality & Join Integrity Checks
-- Audits row counts, duplicate keys, orphan foreign keys, and null fields
-- across sales, product, and customer before Pandas cleaning.
-- Compatible with MySQL 8.0+ and SQLite 3.25+.
-- ============================================================================

-- 1. Table row counts vs distinct business keys
SELECT
    'customer' AS table_name,
    COUNT(*) AS total_rows,
    COUNT(DISTINCT customer_id) AS distinct_keys,
    COUNT(*) - COUNT(DISTINCT customer_id) AS duplicate_key_rows
FROM customer
UNION ALL
SELECT
    'product' AS table_name,
    COUNT(*) AS total_rows,
    COUNT(DISTINCT product_id) AS distinct_keys,
    COUNT(*) - COUNT(DISTINCT product_id) AS duplicate_key_rows
FROM product
UNION ALL
SELECT
    'sales' AS table_name,
    COUNT(*) AS total_rows,
    COUNT(DISTINCT transaction_id) AS distinct_keys,
    COUNT(*) - COUNT(DISTINCT transaction_id) AS duplicate_key_rows
FROM sales;

-- 2. Orphan foreign key check on sales
SELECT
    SUM(CASE WHEN c.customer_id IS NULL THEN 1 ELSE 0 END) AS missing_customer_match,
    SUM(CASE WHEN p.product_id IS NULL THEN 1 ELSE 0 END) AS missing_product_match
FROM sales s
LEFT JOIN (SELECT DISTINCT customer_id FROM customer) c
    ON s.customer_id = c.customer_id
LEFT JOIN (SELECT DISTINCT product_id FROM product) p
    ON s.product_id = p.product_id;

-- 3. Null & negative anomaly counts in raw sales
SELECT
    COUNT(*) AS total_sales_rows,
    SUM(CASE WHEN quantity IS NULL THEN 1 ELSE 0 END) AS null_quantity_rows,
    SUM(CASE WHEN quantity < 0 THEN 1 ELSE 0 END) AS negative_quantity_rows,
    SUM(CASE WHEN discount_raw IS NULL OR TRIM(discount_raw) = '' THEN 1 ELSE 0 END) AS null_discount_rows,
    SUM(CASE WHEN region_override IS NOT NULL AND TRIM(region_override) <> '' THEN 1 ELSE 0 END) AS region_override_rows
FROM sales;
