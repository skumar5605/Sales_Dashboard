-- ============================================================================
-- Day 1: Raw Table Verification Queries
-- ============================================================================

USE sales_analytics;

SELECT 'customer' AS table_name, COUNT(*) AS raw_row_count FROM customer
UNION ALL
SELECT 'product' AS table_name, COUNT(*) AS raw_row_count FROM product
UNION ALL
SELECT 'sales' AS table_name, COUNT(*) AS raw_row_count FROM sales;
