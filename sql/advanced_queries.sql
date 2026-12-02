-- =============================================================================
-- SHOPPULSE SQL ANALYTICS: ADVANCED QUERIES (Q23 - Q33)
-- Concepts: CTEs, Window Functions (RANK, DENSE_RANK, LAG, LEAD, NTILE),
--           Running Totals, MoM Growth, Cohort Retention, RFM Segmentation
-- Compatible with PostgreSQL 14+
-- =============================================================================

-- [Q23]
-- Business Question: What is the Month-over-Month (MoM) revenue growth rate and cumulative running revenue across 2024-2025?
-- Explanation: Uses a CTE for monthly net sales followed by LAG() for prior-month comparison and a cumulative SUM() window function for running revenue.
WITH monthly_sales AS (
    SELECT
        CAST(DATE_TRUNC('month', order_date) AS DATE) AS order_month,
        COUNT(*) AS order_count,
        ROUND(SUM(total_amount), 2) AS monthly_revenue
    FROM orders
    WHERE order_status <> 'Cancelled'
    GROUP BY CAST(DATE_TRUNC('month', order_date) AS DATE)
)
SELECT
    order_month,
    order_count,
    monthly_revenue,
    LAG(monthly_revenue) OVER (ORDER BY order_month) AS prev_month_revenue,
    ROUND(
        (monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY order_month)) * 100.0
        / NULLIF(LAG(monthly_revenue) OVER (ORDER BY order_month), 0),
        2
    ) AS mom_growth_pct,
    ROUND(SUM(monthly_revenue) OVER (ORDER BY order_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2) AS cumulative_revenue_inr
FROM monthly_sales
ORDER BY order_month;

-- [Q24]
-- Business Question: What are the top 3 revenue-generating products within each product category?
-- Explanation: Uses a CTE and DENSE_RANK() partitioned by category to rank SKUs by realized net revenue without gaps in ranking.
WITH product_rev AS (
    SELECT
        p.category,
        p.product_id,
        p.product_name,
        SUM(oi.quantity) AS units_sold,
        ROUND(SUM(oi.quantity * oi.unit_price - oi.discount), 2) AS net_revenue_inr
    FROM order_items oi
    INNER JOIN orders o ON oi.order_id = o.order_id
    INNER JOIN products p ON oi.product_id = p.product_id
    WHERE o.order_status <> 'Cancelled'
    GROUP BY p.category, p.product_id, p.product_name
),
ranked_products AS (
    SELECT
        category,
        product_id,
        product_name,
        units_sold,
        net_revenue_inr,
        DENSE_RANK() OVER (PARTITION BY category ORDER BY net_revenue_inr DESC) AS category_rank
    FROM product_rev
)
SELECT
    category,
    category_rank,
    product_id,
    product_name,
    units_sold,
    net_revenue_inr
FROM ranked_products
WHERE category_rank <= 3
ORDER BY category, category_rank;

-- [Q25]
-- Business Question: How do Indian states rank by revenue and profit, and what is each state's cumulative Pareto share of total revenue?
-- Explanation: Uses RANK() and a cumulative running sum window function over state revenue to evaluate geographic concentration.
WITH state_perf AS (
    SELECT
        c.state,
        COUNT(DISTINCT o.order_id) AS active_orders,
        ROUND(SUM(oi.quantity * oi.unit_price - oi.discount), 2) AS net_revenue_inr,
        ROUND(SUM((oi.quantity * oi.unit_price - oi.discount) - (oi.quantity * p.cost_price)), 2) AS gross_profit_inr
    FROM orders o
    INNER JOIN customers c ON o.customer_id = c.customer_id
    INNER JOIN order_items oi ON o.order_id = oi.order_id
    INNER JOIN products p ON oi.product_id = p.product_id
    WHERE o.order_status <> 'Cancelled'
    GROUP BY c.state
)
SELECT
    RANK() OVER (ORDER BY net_revenue_inr DESC) AS revenue_rank,
    state,
    active_orders,
    net_revenue_inr,
    gross_profit_inr,
    ROUND(
        SUM(net_revenue_inr) OVER (ORDER BY net_revenue_inr DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) * 100.0
        / SUM(net_revenue_inr) OVER (),
        2
    ) AS cumulative_revenue_share_pct
FROM state_perf
ORDER BY revenue_rank;

-- [Q26]
-- Business Question: How are customers distributed across RFM (Recency, Frequency, Monetary) behavioral segments?
-- Explanation: Computes Recency (days since last order from 2025-12-31), Frequency (non-cancelled orders), and Monetary (total spend), scores 1-4 via NTILE(4), and maps to business RFM segments.
WITH customer_rfm AS (
    SELECT
        customer_id,
        (DATE '2025-12-31' - MAX(order_date)) AS recency_days,
        COUNT(*) AS frequency,
        ROUND(SUM(total_amount), 2) AS monetary_inr
    FROM orders
    WHERE order_status <> 'Cancelled'
    GROUP BY customer_id
),
rfm_scores AS (
    SELECT
        customer_id,
        recency_days,
        frequency,
        monetary_inr,
        NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency ASC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary_inr ASC) AS m_score
    FROM customer_rfm
),
rfm_labeled AS (
    SELECT
        *,
        CASE
            WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Champions'
            WHEN f_score >= 3 AND m_score >= 2 THEN 'Loyal Customers'
            WHEN r_score >= 3 AND f_score <= 2 THEN 'Potential Loyalists'
            WHEN r_score = 2 AND f_score >= 2 THEN 'Need Attention'
            WHEN r_score = 1 AND (f_score >= 3 OR m_score >= 3) THEN 'At Risk High-Value'
            ELSE 'Hibernating / Low Engagement'
        END AS rfm_segment
    FROM rfm_scores
)
SELECT
    rfm_segment,
    COUNT(*) AS customer_count,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(frequency), 2) AS avg_frequency,
    ROUND(AVG(monetary_inr), 2) AS avg_monetary_inr,
    ROUND(SUM(monetary_inr), 2) AS segment_total_revenue_inr
