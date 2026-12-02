-- =============================================================================
-- SHOPPULSE SQL ANALYTICS: BEGINNER QUERIES (Q01 - Q11)
-- Concepts: SELECT, WHERE, ORDER BY, GROUP BY, COUNT, SUM, AVG, DISTINCT
-- Compatible with PostgreSQL 14+
-- =============================================================================

-- [Q01]
-- Business Question: What is the overall scale of ShopPulse operations (total customers, products, orders, and gross merchandise value)?
-- Explanation: Aggregates row counts across the orders table and sums total_amount for non-cancelled orders to establish baseline platform GMV and order volume.
SELECT
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT customer_id) AS ordering_customers,
    ROUND(SUM(total_amount), 2) AS gross_order_value_inr,
    ROUND(AVG(total_amount), 2) AS overall_avg_order_value_inr
FROM orders;

-- [Q02]
-- Business Question: How are orders distributed across different order statuses, and what share of total order value does each status represent?
-- Explanation: Uses GROUP BY on order_status with COUNT and SUM to quantify delivered, returned, cancelled, and in-flight orders.
SELECT
    order_status,
    COUNT(*) AS order_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 2) AS order_share_pct,
    ROUND(SUM(total_amount), 2) AS total_amount_inr,
    ROUND(AVG(total_amount), 2) AS avg_order_value_inr
FROM orders
GROUP BY order_status
ORDER BY order_count DESC;

-- [Q03]
-- Business Question: What is the customer distribution across customer segments and age groups?
-- Explanation: Groups the customers dimension by customer_segment to understand the addressable base across Mass Market, Value Seeker, Prime Member, and Affluent tiers.
SELECT
    customer_segment,
    COUNT(DISTINCT customer_id) AS customer_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM customers), 2) AS segment_share_pct
FROM customers
GROUP BY customer_segment
ORDER BY customer_count DESC;

-- [Q04]
-- Business Question: Which Indian states have the largest registered customer bases?
-- Explanation: Aggregates distinct customers by state and sorts descending to identify key regional demand hubs.
SELECT
    state,
    COUNT(DISTINCT customer_id) AS registered_customers,
    COUNT(DISTINCT city) AS cities_covered
FROM customers
GROUP BY state
ORDER BY registered_customers DESC
LIMIT 10;

-- [Q05]
-- Business Question: How many products and brands exist in each product category, and what is the average selling price?
-- Explanation: Profiles the product catalog by category using COUNT, COUNT(DISTINCT brand), AVG, MIN, and MAX selling prices.
SELECT
    category,
    COUNT(*) AS sku_count,
    COUNT(DISTINCT brand) AS distinct_brands,
    ROUND(AVG(selling_price), 2) AS avg_selling_price_inr,
    ROUND(MIN(selling_price), 2) AS min_price_inr,
    ROUND(MAX(selling_price), 2) AS max_price_inr
FROM products
GROUP BY category
ORDER BY sku_count DESC;

-- [Q06]
-- Business Question: Which payment methods are most frequently used by customers at checkout?
-- Explanation: Summarizes checkout preference across UPI, COD, Cards, Net Banking, and Wallets from the orders table.
SELECT
    payment_method,
    COUNT(*) AS order_count,
    ROUND(SUM(total_amount), 2) AS gross_value_inr,
    ROUND(AVG(total_amount), 2) AS avg_ticket_size_inr
FROM orders
GROUP BY payment_method
ORDER BY order_count DESC;

-- [Q07]
-- Business Question: What are the top 10 highest-priced SKUs in the ShopPulse catalog?
-- Explanation: Filters and sorts products by selling_price descending to inspect the premium SKU assortment.
SELECT
    product_id,
    product_name,
    category,
    brand,
    selling_price,
    cost_price,
    ROUND((selling_price - cost_price) * 100.0 / selling_price, 2) AS gross_margin_pct
FROM products
ORDER BY selling_price DESC
LIMIT 10;

-- [Q08]
-- Business Question: What are the primary reasons customers return items, and what is the total refund impact per reason?
-- Explanation: Groups the returns table by return_reason to quantify return volume and INR refund exposure.
SELECT
    return_reason,
    COUNT(*) AS return_count,
    ROUND(SUM(refund_amount), 2) AS total_refund_inr,
    ROUND(AVG(refund_amount), 2) AS avg_refund_inr
FROM returns
GROUP BY return_reason
ORDER BY return_count DESC;

-- [Q09]
-- Business Question: What is the payment transaction outcome breakdown (Success, Failed, Pending, Refunded)?
-- Explanation: Counts payment attempts by payment_status to monitor checkout gateway reliability and refund load.
SELECT
    payment_status,
    COUNT(*) AS transaction_count,
    ROUND(SUM(payment_amount), 2) AS total_payment_volume_inr
FROM payments
GROUP BY payment_status
ORDER BY transaction_count DESC;

-- [Q10]
-- Business Question: How are shipments distributed across delivery statuses?
-- Explanation: Summarizes delivery outcomes across Delivered, Delayed, Cancelled, Failed Delivery, and In Transit.
SELECT
    delivery_status,
    COUNT(*) AS shipment_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM deliveries), 2) AS share_pct
FROM deliveries
GROUP BY delivery_status
ORDER BY shipment_count DESC;

-- [Q11]
-- Business Question: Which high-value orders exceeded ₹50,000 in 2025 and were successfully delivered?
-- Explanation: Uses WHERE filtering on order_date, order_status, and total_amount to isolate top-ticket fulfilled transactions in 2025.
SELECT
    order_id,
    customer_id,
    order_date,
    payment_method,
    total_amount
FROM orders
WHERE order_date >= DATE '2025-01-01'
  AND order_status = 'Delivered'
  AND total_amount > 50000
ORDER BY total_amount DESC
LIMIT 15;
