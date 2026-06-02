-- ============================================================
-- Sales Analytics ETL Pipeline - Database Schema
-- Author: Your Name
-- Description: Normalized schema for sales data warehouse
-- ============================================================

-- Create database
CREATE DATABASE IF NOT EXISTS sales_analytics;
USE sales_analytics;

-- ============================================================
-- DIMENSION TABLES (Lookup / Reference Data)
-- ============================================================

-- Dim: Customers
CREATE TABLE IF NOT EXISTS dim_customers (
    customer_id     INT AUTO_INCREMENT PRIMARY KEY,
    customer_name   VARCHAR(100) NOT NULL,
    customer_email  VARCHAR(150) UNIQUE NOT NULL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Dim: Products
CREATE TABLE IF NOT EXISTS dim_products (
    product_id      INT AUTO_INCREMENT PRIMARY KEY,
    product_name    VARCHAR(100) NOT NULL,
    category        VARCHAR(50)  NOT NULL,
    UNIQUE (product_name, category)
);

-- Dim: Salespersons
CREATE TABLE IF NOT EXISTS dim_salespersons (
    salesperson_id  INT AUTO_INCREMENT PRIMARY KEY,
    salesperson_name VARCHAR(100) NOT NULL UNIQUE
);

-- Dim: Regions
CREATE TABLE IF NOT EXISTS dim_regions (
    region_id       INT AUTO_INCREMENT PRIMARY KEY,
    region_name     VARCHAR(50) NOT NULL UNIQUE
);

-- ============================================================
-- FACT TABLE (Core Transactional Data)
-- ============================================================

CREATE TABLE IF NOT EXISTS fact_sales (
    sale_id         INT AUTO_INCREMENT PRIMARY KEY,
    order_id        INT NOT NULL UNIQUE,
    customer_id     INT NOT NULL,
    product_id      INT NOT NULL,
    salesperson_id  INT NOT NULL,
    region_id       INT NOT NULL,
    quantity        INT NOT NULL CHECK (quantity > 0),
    unit_price      DECIMAL(10, 2) NOT NULL CHECK (unit_price > 0),
    total_amount    DECIMAL(12, 2) GENERATED ALWAYS AS (quantity * unit_price) STORED,
    order_date      DATE NOT NULL,
    status          ENUM('Completed', 'Cancelled', 'Pending') NOT NULL DEFAULT 'Pending',
    loaded_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (customer_id)    REFERENCES dim_customers(customer_id),
    FOREIGN KEY (product_id)     REFERENCES dim_products(product_id),
    FOREIGN KEY (salesperson_id) REFERENCES dim_salespersons(salesperson_id),
    FOREIGN KEY (region_id)      REFERENCES dim_regions(region_id)
);

-- ============================================================
-- ETL AUDIT LOG TABLE
-- ============================================================

CREATE TABLE IF NOT EXISTS etl_audit_log (
    log_id          INT AUTO_INCREMENT PRIMARY KEY,
    pipeline_run    VARCHAR(50),
    stage           VARCHAR(50),
    records_input   INT,
    records_output  INT,
    records_skipped INT,
    status          ENUM('SUCCESS', 'FAILED', 'WARNING'),
    message         TEXT,
    run_timestamp   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- USEFUL VIEWS FOR REPORTING
-- ============================================================

-- View: Monthly Sales Summary
CREATE OR REPLACE VIEW vw_monthly_sales AS
SELECT
    DATE_FORMAT(fs.order_date, '%Y-%m') AS month,
    dp.category,
    dr.region_name,
    COUNT(fs.sale_id)           AS total_orders,
    SUM(fs.quantity)            AS total_units,
    SUM(fs.total_amount)        AS total_revenue,
    AVG(fs.total_amount)        AS avg_order_value
FROM fact_sales fs
JOIN dim_products    dp ON fs.product_id    = dp.product_id
JOIN dim_regions     dr ON fs.region_id     = dr.region_id
WHERE fs.status = 'Completed'
GROUP BY month, dp.category, dr.region_name;

-- View: Salesperson Performance
CREATE OR REPLACE VIEW vw_salesperson_performance AS
SELECT
    ds.salesperson_name,
    COUNT(fs.sale_id)       AS total_orders,
    SUM(fs.total_amount)    AS total_revenue,
    AVG(fs.total_amount)    AS avg_deal_size,
    SUM(CASE WHEN fs.status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_orders
FROM fact_sales fs
JOIN dim_salespersons ds ON fs.salesperson_id = ds.salesperson_id
GROUP BY ds.salesperson_name
ORDER BY total_revenue DESC;

-- View: Top Products
CREATE OR REPLACE VIEW vw_top_products AS
SELECT
    dp.product_name,
    dp.category,
    SUM(fs.quantity)        AS units_sold,
    SUM(fs.total_amount)    AS total_revenue,
    COUNT(DISTINCT fs.customer_id) AS unique_customers
FROM fact_sales fs
JOIN dim_products dp ON fs.product_id = dp.product_id
WHERE fs.status = 'Completed'
GROUP BY dp.product_name, dp.category
ORDER BY total_revenue DESC;

-- ============================================================
-- STORED PROCEDURES
-- ============================================================

DELIMITER $$

-- Procedure: Get sales report for a given date range
CREATE PROCEDURE IF NOT EXISTS sp_sales_report(
    IN p_start_date DATE,
    IN p_end_date   DATE
)
BEGIN
    SELECT
        fs.order_id,
        dc.customer_name,
        dp.product_name,
        dp.category,
        dr.region_name,
        ds.salesperson_name,
        fs.quantity,
        fs.unit_price,
        fs.total_amount,
        fs.order_date,
        fs.status
    FROM fact_sales fs
    JOIN dim_customers    dc ON fs.customer_id    = dc.customer_id
    JOIN dim_products     dp ON fs.product_id     = dp.product_id
    JOIN dim_regions      dr ON fs.region_id      = dr.region_id
    JOIN dim_salespersons ds ON fs.salesperson_id = ds.salesperson_id
    WHERE fs.order_date BETWEEN p_start_date AND p_end_date
    ORDER BY fs.order_date;
END$$

-- Procedure: Revenue by region
CREATE PROCEDURE IF NOT EXISTS sp_revenue_by_region()
BEGIN
    SELECT
        dr.region_name,
        COUNT(fs.sale_id)    AS total_orders,
        SUM(fs.total_amount) AS total_revenue
    FROM fact_sales fs
    JOIN dim_regions dr ON fs.region_id = dr.region_id
    WHERE fs.status = 'Completed'
    GROUP BY dr.region_name
    ORDER BY total_revenue DESC;
END$$

DELIMITER ;