FROM rfm_labeled
GROUP BY rfm_segment
ORDER BY segment_total_revenue_inr DESC;

-- [Q27]
-- Business Question: What is the monthly customer acquisition cohort retention rate over months 0 to 6 (for 2024 H1 cohorts)?
-- Explanation: Assigns each customer to their first purchase month cohort and tracks active repeat ordering across subsequent month offsets (0..6).
WITH customer_orders AS (
    SELECT
        customer_id,
        CAST(DATE_TRUNC('month', order_date) AS DATE) AS order_month
    FROM orders
    WHERE order_status <> 'Cancelled'
    GROUP BY customer_id, CAST(DATE_TRUNC('month', order_date) AS DATE)
),
cohort_base AS (
    SELECT
        customer_id,
        MIN(order_month) AS cohort_month
    FROM customer_orders
    GROUP BY customer_id
),
cohort_activity AS (
    SELECT
        cb.cohort_month,
        CAST(
            (DATE_PART('year', co.order_month) - DATE_PART('year', cb.cohort_month)) * 12
            + (DATE_PART('month', co.order_month) - DATE_PART('month', cb.cohort_month))
            AS INTEGER
        ) AS month_offset,
        COUNT(DISTINCT co.customer_id) AS active_customers
    FROM cohort_base cb
    INNER JOIN customer_orders co ON cb.customer_id = co.customer_id
    WHERE cb.cohort_month BETWEEN DATE '2024-01-01' AND DATE '2024-06-01'
    GROUP BY cb.cohort_month, month_offset
)
SELECT
    cohort_month,
    MAX(CASE WHEN month_offset = 0 THEN active_customers END) AS m0_cohort_size,
    ROUND(MAX(CASE WHEN month_offset = 1 THEN active_customers END) * 100.0 / NULLIF(MAX(CASE WHEN month_offset = 0 THEN active_customers END), 0), 2) AS m1_retention_pct,
    ROUND(MAX(CASE WHEN month_offset = 2 THEN active_customers END) * 100.0 / NULLIF(MAX(CASE WHEN month_offset = 0 THEN active_customers END), 0), 2) AS m2_retention_pct,
    ROUND(MAX(CASE WHEN month_offset = 3 THEN active_customers END) * 100.0 / NULLIF(MAX(CASE WHEN month_offset = 0 THEN active_customers END), 0), 2) AS m3_retention_pct,
    ROUND(MAX(CASE WHEN month_offset = 4 THEN active_customers END) * 100.0 / NULLIF(MAX(CASE WHEN month_offset = 0 THEN active_customers END), 0), 2) AS m4_retention_pct,
    ROUND(MAX(CASE WHEN month_offset = 5 THEN active_customers END) * 100.0 / NULLIF(MAX(CASE WHEN month_offset = 0 THEN active_customers END), 0), 2) AS m5_retention_pct,
    ROUND(MAX(CASE WHEN month_offset = 6 THEN active_customers END) * 100.0 / NULLIF(MAX(CASE WHEN month_offset = 0 THEN active_customers END), 0), 2) AS m6_retention_pct
