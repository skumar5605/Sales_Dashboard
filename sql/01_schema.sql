-- ============================================================================
-- Day 1: MySQL 8.0 Schema for Sales Performance Analytics Dashboard
-- Tables: customer, product, sales
-- Note: Raw operational columns intentionally permit dirty formats (strings for
-- raw dates/prices, nullable fields) so SQL joins extract raw data and Pandas
-- handles cleaning, deduplication, and standardization on Day 3.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS sales_analytics
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE sales_analytics;

DROP TABLE IF EXISTS sales;
DROP TABLE IF EXISTS product;
DROP TABLE IF EXISTS customer;

CREATE TABLE customer (
    record_id       INT AUTO_INCREMENT PRIMARY KEY,
    customer_id     VARCHAR(20)  NOT NULL,
    customer_name   VARCHAR(120) NULL,
    email           VARCHAR(150) NULL,
    segment         VARCHAR(50)  NULL,
    region          VARCHAR(50)  NULL,
    city            VARCHAR(80)  NULL,
    state           VARCHAR(80)  NULL,
    signup_date_raw VARCHAR(30)  NULL,
    INDEX idx_customer_id (customer_id)
) ENGINE=InnoDB;

CREATE TABLE product (
    record_id      INT AUTO_INCREMENT PRIMARY KEY,
    product_id     VARCHAR(20)  NOT NULL,
    product_name   VARCHAR(150) NULL,
    category       VARCHAR(80)  NULL,
    sub_category   VARCHAR(80)  NULL,
    unit_price_raw VARCHAR(30)  NULL,
    unit_cost_raw  VARCHAR(30)  NULL,
    supplier       VARCHAR(100) NULL,
    INDEX idx_product_id (product_id)
) ENGINE=InnoDB;

CREATE TABLE sales (
    record_id        INT AUTO_INCREMENT PRIMARY KEY,
    transaction_id   VARCHAR(25) NOT NULL,
    order_id         VARCHAR(25) NOT NULL,
    order_date_raw   VARCHAR(30) NULL,
    ship_date_raw    VARCHAR(30) NULL,
    customer_id      VARCHAR(20) NULL,
    product_id       VARCHAR(20) NULL,
    quantity         DECIMAL(10, 2) NULL,
    unit_price_raw   VARCHAR(30) NULL,
    discount_raw     VARCHAR(30) NULL,
    sales_channel    VARCHAR(40) NULL,
    payment_method   VARCHAR(40) NULL,
    region_override  VARCHAR(50) NULL,
    INDEX idx_sales_tx (transaction_id),
    INDEX idx_sales_customer (customer_id),
    INDEX idx_sales_product (product_id)
) ENGINE=InnoDB;
