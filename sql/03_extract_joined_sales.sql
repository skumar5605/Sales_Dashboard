-- ============================================================================
-- Day 2: Multi-Table SQL Extraction (sales + product + customer)
-- Joins operational tables while preventing dimension fan-out on duplicate
-- customer_id / product_id records; preserves raw transaction rows and
-- messy formatting for Pandas cleaning and deduplication.
-- Compatible with MySQL 8.0+ and SQLite 3.25+.
-- ============================================================================

WITH dedup_customer AS (
    SELECT
        customer_id,
        customer_name,
        email,
        segment,
        region,
        city,
        state,
        signup_date_raw
    FROM (
        SELECT
            c.*,
            ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY record_id ASC) AS rn
        FROM customer c
    ) ranked_c
    WHERE rn = 1
),
dedup_product AS (
    SELECT
        product_id,
        product_name,
        category,
        sub_category,
        unit_price_raw,
        unit_cost_raw,
        supplier
    FROM (
        SELECT
            p.*,
            ROW_NUMBER() OVER (PARTITION BY product_id ORDER BY record_id ASC) AS rn
        FROM product p
    ) ranked_p
    WHERE rn = 1
)
SELECT
    s.record_id            AS sales_record_id,
    s.transaction_id,
    s.order_id,
    s.order_date_raw,
    s.ship_date_raw,
    s.customer_id,
    c.customer_name,
    c.email                AS customer_email,
    c.segment              AS customer_segment,
    c.region               AS customer_region,
    c.city                 AS customer_city,
    c.state                AS customer_state,
    c.signup_date_raw,
    s.product_id,
    p.product_name,
    p.category,
    p.sub_category,
    p.unit_price_raw       AS catalog_unit_price_raw,
    p.unit_cost_raw,
    p.supplier,
    s.quantity,
    s.unit_price_raw       AS sale_unit_price_raw,
    s.discount_raw,
    s.sales_channel,
    s.payment_method,
    s.region_override
FROM sales s
LEFT JOIN dedup_customer c
    ON s.customer_id = c.customer_id
LEFT JOIN dedup_product p
    ON s.product_id = p.product_id
ORDER BY s.record_id ASC;
