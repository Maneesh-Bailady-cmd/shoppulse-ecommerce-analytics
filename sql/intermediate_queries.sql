-- =============================================================================
-- SHOPPULSE SQL ANALYTICS: INTERMEDIATE QUERIES (Q12 - Q22)
-- Concepts: INNER JOIN, LEFT JOIN, CASE WHEN, HAVING, Subqueries, Date Functions
-- Compatible with PostgreSQL 14+
-- =============================================================================

-- [Q12]
-- Business Question: Which product categories generate the highest net realized revenue, gross profit, and profit margin (excluding cancelled orders)?
-- Explanation: Joins order_items, orders, and products; excludes cancelled orders; computes realized line revenue, COGS, and margin percentage per category.
SELECT
    p.category,
    COUNT(DISTINCT o.order_id) AS active_orders,
    SUM(oi.quantity) AS units_sold,
    ROUND(SUM(oi.quantity * oi.unit_price - oi.discount), 2) AS net_revenue_inr,
    ROUND(SUM((oi.quantity * oi.unit_price - oi.discount) - (oi.quantity * p.cost_price)), 2) AS gross_profit_inr,
    ROUND(
        SUM((oi.quantity * oi.unit_price - oi.discount) - (oi.quantity * p.cost_price)) * 100.0
        / NULLIF(SUM(oi.quantity * oi.unit_price - oi.discount), 0),
        2
    ) AS gross_margin_pct
FROM order_items oi
INNER JOIN orders o ON oi.order_id = o.order_id
INNER JOIN products p ON oi.product_id = p.product_id
WHERE o.order_status IN ('Delivered', 'Returned', 'Shipped', 'Processing')
GROUP BY p.category
ORDER BY net_revenue_inr DESC;

-- [Q13]
-- Business Question: How does the order cancellation rate compare between COD and Prepaid payment methods?
-- Explanation: Uses CASE WHEN to classify orders into COD vs Prepaid and calculates cancellation count and percentage for each mode.
SELECT
    CASE
        WHEN payment_method = 'COD' THEN 'Cash on Delivery (COD)'
        ELSE 'Prepaid (Digital)'
    END AS payment_channel,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
    ROUND(
        SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
        2
    ) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN order_status = 'Delivered' THEN total_amount ELSE 0 END), 2) AS delivered_revenue_inr
FROM orders
GROUP BY CASE WHEN payment_method = 'COD' THEN 'Cash on Delivery (COD)' ELSE 'Prepaid (Digital)' END
ORDER BY cancellation_rate_pct DESC;