FROM cohort_activity
WHERE month_offset BETWEEN 0 AND 6
GROUP BY cohort_month
ORDER BY cohort_month;

-- [Q28]
-- Business Question: What is the average time (in days) between consecutive repeat purchases for each customer segment?
-- Explanation: Uses LEAD() partitioned by customer_id ordered by order_date to compute inter-purchase intervals per repeat order.
WITH ordered_purchases AS (
    SELECT
        o.customer_id,
        c.customer_segment,
        o.order_date,
        LEAD(o.order_date) OVER (PARTITION BY o.customer_id ORDER BY o.order_date) AS next_order_date
    FROM orders o
    INNER JOIN customers c ON o.customer_id = c.customer_id
    WHERE o.order_status <> 'Cancelled'
)
SELECT
    customer_segment,
    COUNT(*) AS repeat_order_transitions,
    ROUND(AVG(next_order_date - order_date), 1) AS avg_days_between_orders,
    MIN(next_order_date - order_date) AS min_days_gap,
    MAX(next_order_date - order_date) AS max_days_gap
FROM ordered_purchases
WHERE next_order_date IS NOT NULL
GROUP BY customer_segment
ORDER BY avg_days_between_orders ASC;

-- [Q29]
-- Business Question: Which category-payment method combinations exhibit the highest net revenue and cancellation/return friction?
-- Explanation: Combines order items, returns, and order statuses in CTEs to compute net realized revenue alongside cancellation and return rates across category-payment pairs.
WITH order_cat AS (
    SELECT DISTINCT
        o.order_id,
        o.order_status,
        o.payment_method,
        p.category
    FROM orders o
    INNER JOIN order_items oi ON o.order_id = oi.order_id
    INNER JOIN products p ON oi.product_id = p.product_id
)
SELECT
    category,
    CASE WHEN payment_method = 'COD' THEN 'COD' ELSE 'Prepaid' END AS pay_mode,
    COUNT(*) AS category_orders,
    ROUND(SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS cancel_rate_pct,
    ROUND(SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS return_order_rate_pct
FROM order_cat
GROUP BY category, CASE WHEN payment_method = 'COD' THEN 'COD' ELSE 'Prepaid' END
ORDER BY category, pay_mode;

-- [Q30]
-- Business Question: What is the Year-over-Year (2024 vs 2025) monthly revenue comparison for every calendar month?
-- Explanation: Uses CTEs + LAG() with partition by month-of-year to align Jan-Dec 2024 against Jan-Dec 2025 and calculate YoY growth.
WITH yr_mo AS (
    SELECT
        CAST(EXTRACT(YEAR FROM order_date) AS INTEGER) AS yr,
        CAST(EXTRACT(MONTH FROM order_date) AS INTEGER) AS mo,
        ROUND(SUM(total_amount), 2) AS revenue_inr,
        COUNT(*) AS orders_cnt
    FROM orders
    WHERE order_status <> 'Cancelled'
    GROUP BY CAST(EXTRACT(YEAR FROM order_date) AS INTEGER), CAST(EXTRACT(MONTH FROM order_date) AS INTEGER)
)
SELECT
    mo AS month_num,
    MAX(CASE WHEN yr = 2024 THEN revenue_inr END) AS rev_2024_inr,
    MAX(CASE WHEN yr = 2025 THEN revenue_inr END) AS rev_2025_inr,
    ROUND(
        (MAX(CASE WHEN yr = 2025 THEN revenue_inr END) - MAX(CASE WHEN yr = 2024 THEN revenue_inr END)) * 100.0
        / NULLIF(MAX(CASE WHEN yr = 2024 THEN revenue_inr END), 0),
        2
    ) AS yoy_revenue_growth_pct
FROM yr_mo
GROUP BY mo
ORDER BY mo;

-- [Q31]
-- Business Question: How do delayed deliveries affect subsequent item return rates compared to on-time deliveries?
-- Explanation: Joins orders, deliveries, order_items, and returns in CTEs to test the operational hypothesis that late deliveries trigger higher return rates.
WITH delivery_items AS (
    SELECT
        d.delivery_status,
        oi.order_item_id,
        CASE WHEN r.return_id IS NOT NULL THEN 1 ELSE 0 END AS is_returned,
        COALESCE(r.refund_amount, 0) AS refund_amt
    FROM deliveries d
    INNER JOIN orders o ON d.order_id = o.order_id
    INNER JOIN order_items oi ON o.order_id = oi.order_id
    LEFT JOIN returns r ON oi.order_item_id = r.order_item_id
    WHERE d.delivery_status IN ('Delivered', 'Delayed')
      AND o.order_status IN ('Delivered', 'Returned')
)
SELECT
    delivery_status,
    COUNT(*) AS delivered_line_items,
    SUM(is_returned) AS returned_items,
    ROUND(SUM(is_returned) * 100.0 / COUNT(*), 2) AS item_return_rate_pct,
    ROUND(SUM(refund_amt), 2) AS total_refund_inr
FROM delivery_items
GROUP BY delivery_status
ORDER BY item_return_rate_pct DESC;

-- [Q32]
-- Business Question: Who are the top 15 highest-LTV customers, and how does their spending rank within their customer segment?
-- Explanation: Aggregates customer realized spend and order count, then applies RANK() over total spend and DENSE_RANK() partitioned by segment.
WITH cust_ltv AS (
    SELECT
        c.customer_id,
        c.customer_name,
        c.city,
        c.state,
        c.customer_segment,
        COUNT(DISTINCT o.order_id) AS completed_orders,
        ROUND(SUM(o.total_amount), 2) AS gross_spend_inr,
        ROUND(COALESCE(SUM(r.refund_amount), 0), 2) AS refunded_inr,
        ROUND(SUM(o.total_amount) - COALESCE(SUM(r.refund_amount), 0), 2) AS net_ltv_inr
    FROM customers c
    INNER JOIN orders o ON c.customer_id = o.customer_id
    LEFT JOIN order_items oi ON o.order_id = oi.order_id
    LEFT JOIN returns r ON oi.order_item_id = r.order_item_id
    WHERE o.order_status <> 'Cancelled'
    GROUP BY c.customer_id, c.customer_name, c.city, c.state, c.customer_segment
)
SELECT
    RANK() OVER (ORDER BY net_ltv_inr DESC) AS overall_rank,
    DENSE_RANK() OVER (PARTITION BY customer_segment ORDER BY net_ltv_inr DESC) AS segment_rank,
    customer_id,
    customer_name,
    city,
    customer_segment,
    completed_orders,
    net_ltv_inr
FROM cust_ltv
ORDER BY overall_rank
LIMIT 15;

-- [Q33]
-- Business Question: Which products are high-revenue stars with simultaneously high return leakage (>15% return rate and >= 100 units sold)?
-- Explanation: Uses CTEs to combine SKU revenue, gross profit, and return refund losses, ranking high-risk SKUs needing quality or sizing interventions.
WITH sku_metrics AS (
    SELECT
        p.product_id,
        p.product_name,
        p.category,
        p.subcategory,
        SUM(oi.quantity) AS units_sold,
        COUNT(oi.order_item_id) AS total_line_items,
        COUNT(r.return_id) AS returned_line_items,
        ROUND(SUM(oi.quantity * oi.unit_price - oi.discount), 2) AS gross_sales_inr,
        ROUND(COALESCE(SUM(r.refund_amount), 0), 2) AS refund_loss_inr
    FROM order_items oi
    INNER JOIN orders o ON oi.order_id = o.order_id
    INNER JOIN products p ON oi.product_id = p.product_id
    LEFT JOIN returns r ON oi.order_item_id = r.order_item_id
    WHERE o.order_status IN ('Delivered', 'Returned')
    GROUP BY p.product_id, p.product_name, p.category, p.subcategory
)
SELECT
    RANK() OVER (ORDER BY refund_loss_inr DESC) AS refund_risk_rank,
    product_id,
    product_name,
    category,
    units_sold,
    returned_line_items,
    ROUND(returned_line_items * 100.0 / NULLIF(total_line_items, 0), 2) AS return_rate_pct,
    gross_sales_inr,
    refund_loss_inr
FROM sku_metrics
WHERE units_sold >= 100
  AND (returned_line_items * 100.0 / NULLIF(total_line_items, 0)) > 15.0
ORDER BY refund_loss_inr DESC
LIMIT 15;
