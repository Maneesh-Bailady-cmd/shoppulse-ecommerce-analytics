-- =============================================================================
-- SHOPPULSE: E-Commerce Business Intelligence & Customer Analytics Platform
-- PostgreSQL Database Schema (3NF Relational Model)
-- =============================================================================

-- Drop tables in reverse dependency order for clean re-runs
DROP TABLE IF EXISTS returns CASCADE;
DROP TABLE IF EXISTS deliveries CASCADE;
DROP TABLE IF EXISTS payments CASCADE;
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS customers CASCADE;

-- =============================================================================
-- 1. CUSTOMERS DIMENSION
-- =============================================================================
CREATE TABLE customers (
    customer_id        VARCHAR(20)  PRIMARY KEY,
    customer_name      VARCHAR(120) NOT NULL,
    age_group          VARCHAR(20)  NOT NULL CHECK (age_group IN ('18-24', '25-34', '35-44', '45-54', '55+')),
    city               VARCHAR(80)  NOT NULL,
    state              VARCHAR(80)  NOT NULL,
    registration_date  DATE         NOT NULL,
    customer_segment   VARCHAR(30)  NOT NULL CHECK (customer_segment IN ('Mass Market', 'Value Seeker', 'Prime Member', 'Affluent'))
);

-- =============================================================================
-- 2. PRODUCTS DIMENSION
-- =============================================================================
CREATE TABLE products (
    product_id     VARCHAR(20)    PRIMARY KEY,
    product_name   VARCHAR(200)   NOT NULL,
    category       VARCHAR(80)    NOT NULL,
    subcategory    VARCHAR(80)    NOT NULL,
    brand          VARCHAR(80)    NOT NULL,
    selling_price  NUMERIC(12, 2) NOT NULL CHECK (selling_price > 0),
    cost_price     NUMERIC(12, 2) NOT NULL CHECK (cost_price > 0 AND cost_price < selling_price)
);

-- =============================================================================
-- 3. ORDERS FACT HEADER
-- =============================================================================
CREATE TABLE orders (
    order_id        VARCHAR(20)    PRIMARY KEY,
    customer_id     VARCHAR(20)    NOT NULL REFERENCES customers(customer_id) ON DELETE RESTRICT,
    order_date      DATE           NOT NULL,
    order_status    VARCHAR(30)    NOT NULL CHECK (order_status IN ('Delivered', 'Cancelled', 'Returned', 'Shipped', 'Processing')),
    payment_method  VARCHAR(30)    NOT NULL CHECK (payment_method IN ('UPI', 'COD', 'Credit Card', 'Debit Card', 'Net Banking', 'Wallet')),
    total_amount    NUMERIC(12, 2) NOT NULL CHECK (total_amount >= 0)
);

-- =============================================================================
-- 4. ORDER ITEMS FACT LINE-ITEMS
-- =============================================================================
CREATE TABLE order_items (
    order_item_id  VARCHAR(24)    PRIMARY KEY,
    order_id       VARCHAR(20)    NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    product_id     VARCHAR(20)    NOT NULL REFERENCES products(product_id) ON DELETE RESTRICT,
    quantity       INTEGER        NOT NULL CHECK (quantity > 0),
    unit_price     NUMERIC(12, 2) NOT NULL CHECK (unit_price > 0),
    discount       NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (discount >= 0)
);

-- =============================================================================
-- 5. PAYMENTS FACT
-- =============================================================================
CREATE TABLE payments (
    payment_id      VARCHAR(24)    PRIMARY KEY,
    order_id        VARCHAR(20)    NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    payment_method  VARCHAR(30)    NOT NULL CHECK (payment_method IN ('UPI', 'COD', 'Credit Card', 'Debit Card', 'Net Banking', 'Wallet')),
    payment_status  VARCHAR(20)    NOT NULL CHECK (payment_status IN ('Success', 'Failed', 'Pending', 'Refunded')),
    payment_amount  NUMERIC(12, 2) NOT NULL CHECK (payment_amount >= 0)
);

-- =============================================================================
-- 6. DELIVERIES FACT
-- =============================================================================
CREATE TABLE deliveries (
    delivery_id              VARCHAR(24) PRIMARY KEY,
    order_id                 VARCHAR(20) NOT NULL UNIQUE REFERENCES orders(order_id) ON DELETE CASCADE,
    dispatch_date            DATE,
    estimated_delivery_date  DATE        NOT NULL,
    actual_delivery_date     DATE,
    delivery_status          VARCHAR(30) NOT NULL CHECK (delivery_status IN ('Delivered', 'Delayed', 'In Transit', 'Cancelled', 'Failed Delivery')),
    CONSTRAINT chk_delivery_dates CHECK (
        actual_delivery_date IS NULL
        OR dispatch_date IS NULL
        OR actual_delivery_date >= dispatch_date
    )
);

-- =============================================================================
-- 7. RETURNS FACT
-- =============================================================================
CREATE TABLE returns (
    return_id      VARCHAR(24)    PRIMARY KEY,
    order_item_id  VARCHAR(24)    NOT NULL UNIQUE REFERENCES order_items(order_item_id) ON DELETE CASCADE,
    return_date    DATE           NOT NULL,
    return_reason  VARCHAR(80)    NOT NULL,
    refund_amount  NUMERIC(12, 2) NOT NULL CHECK (refund_amount >= 0)
);

-- =============================================================================
-- ANALYTICAL INDEXES FOR QUERY PERFORMANCE
-- =============================================================================
CREATE INDEX idx_customers_state_city   ON customers(state, city);
CREATE INDEX idx_customers_segment      ON customers(customer_segment);
CREATE INDEX idx_products_category      ON products(category, subcategory);
CREATE INDEX idx_orders_customer_date   ON orders(customer_id, order_date);
CREATE INDEX idx_orders_date_status     ON orders(order_date, order_status);
CREATE INDEX idx_order_items_order_id   ON order_items(order_id);
CREATE INDEX idx_order_items_product_id ON order_items(product_id);
CREATE INDEX idx_payments_order_status  ON payments(order_id, payment_status);
CREATE INDEX idx_deliveries_status      ON deliveries(delivery_status);
CREATE INDEX idx_returns_reason         ON returns(return_reason);