-- [Q14]
-- Business Question: Which states exhibit the highest cancellation rates and average order values (for states with >= 500 orders)?
-- Explanation: Joins orders with customers and applies HAVING to filter statistically meaningful states, exposing regional cancellation hotspots.
SELECT
    c.state,
    COUNT(o.order_id) AS total_orders,
    SUM(CASE WHEN o.order_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
    ROUND(SUM(CASE WHEN o.order_status = 'Cancelled' THEN 1 ELSE 0 END) * 100.0 / COUNT(o.order_id), 2) AS cancellation_rate_pct,
    ROUND(AVG(o.total_amount), 2) AS avg_order_value_inr
FROM orders o
INNER JOIN customers c ON o.customer_id = c.customer_id
GROUP BY c.state
HAVING COUNT(o.order_id) >= 500
ORDER BY cancellation_rate_pct DESC;

-- [Q15]
-- Business Question: What are the top 10 bestselling products by realized revenue, and what is their return rate?
-- Explanation: Uses LEFT JOIN to returns so products with zero returns are preserved, computing units sold, revenue, and item return percentage.
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(oi.quantity) AS units_sold,
    ROUND(SUM(oi.quantity * oi.unit_price - oi.discount), 2) AS net_revenue_inr,
    COUNT(r.return_id) AS returned_line_items,
    ROUND(COUNT(r.return_id) * 100.0 / NULLIF(COUNT(oi.order_item_id), 0), 2) AS item_return_rate_pct
FROM order_items oi
INNER JOIN orders o ON oi.order_id = o.order_id
INNER JOIN products p ON oi.product_id = p.product_id
LEFT JOIN returns r ON oi.order_item_id = r.order_item_id
WHERE o.order_status <> 'Cancelled'
GROUP BY p.product_id, p.product_name, p.category
ORDER BY net_revenue_inr DESC
LIMIT 10;

-- [Q16]
-- Business Question: Which subcategories have high sales volume (>= 1,000 items) AND high return rates (> 10%)?
-- Explanation: Uses LEFT JOIN with returns and HAVING filters to surface operationally costly subcategories suffering heavy reverse-logistics leakage.
SELECT
    p.category,
    p.subcategory,
    COUNT(oi.order_item_id) AS line_items_sold,
    COUNT(r.return_id) AS returned_items,
    ROUND(COUNT(r.return_id) * 100.0 / COUNT(oi.order_item_id), 2) AS return_rate_pct,
    ROUND(COALESCE(SUM(r.refund_amount), 0), 2) AS total_refund_inr
FROM order_items oi
INNER JOIN orders o ON oi.order_id = o.order_id
INNER JOIN products p ON oi.product_id = p.product_id
LEFT JOIN returns r ON oi.order_item_id = r.order_item_id
WHERE o.order_status IN ('Delivered', 'Returned')
GROUP BY p.category, p.subcategory
HAVING COUNT(oi.order_item_id) >= 1000
   AND (COUNT(r.return_id) * 100.0 / COUNT(oi.order_item_id)) > 10.0
ORDER BY return_rate_pct DESC;

-- [Q17]
-- Business Question: What is the payment success rate vs failure rate across each digital and COD payment method?
-- Explanation: Aggregates the payments table using CASE WHEN buckets to measure gateway reliability by payment method.
SELECT
    payment_method,
    COUNT(*) AS total_attempts,
    SUM(CASE WHEN payment_status = 'Success' THEN 1 ELSE 0 END) AS successful_txns,
    SUM(CASE WHEN payment_status = 'Failed' THEN 1 ELSE 0 END) AS failed_txns,
    SUM(CASE WHEN payment_status = 'Refunded' THEN 1 ELSE 0 END) AS refunded_txns,
    ROUND(SUM(CASE WHEN payment_status = 'Success' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS success_rate_pct,
    ROUND(SUM(CASE WHEN payment_status = 'Failed' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS failure_rate_pct
FROM payments
GROUP BY payment_method
ORDER BY total_attempts DESC;

-- [Q18]
-- Business Question: How does delivery performance (average delivery days and delayed delivery %) vary across cities?
-- Explanation: Joins deliveries, orders, and customers; uses date subtraction to calculate actual transit duration and SLA delay rate per city.
SELECT
    c.city,
    c.state,
    COUNT(*) AS fulfilled_deliveries,
    ROUND(AVG(d.actual_delivery_date - o.order_date), 2) AS avg_delivery_days,
    SUM(CASE WHEN d.delivery_status = 'Delayed' THEN 1 ELSE 0 END) AS delayed_orders,
    ROUND(SUM(CASE WHEN d.delivery_status = 'Delayed' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS delay_rate_pct
FROM deliveries d
INNER JOIN orders o ON d.order_id = o.order_id
INNER JOIN customers c ON o.customer_id = c.customer_id
WHERE d.actual_delivery_date IS NOT NULL
GROUP BY c.city, c.state
ORDER BY avg_delivery_days DESC
LIMIT 15;

-- [Q19]
-- Business Question: How do discount depth tiers affect average order item quantity, revenue, and gross profit margin?
-- Explanation: Uses CASE WHEN to segment line items into discount depth buckets (0%, 1-10%, 11-20%, >20%) to evaluate promo margin erosion.
SELECT
    CASE
        WHEN oi.discount = 0 THEN '0% (Full Price)'
        WHEN (oi.discount / NULLIF(oi.quantity * oi.unit_price, 0)) <= 0.10 THEN '1% - 10% Discount'
        WHEN (oi.discount / NULLIF(oi.quantity * oi.unit_price, 0)) <= 0.20 THEN '11% - 20% Discount'
        ELSE '> 20% Deep Discount'
    END AS discount_band,
    COUNT(*) AS line_items,
    ROUND(AVG(oi.quantity), 3) AS avg_units_per_line,
    ROUND(SUM(oi.quantity * oi.unit_price - oi.discount), 2) AS net_revenue_inr,
    ROUND(
        SUM((oi.quantity * oi.unit_price - oi.discount) - (oi.quantity * p.cost_price)) * 100.0
        / NULLIF(SUM(oi.quantity * oi.unit_price - oi.discount), 0),
        2
    ) AS realized_margin_pct
FROM order_items oi
INNER JOIN orders o ON oi.order_id = o.order_id
INNER JOIN products p ON oi.product_id = p.product_id
WHERE o.order_status <> 'Cancelled'
GROUP BY discount_band
ORDER BY net_revenue_inr DESC;

-- [Q20]
-- Business Question: What percentage of realized revenue comes from Repeat Customers versus One-Time Buyers?
-- Explanation: Uses a subquery computing per-customer order counts to split customers into One-Time vs Repeat buyers and measure revenue contribution.
SELECT
    CASE WHEN cust_orders.order_count = 1 THEN 'One-Time Buyer' ELSE 'Repeat Customer' END AS buyer_type,
    COUNT(*) AS customer_count,
    SUM(cust_orders.order_count) AS total_orders,
    ROUND(SUM(cust_orders.total_spend), 2) AS total_revenue_inr,
    ROUND(
        SUM(cust_orders.total_spend) * 100.0 / (SELECT SUM(total_amount) FROM orders WHERE order_status <> 'Cancelled'),
        2
    ) AS revenue_share_pct
FROM (
    SELECT
        customer_id,
        COUNT(*) AS order_count,
        SUM(total_amount) AS total_spend
    FROM orders
    WHERE order_status <> 'Cancelled'
    GROUP BY customer_id
) cust_orders
GROUP BY CASE WHEN cust_orders.order_count = 1 THEN 'One-Time Buyer' ELSE 'Repeat Customer' END
ORDER BY total_revenue_inr DESC;

-- [Q21]
-- Business Question: How do monthly order volumes and realized revenue perform across the 24-month timeline?
-- Explanation: Uses DATE_TRUNC('month', order_date) to summarize monthly revenue, orders, and AOV for non-cancelled transactions.
SELECT
    CAST(DATE_TRUNC('month', order_date) AS DATE) AS order_month,
    COUNT(*) AS active_orders,
    COUNT(DISTINCT customer_id) AS active_customers,
    ROUND(SUM(total_amount), 2) AS monthly_revenue_inr,
    ROUND(AVG(total_amount), 2) AS monthly_aov_inr
FROM orders
WHERE order_status <> 'Cancelled'
GROUP BY CAST(DATE_TRUNC('month', order_date) AS DATE)
ORDER BY order_month;

-- [Q22]
-- Business Question: Which products have above-average unit sales but below-average gross profit margin?
-- Explanation: Compares each product against global subqueries for average units sold and average margin percentage to flag low-margin volume traps.
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(oi.quantity) AS total_units_sold,
    ROUND(SUM(oi.quantity * oi.unit_price - oi.discount), 2) AS net_revenue_inr,
    ROUND(
        SUM((oi.quantity * oi.unit_price - oi.discount) - (oi.quantity * p.cost_price)) * 100.0
        / NULLIF(SUM(oi.quantity * oi.unit_price - oi.discount), 0),
        2
    ) AS realized_margin_pct
FROM order_items oi
INNER JOIN orders o ON oi.order_id = o.order_id
INNER JOIN products p ON oi.product_id = p.product_id
WHERE o.order_status <> 'Cancelled'
GROUP BY p.product_id, p.product_name, p.category
HAVING SUM(oi.quantity) > (
        SELECT AVG(prod_units)
        FROM (
            SELECT SUM(quantity) AS prod_units
            FROM order_items oi2
            INNER JOIN orders o2 ON oi2.order_id = o2.order_id
            WHERE o2.order_status <> 'Cancelled'
            GROUP BY oi2.product_id
        ) u
    )
   AND (
        SUM((oi.quantity * oi.unit_price - oi.discount) - (oi.quantity * p.cost_price)) * 100.0
        / NULLIF(SUM(oi.quantity * oi.unit_price - oi.discount), 0)
    ) < 18.0
ORDER BY total_units_sold DESC
LIMIT 15;
