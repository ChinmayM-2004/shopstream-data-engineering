
CREATE DATABASE IF NOT EXISTS shopstream_dw
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE shopstream_dw;

-- ==========================================
-- 1. DIMENSION TABLES
-- ==========================================

-- Customer dimension
CREATE TABLE IF NOT EXISTS dim_customer (
    customer_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id VARCHAR(20) NOT NULL,
    customer_name VARCHAR(150),
    email VARCHAR(255),
    phone VARCHAR(25),
    gender VARCHAR(30),
    city VARCHAR(100),
    state VARCHAR(100),
    pincode VARCHAR(15),
    signup_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_customer_id (customer_id)
) ENGINE=InnoDB;


-- Product dimension
CREATE TABLE IF NOT EXISTS dim_product (
    product_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    product_id VARCHAR(20) NOT NULL,
    product_name VARCHAR(255),
    brand VARCHAR(100),
    category VARCHAR(100),
    price DECIMAL(12,2),
    stock_quantity INT,
    product_created_at DATETIME,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_product_id (product_id)
) ENGINE=InnoDB;


-- Date dimension
CREATE TABLE IF NOT EXISTS dim_date (
    date_key INT PRIMARY KEY,
    full_date DATE NOT NULL,
    day INT,
    month INT,
    month_name VARCHAR(20),
    quarter INT,
    year INT,
    day_of_week VARCHAR(20),
    week_of_year INT,
    is_weekend BOOLEAN,
    UNIQUE KEY uk_full_date (full_date)
) ENGINE=InnoDB;


-- Payment method dimension
CREATE TABLE IF NOT EXISTS dim_payment_method (
    payment_method_key INT AUTO_INCREMENT PRIMARY KEY,
    payment_method VARCHAR(100) NOT NULL,
    UNIQUE KEY uk_payment_method (payment_method)
) ENGINE=InnoDB;


-- Device dimension
CREATE TABLE IF NOT EXISTS dim_device (
    device_key INT AUTO_INCREMENT PRIMARY KEY,
    device_type VARCHAR(50) NOT NULL,
    UNIQUE KEY uk_device_type (device_type)
) ENGINE=InnoDB;


-- Event type dimension
CREATE TABLE IF NOT EXISTS dim_event_type (
    event_type_key INT AUTO_INCREMENT PRIMARY KEY,
    event_type VARCHAR(100) NOT NULL,
    UNIQUE KEY uk_event_type (event_type)
) ENGINE=InnoDB;


-- ==========================================
-- 2. FACT TABLES
-- ==========================================

-- Orders fact: one row per order
CREATE TABLE IF NOT EXISTS fact_orders (
    order_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_id VARCHAR(30) NOT NULL,
    customer_key BIGINT,
    customer_id VARCHAR(20),
    order_date_key INT,
    order_date DATETIME,
    order_status VARCHAR(50),
    subtotal DECIMAL(12,2),
    discount_amount DECIMAL(12,2),
    shipping_fee DECIMAL(12,2),
    total_amount DECIMAL(12,2),
    updated_at DATETIME,

    UNIQUE KEY uk_order_id (order_id),
    INDEX idx_order_date (order_date_key),
    INDEX idx_order_customer (customer_key),

    CONSTRAINT fk_orders_customer
        FOREIGN KEY (customer_key)
        REFERENCES dim_customer(customer_key),

    CONSTRAINT fk_orders_date
        FOREIGN KEY (order_date_key)
        REFERENCES dim_date(date_key)
) ENGINE=InnoDB;


-- Order items fact: one row per order item
CREATE TABLE IF NOT EXISTS fact_order_items (
    order_item_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_item_id VARCHAR(30) NOT NULL,
    order_id VARCHAR(30) NOT NULL,
    customer_key BIGINT,
    product_key BIGINT,
    order_date_key INT,
    quantity INT,
    unit_price DECIMAL(12,2),
    item_total DECIMAL(12,2),

    UNIQUE KEY uk_order_item_id (order_item_id),
    INDEX idx_items_order (order_id),
    INDEX idx_items_product (product_key),
    INDEX idx_items_date (order_date_key),

    CONSTRAINT fk_items_customer
        FOREIGN KEY (customer_key)
        REFERENCES dim_customer(customer_key),

    CONSTRAINT fk_items_product
        FOREIGN KEY (product_key)
        REFERENCES dim_product(product_key),

    CONSTRAINT fk_items_date
        FOREIGN KEY (order_date_key)
        REFERENCES dim_date(date_key)
) ENGINE=InnoDB;


-- Payments fact: one row per payment transaction
CREATE TABLE IF NOT EXISTS fact_payments (
    payment_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    payment_id VARCHAR(30) NOT NULL,
    order_id VARCHAR(30) NOT NULL,
    payment_method_key INT,
    payment_date_key INT,
    payment_date DATETIME,
    payment_status VARCHAR(50),
    amount DECIMAL(12,2),

    UNIQUE KEY uk_payment_id (payment_id),
    INDEX idx_payment_order (order_id),
    INDEX idx_payment_date (payment_date_key),

    CONSTRAINT fk_payments_method
        FOREIGN KEY (payment_method_key)
        REFERENCES dim_payment_method(payment_method_key),

    CONSTRAINT fk_payments_date
        FOREIGN KEY (payment_date_key)
        REFERENCES dim_date(date_key)
) ENGINE=InnoDB;


-- Clickstream fact: one row per user activity event
CREATE TABLE IF NOT EXISTS fact_clickstream (
    clickstream_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    event_id VARCHAR(50) NOT NULL,
    customer_key BIGINT,
    product_key BIGINT,
    device_key INT,
    event_type_key INT,
    event_date_key INT,
    session_id VARCHAR(100),
    event_timestamp DATETIME(6),
    page_url VARCHAR(500),
    search_query VARCHAR(255),
    quantity INT,
    kafka_topic VARCHAR(150),
    kafka_partition INT,
    kafka_offset BIGINT,
    ingestion_timestamp DATETIME(6),

    UNIQUE KEY uk_event_id (event_id),
    INDEX idx_click_customer (customer_key),
    INDEX idx_click_product (product_key),
    INDEX idx_click_date (event_date_key),
    INDEX idx_click_session (session_id),

    CONSTRAINT fk_click_customer
        FOREIGN KEY (customer_key)
        REFERENCES dim_customer(customer_key),

    CONSTRAINT fk_click_product
        FOREIGN KEY (product_key)
        REFERENCES dim_product(product_key),

    CONSTRAINT fk_click_device
        FOREIGN KEY (device_key)
        REFERENCES dim_device(device_key),

    CONSTRAINT fk_click_event_type
        FOREIGN KEY (event_type_key)
        REFERENCES dim_event_type(event_type_key),

    CONSTRAINT fk_click_date
        FOREIGN KEY (event_date_key)
        REFERENCES dim_date(date_key)
) ENGINE=InnoDB;
