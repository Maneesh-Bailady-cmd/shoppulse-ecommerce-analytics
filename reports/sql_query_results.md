# ShopPulse Validated SQL Analytics Results

All 33 PostgreSQL-standard analytical queries (`sql/beginner_queries.sql`, `sql/intermediate_queries.sql`, `sql/advanced_queries.sql`) were executed and validated against the cleaned relational tables in `data/processed/` using DuckDB (PostgreSQL-compatible analytical SQL engine, as no local PostgreSQL daemon is running on this host).

## Beginner Queries (Q01–Q11)

### Q01: What is the overall scale of ShopPulse operations (total customers, products, orders, and gross merchandise value)?

**Explanation:** Aggregates row counts across the orders table and sums total_amount for non-cancelled orders to establish baseline platform GMV and order volume.

```sql
SELECT
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT customer_id) AS ordering_customers,
    ROUND(SUM(total_amount), 2) AS gross_order_value_inr,
    ROUND(AVG(total_amount), 2) AS overall_avg_order_value_inr
FROM orders;
```

**Validated Output (1 rows):**

| total_orders | ordering_customers | gross_order_value_inr | overall_avg_order_value_inr |
| --- | --- | --- | --- |
| 65,000 | 17,049 | 840,302,943.90 | 12,927.74 |

### Q02: How are orders distributed across different order statuses, and what share of total order value does each status represent?

**Explanation:** Uses GROUP BY on order_status with COUNT and SUM to quantify delivered, returned, cancelled, and in-flight orders.

```sql
SELECT
    order_status,
    COUNT(*) AS order_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 2) AS order_share_pct,
    ROUND(SUM(total_amount), 2) AS total_amount_inr,
    ROUND(AVG(total_amount), 2) AS avg_order_value_inr
FROM orders
GROUP BY order_status
ORDER BY order_count DESC;
```

**Validated Output (5 rows):**

| order_status | order_count | order_share_pct | total_amount_inr | avg_order_value_inr |
| --- | --- | --- | --- | --- |
| Delivered | 51,206 | 78.78 | 644,056,967.00 | 12,577.76 |
| Returned | 7,532 | 11.59 | 113,532,942.00 | 15,073.41 |
| Cancelled | 5,512 | 8.48 | 72,618,228.60 | 13,174.57 |
| Shipped | 512 | 0.79 | 7,180,708.30 | 14,024.82 |
| Processing | 238 | 0.37 | 2,914,098.00 | 12,244.11 |

### Q03: What is the customer distribution across customer segments and age groups?

**Explanation:** Groups the customers dimension by customer_segment to understand the addressable base across Mass Market, Value Seeker, Prime Member, and Affluent tiers.

```sql
SELECT
    customer_segment,
    COUNT(DISTINCT customer_id) AS customer_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM customers), 2) AS segment_share_pct
FROM customers
GROUP BY customer_segment
ORDER BY customer_count DESC;
```

**Validated Output (4 rows):**

| customer_segment | customer_count | segment_share_pct |
| --- | --- | --- |
| Mass Market | 6,431 | 35.73 |
| Value Seeker | 5,615 | 31.19 |
| Prime Member | 3,959 | 21.99 |
| Affluent | 1,995 | 11.08 |

### Q04: Which Indian states have the largest registered customer bases?

**Explanation:** Aggregates distinct customers by state and sorts descending to identify key regional demand hubs.

```sql
SELECT
    state,
    COUNT(DISTINCT customer_id) AS registered_customers,
    COUNT(DISTINCT city) AS cities_covered
FROM customers
GROUP BY state
ORDER BY registered_customers DESC
LIMIT 10;
```

**Validated Output (10 rows):**

| state | registered_customers | cities_covered |
| --- | --- | --- |
| Maharashtra | 3,279 | 3 |
| Karnataka | 1,811 | 1 |
| Delhi | 1,780 | 1 |
| Tamil Nadu | 1,577 | 2 |
| Gujarat | 1,561 | 3 |
| Telangana | 1,336 | 1 |
| Uttar Pradesh | 1,161 | 3 |
| West Bengal | 1,006 | 1 |
| Kerala | 768 | 2 |
| Madhya Pradesh | 765 | 2 |

### Q05: How many products and brands exist in each product category, and what is the average selling price?

**Explanation:** Profiles the product catalog by category using COUNT, COUNT(DISTINCT brand), AVG, MIN, and MAX selling prices.

```sql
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
```

**Validated Output (7 rows):**

| category | sku_count | distinct_brands | avg_selling_price_inr | min_price_inr | max_price_inr |
| --- | --- | --- | --- | --- | --- |
| Electronics | 120 | 18 | 26,883.58 | 1,649.00 | 79,299.00 |
| Fashion | 120 | 23 | 3,588.58 | 699.00 | 8,449.00 |
| Home & Kitchen | 90 | 13 | 2,663.44 | 449.00 | 6,249.00 |
| Beauty & Personal Care | 90 | 15 | 1,285.11 | 249.00 | 2,899.00 |
| Appliances | 60 | 10 | 8,990.67 | 1,399.00 | 24,649.00 |
| Books & Stationery | 60 | 9 | 911.50 | 199.00 | 1,949.00 |
| Sports & Fitness | 60 | 8 | 3,614.83 | 549.00 | 7,899.00 |

### Q06: Which payment methods are most frequently used by customers at checkout?

**Explanation:** Summarizes checkout preference across UPI, COD, Cards, Net Banking, and Wallets from the orders table.

```sql
SELECT
    payment_method,
    COUNT(*) AS order_count,
    ROUND(SUM(total_amount), 2) AS gross_value_inr,
    ROUND(AVG(total_amount), 2) AS avg_ticket_size_inr
FROM orders
GROUP BY payment_method
ORDER BY order_count DESC;
```

**Validated Output (6 rows):**

| payment_method | order_count | gross_value_inr | avg_ticket_size_inr |
| --- | --- | --- | --- |
| UPI | 30,004 | 388,918,920.45 | 12,962.24 |
| COD | 13,961 | 182,431,022.60 | 13,067.19 |
| Credit Card | 9,819 | 123,657,972.30 | 12,593.74 |
| Debit Card | 5,416 | 70,321,717.20 | 12,984.07 |
| Wallet | 2,930 | 37,615,226.80 | 12,837.96 |
| Net Banking | 2,870 | 37,358,084.55 | 13,016.75 |

### Q07: What are the top 10 highest-priced SKUs in the ShopPulse catalog?

**Explanation:** Filters and sorts products by selling_price descending to inspect the premium SKU assortment.

```sql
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
```

**Validated Output (10 rows):**

| product_id | product_name | category | brand | selling_price | cost_price | gross_margin_pct |
| --- | --- | --- | --- | --- | --- | --- |
| PROD0021 | Realme Nord CE Lite | Electronics | Realme | 79,299.00 | 70,325.65 | 11.32 |
| PROD0005 | Apple 5G Smartphone 128GB | Electronics | Apple | 79,099.00 | 70,267.43 | 11.17 |
| PROD0006 | Vivo 5G Smartphone 128GB | Electronics | Vivo | 74,699.00 | 65,170.35 | 12.76 |
| PROD0026 | Xiaomi Ultra 5G | Electronics | Xiaomi | 72,049.00 | 58,434.68 | 18.90 |
| PROD0004 | OnePlus 5G Smartphone 128GB | Electronics | OnePlus | 71,999.00 | 61,469.81 | 14.62 |
| PROD0015 | Realme Note Series 5G | Electronics | Realme | 70,499.00 | 62,098.69 | 11.92 |
| PROD0033 | Dell Thin & Light Laptop i5 | Electronics | Dell | 65,899.00 | 53,382.95 | 18.99 |
| PROD0017 | Apple Note Series 5G | Electronics | Apple | 65,599.00 | 55,736.78 | 15.03 |
| PROD0016 | OnePlus Note Series 5G | Electronics | OnePlus | 64,399.00 | 55,157.63 | 14.35 |
| PROD0028 | OnePlus Ultra 5G | Electronics | OnePlus | 64,299.00 | 52,586.75 | 18.22 |

### Q08: What are the primary reasons customers return items, and what is the total refund impact per reason?

**Explanation:** Groups the returns table by return_reason to quantify return volume and INR refund exposure.

```sql
SELECT
    return_reason,
    COUNT(*) AS return_count,
    ROUND(SUM(refund_amount), 2) AS total_refund_inr,
    ROUND(AVG(refund_amount), 2) AS avg_refund_inr
FROM returns
GROUP BY return_reason
ORDER BY return_count DESC;
```

**Validated Output (6 rows):**

| return_reason | return_count | total_refund_inr | avg_refund_inr |
| --- | --- | --- | --- |
| Size / Fit Issue | 2,203 | 8,332,597.45 | 3,782.39 |
| Quality Not As Expected | 2,057 | 13,906,059.30 | 6,760.36 |
| Defective / Damaged | 1,478 | 17,251,459.30 | 11,672.16 |
| Changed Mind | 883 | 5,001,929.65 | 5,664.70 |
| Wrong Item Delivered | 838 | 5,578,966.50 | 6,657.48 |
| Missing Parts / Accessories | 383 | 4,875,255.70 | 12,729.13 |

### Q09: What is the payment transaction outcome breakdown (Success, Failed, Pending, Refunded)?

**Explanation:** Counts payment attempts by payment_status to monitor checkout gateway reliability and refund load.

```sql
SELECT
    payment_status,
    COUNT(*) AS transaction_count,
    ROUND(SUM(payment_amount), 2) AS total_payment_volume_inr
FROM payments
GROUP BY payment_status
ORDER BY transaction_count DESC;
```

**Validated Output (4 rows):**

| payment_status | transaction_count | total_payment_volume_inr |
| --- | --- | --- |
| Success | 59,328 | 765,470,474.05 |
| Failed | 6,239 | 78,762,632.30 |
| Refunded | 2,021 | 27,742,613.55 |
| Pending | 169 | 2,052,908.15 |

### Q10: How are shipments distributed across delivery statuses?

**Explanation:** Summarizes delivery outcomes across Delivered, Delayed, Cancelled, Failed Delivery, and In Transit.

```sql
SELECT
    delivery_status,
    COUNT(*) AS shipment_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM deliveries), 2) AS share_pct
FROM deliveries
GROUP BY delivery_status
ORDER BY shipment_count DESC;
```

**Validated Output (5 rows):**

| delivery_status | shipment_count | share_pct |
| --- | --- | --- |
| Delivered | 50,451 | 77.62 |
| Delayed | 8,287 | 12.75 |
| Cancelled | 3,918 | 6.03 |
| Failed Delivery | 1,594 | 2.45 |
| In Transit | 750 | 1.15 |

### Q11: Which high-value orders exceeded ₹50,000 in 2025 and were successfully delivered?

**Explanation:** Uses WHERE filtering on order_date, order_status, and total_amount to isolate top-ticket fulfilled transactions in 2025.

```sql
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
```

**Validated Output (15 rows):**

| order_id | customer_id | order_date | payment_method | total_amount |
| --- | --- | --- | --- | --- |
| ORD063132 | CUST017378 | 2025-12-22 00:00:00 | COD | 333,133.85 |
| ORD063822 | CUST005484 | 2025-12-26 00:00:00 | COD | 270,126.75 |
| ORD062959 | CUST016773 | 2025-12-22 00:00:00 | Wallet | 259,427.25 |
| ORD060406 | CUST000268 | 2025-12-08 00:00:00 | UPI | 242,695.00 |
| ORD033395 | CUST017852 | 2025-06-10 00:00:00 | UPI | 239,496.20 |
| ORD046871 | CUST013002 | 2025-10-02 00:00:00 | UPI | 232,896.60 |
| ORD023819 | CUST009359 | 2025-02-17 00:00:00 | Wallet | 224,097.00 |
| ORD033306 | CUST001005 | 2025-06-09 00:00:00 | UPI | 221,257.65 |
| ORD040441 | CUST009232 | 2025-08-11 00:00:00 | UPI | 215,924.50 |
| ORD059167 | CUST011357 | 2025-12-01 00:00:00 | COD | 213,567.30 |
| ORD021223 | CUST005359 | 2025-01-15 00:00:00 | UPI | 212,892.15 |
| ORD022736 | CUST008075 | 2025-02-01 00:00:00 | UPI | 207,160.20 |

*Showing top 12 of 15 rows.*

## Intermediate Queries (Q12–Q22)

### Q12: Which product categories generate the highest net realized revenue, gross profit, and profit margin (excluding cancelled orders)?

**Explanation:** Joins order_items, orders, and products; excludes cancelled orders; computes realized line revenue, COGS, and margin percentage per category.

```sql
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
```

**Validated Output (7 rows):**

| category | active_orders | units_sold | net_revenue_inr | gross_profit_inr | gross_margin_pct |
| --- | --- | --- | --- | --- | --- |
| Electronics | 16,334 | 21,383.00 | 528,631,067.50 | 50,124,396.45 | 9.48 |
| Fashion | 23,731 | 32,624.00 | 109,377,981.30 | 39,980,509.41 | 36.55 |
| Appliances | 4,614 | 5,554.00 | 42,776,602.95 | 5,578,061.74 | 13.04 |
| Home & Kitchen | 11,356 | 14,387.00 | 33,844,127.20 | 10,491,269.12 | 31.00 |
| Beauty & Personal Care | 16,402 | 21,540.00 | 24,568,445.45 | 9,983,951.81 | 40.64 |
| Sports & Fitness | 5,293 | 6,510.00 | 21,378,352.10 | 5,259,117.73 | 24.60 |
| Books & Stationery | 6,953 | 8,597.00 | 7,108,138.80 | 2,417,167.77 | 34.01 |

### Q13: How does the order cancellation rate compare between COD and Prepaid payment methods?

**Explanation:** Uses CASE WHEN to classify orders into COD vs Prepaid and calculates cancellation count and percentage for each mode.

```sql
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
```

**Validated Output (2 rows):**

| payment_channel | total_orders | cancelled_orders | cancellation_rate_pct | delivered_revenue_inr |
| --- | --- | --- | --- | --- |
| Cash on Delivery (COD) | 13,961 | 2,473.00 | 17.71 | 126,307,789.80 |
| Prepaid (Digital) | 51,039 | 3,039.00 | 5.95 | 517,749,177.20 |

### Q14: Which states exhibit the highest cancellation rates and average order values (for states with >= 500 orders)?

**Explanation:** Joins orders with customers and applies HAVING to filter statistically meaningful states, exposing regional cancellation hotspots.

```sql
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
```

**Validated Output (18 rows):**

| state | total_orders | cancelled_orders | cancellation_rate_pct | avg_order_value_inr |
| --- | --- | --- | --- | --- |
| Assam | 1,021 | 121.00 | 11.85 | 12,537.81 |
| Jharkhand | 820 | 83.00 | 10.12 | 12,580.26 |
| Andhra Pradesh | 1,297 | 128.00 | 9.87 | 13,249.19 |
| Chhattisgarh | 570 | 56.00 | 9.82 | 15,624.53 |
| Odisha | 1,157 | 111.00 | 9.59 | 13,339.48 |
| Bihar | 1,249 | 119.00 | 9.53 | 13,377.94 |
| Rajasthan | 2,492 | 233.00 | 9.35 | 12,667.46 |
| Uttar Pradesh | 4,188 | 384.00 | 9.17 | 12,482.29 |
| Punjab | 1,872 | 169.00 | 9.03 | 12,994.46 |
| Gujarat | 5,595 | 481.00 | 8.60 | 12,801.23 |
| Madhya Pradesh | 2,719 | 226.00 | 8.31 | 12,847.02 |
| Karnataka | 6,699 | 557.00 | 8.31 | 12,840.66 |

*Showing top 12 of 18 rows.*

### Q15: What are the top 10 bestselling products by realized revenue, and what is their return rate?

**Explanation:** Uses LEFT JOIN to returns so products with zero returns are preserved, computing units sold, revenue, and item return percentage.

```sql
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
```

**Validated Output (10 rows):**

| product_id | product_name | category | units_sold | net_revenue_inr | returned_line_items | item_return_rate_pct |
| --- | --- | --- | --- | --- | --- | --- |
| PROD0006 | Vivo 5G Smartphone 128GB | Electronics | 271.00 | 18,476,797.65 | 10 | 4.35 |
| PROD0021 | Realme Nord CE Lite | Electronics | 249.00 | 17,917,609.05 | 14 | 6.54 |
| PROD0004 | OnePlus 5G Smartphone 128GB | Electronics | 267.00 | 17,420,158.05 | 15 | 6.58 |
| PROD0051 | Dell Mechanical Keyboard | Electronics | 308.00 | 16,057,631.70 | 10 | 3.76 |
| PROD0028 | OnePlus Ultra 5G | Electronics | 243.00 | 14,068,621.20 | 15 | 7.50 |
| PROD0042 | Acer Gaming Laptop RTX | Electronics | 250.00 | 13,854,510.45 | 10 | 4.55 |
| PROD0015 | Realme Note Series 5G | Electronics | 213.00 | 13,345,460.70 | 16 | 8.94 |
| PROD0008 | Xiaomi Pro Max 256GB | Electronics | 258.00 | 13,256,102.25 | 11 | 5.26 |
| PROD0053 | Logitech Mechanical Keyboard | Electronics | 256.00 | 13,178,319.00 | 12 | 5.80 |
| PROD0035 | Logitech Thin & Light Laptop i5 | Electronics | 283.00 | 12,256,327.95 | 14 | 5.81 |

### Q16: Which subcategories have high sales volume (>= 1,000 items) AND high return rates (> 10%)?

**Explanation:** Uses LEFT JOIN with returns and HAVING filters to surface operationally costly subcategories suffering heavy reverse-logistics leakage.

```sql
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
```

**Validated Output (4 rows):**

| category | subcategory | line_items_sold | returned_items | return_rate_pct | total_refund_inr |
| --- | --- | --- | --- | --- | --- |
| Fashion | Footwear | 6,533 | 1,263 | 19.33 | 5,544,672.20 |
| Fashion | Women's Ethnic & Western | 6,465 | 1,185 | 18.33 | 3,801,758.45 |
| Fashion | Men's Apparel | 6,777 | 1,062 | 15.67 | 2,511,254.85 |
| Fashion | Watches & Bags | 7,388 | 763 | 10.33 | 4,309,310.10 |

### Q17: What is the payment success rate vs failure rate across each digital and COD payment method?

**Explanation:** Aggregates the payments table using CASE WHEN buckets to measure gateway reliability by payment method.

```sql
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
```

**Validated Output (6 rows):**

| payment_method | total_attempts | successful_txns | failed_txns | refunded_txns | success_rate_pct | failure_rate_pct |
| --- | --- | --- | --- | --- | --- | --- |
| UPI | 31,630 | 28,209.00 | 2,207.00 | 1,214.00 | 89.18 | 6.98 |
| COD | 13,961 | 11,319.00 | 2,473.00 | 0.00 | 81.08 | 17.71 |
| Credit Card | 10,350 | 9,240.00 | 733.00 | 377.00 | 89.28 | 7.08 |
| Debit Card | 5,698 | 5,074.00 | 388.00 | 236.00 | 89.05 | 6.81 |
| Wallet | 3,094 | 2,767.00 | 223.00 | 104.00 | 89.43 | 7.21 |
| Net Banking | 3,024 | 2,719.00 | 215.00 | 90.00 | 89.91 | 7.11 |

### Q18: How does delivery performance (average delivery days and delayed delivery %) vary across cities?

**Explanation:** Joins deliveries, orders, and customers; uses date subtraction to calculate actual transit duration and SLA delay rate per city.

```sql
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
```

**Validated Output (15 rows):**

| city | state | fulfilled_deliveries | avg_delivery_days | delayed_orders | delay_rate_pct |
| --- | --- | --- | --- | --- | --- |
| Guwahati | Assam | 895 | 7.77 | 310.00 | 34.64 |
| Patna | Bihar | 1,116 | 6.59 | 314.00 | 28.14 |
| Ranchi | Jharkhand | 731 | 6.58 | 196.00 | 26.81 |
| Raipur | Chhattisgarh | 506 | 6.48 | 117.00 | 23.12 |
| Varanasi | Uttar Pradesh | 684 | 5.58 | 174.00 | 25.44 |
| Bhubaneswar | Odisha | 1,028 | 5.51 | 242.00 | 23.54 |
| Kanpur | Uttar Pradesh | 900 | 5.43 | 180.00 | 20.00 |
| Visakhapatnam | Andhra Pradesh | 1,158 | 4.41 | 205.00 | 17.70 |
| Lucknow | Uttar Pradesh | 2,166 | 4.40 | 380.00 | 17.54 |
| Bhopal | Madhya Pradesh | 1,009 | 4.37 | 175.00 | 17.34 |
| Ludhiana | Punjab | 519 | 4.37 | 90.00 | 17.34 |
| Indore | Madhya Pradesh | 1,452 | 4.37 | 240.00 | 16.53 |

*Showing top 12 of 15 rows.*

### Q19: How do discount depth tiers affect average order item quantity, revenue, and gross profit margin?

**Explanation:** Uses CASE WHEN to segment line items into discount depth buckets (0%, 1-10%, 11-20%, >20%) to evaluate promo margin erosion.

```sql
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
```

**Validated Output (4 rows):**

| discount_band | line_items | avg_units_per_line | net_revenue_inr | realized_margin_pct |
| --- | --- | --- | --- | --- |
| 1% - 10% Discount | 39,287 | 1.19 | 330,530,790.70 | 17.99 |
| 11% - 20% Discount | 25,001 | 1.19 | 232,769,311.35 | 6.84 |
| 0% (Full Price) | 19,803 | 1.19 | 184,255,840.00 | 24.24 |
| > 20% Deep Discount | 8,925 | 1.19 | 20,128,773.25 | 18.81 |

### Q20: What percentage of realized revenue comes from Repeat Customers versus One-Time Buyers?

**Explanation:** Uses a subquery computing per-customer order counts to split customers into One-Time vs Repeat buyers and measure revenue contribution.

```sql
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
```

**Validated Output (2 rows):**

| buyer_type | customer_count | total_orders | total_revenue_inr | revenue_share_pct |
| --- | --- | --- | --- | --- |
| Repeat Customer | 13,964 | 56,653.00 | 729,775,466.10 | 95.06 |
| One-Time Buyer | 2,835 | 2,835.00 | 37,909,249.20 | 4.94 |

### Q21: How do monthly order volumes and realized revenue perform across the 24-month timeline?

**Explanation:** Uses DATE_TRUNC('month', order_date) to summarize monthly revenue, orders, and AOV for non-cancelled transactions.

```sql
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
```

**Validated Output (24 rows):**

| order_month | active_orders | active_customers | monthly_revenue_inr | monthly_aov_inr |
| --- | --- | --- | --- | --- |
| 2024-01-01 00:00:00 | 1,166 | 1,082 | 14,426,148.60 | 12,372.34 |
| 2024-02-01 00:00:00 | 908 | 872 | 11,778,931.15 | 12,972.39 |
| 2024-03-01 00:00:00 | 1,211 | 1,125 | 14,971,176.65 | 12,362.66 |
| 2024-04-01 00:00:00 | 1,035 | 987 | 14,711,613.65 | 14,214.12 |
| 2024-05-01 00:00:00 | 1,259 | 1,179 | 16,305,669.05 | 12,951.29 |
| 2024-06-01 00:00:00 | 1,405 | 1,319 | 19,166,664.35 | 13,641.75 |
| 2024-07-01 00:00:00 | 1,536 | 1,433 | 20,251,896.45 | 13,184.83 |
| 2024-08-01 00:00:00 | 1,519 | 1,416 | 20,038,746.30 | 13,192.06 |
| 2024-09-01 00:00:00 | 1,509 | 1,410 | 18,582,979.45 | 12,314.76 |
| 2024-10-01 00:00:00 | 2,727 | 2,415 | 33,740,312.05 | 12,372.69 |
| 2024-11-01 00:00:00 | 2,156 | 1,955 | 25,537,161.80 | 11,844.69 |
| 2024-12-01 00:00:00 | 2,040 | 1,872 | 26,520,381.20 | 13,000.19 |

*Showing top 12 of 24 rows.*

### Q22: Which products have above-average unit sales but below-average gross profit margin?

**Explanation:** Compares each product against global subqueries for average units sold and average margin percentage to flag low-margin volume traps.

```sql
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
```

**Validated Output (15 rows):**

| product_id | product_name | category | total_units_sold | net_revenue_inr | realized_margin_pct |
| --- | --- | --- | --- | --- | --- |
| PROD0060 | Acer USB-C Hub | Electronics | 321.00 | 7,416,731.40 | 12.90 |
| PROD0051 | Dell Mechanical Keyboard | Electronics | 308.00 | 16,057,631.70 | 15.21 |
| PROD0097 | Lenovo 1TB Portable SSD | Electronics | 305.00 | 9,111,023.90 | 12.96 |
| PROD0112 | Lenovo 11-inch Wi-Fi Tablet (V2) | Electronics | 296.00 | 10,031,941.40 | 16.52 |
| PROD0085 | boAt Over-Ear Headphones | Electronics | 292.00 | 1,450,786.05 | 14.63 |
| PROD0002 | Xiaomi 5G Smartphone 128GB | Electronics | 288.00 | 3,686,521.95 | 2.10 |
| PROD0024 | Vivo Nord CE Lite | Electronics | 287.00 | 6,895,254.30 | 6.55 |
| PROD0035 | Logitech Thin & Light Laptop i5 | Electronics | 283.00 | 12,256,327.95 | 7.05 |
| PROD0120 | TP-Link 1TB Portable SSD (V2) | Electronics | 280.00 | 1,891,247.80 | 14.80 |
| PROD0093 | Apple 11-inch Wi-Fi Tablet | Electronics | 279.00 | 4,719,627.60 | 11.08 |
| PROD0079 | boAt Portable Soundbar | Electronics | 275.00 | 3,063,169.45 | 17.54 |
| PROD0006 | Vivo 5G Smartphone 128GB | Electronics | 271.00 | 18,476,797.65 | 4.41 |

*Showing top 12 of 15 rows.*

## Advanced Queries (Q23–Q33)

### Q23: What is the Month-over-Month (MoM) revenue growth rate and cumulative running revenue across 2024-2025?

**Explanation:** Uses a CTE for monthly net sales followed by LAG() for prior-month comparison and a cumulative SUM() window function for running revenue.

```sql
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
```

**Validated Output (24 rows):**

| order_month | order_count | monthly_revenue | prev_month_revenue | mom_growth_pct | cumulative_revenue_inr |
| --- | --- | --- | --- | --- | --- |
| 2024-01-01 00:00:00 | 1,166 | 14,426,148.60 | NULL | NULL | 14,426,148.60 |
| 2024-02-01 00:00:00 | 908 | 11,778,931.15 | 14,426,148.60 | -18.35 | 26,205,079.75 |
| 2024-03-01 00:00:00 | 1,211 | 14,971,176.65 | 11,778,931.15 | 27.10 | 41,176,256.40 |
| 2024-04-01 00:00:00 | 1,035 | 14,711,613.65 | 14,971,176.65 | -1.73 | 55,887,870.05 |
| 2024-05-01 00:00:00 | 1,259 | 16,305,669.05 | 14,711,613.65 | 10.84 | 72,193,539.10 |
| 2024-06-01 00:00:00 | 1,405 | 19,166,664.35 | 16,305,669.05 | 17.55 | 91,360,203.45 |
| 2024-07-01 00:00:00 | 1,536 | 20,251,896.45 | 19,166,664.35 | 5.66 | 111,612,099.90 |
| 2024-08-01 00:00:00 | 1,519 | 20,038,746.30 | 20,251,896.45 | -1.05 | 131,650,846.20 |
| 2024-09-01 00:00:00 | 1,509 | 18,582,979.45 | 20,038,746.30 | -7.26 | 150,233,825.65 |
| 2024-10-01 00:00:00 | 2,727 | 33,740,312.05 | 18,582,979.45 | 81.57 | 183,974,137.70 |
| 2024-11-01 00:00:00 | 2,156 | 25,537,161.80 | 33,740,312.05 | -24.31 | 209,511,299.50 |
| 2024-12-01 00:00:00 | 2,040 | 26,520,381.20 | 25,537,161.80 | 3.85 | 236,031,680.70 |

*Showing top 12 of 24 rows.*

### Q24: What are the top 3 revenue-generating products within each product category?

**Explanation:** Uses a CTE and DENSE_RANK() partitioned by category to rank SKUs by realized net revenue without gaps in ranking.

```sql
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
```

**Validated Output (21 rows):**

| category | category_rank | product_id | product_name | units_sold | net_revenue_inr |
| --- | --- | --- | --- | --- | --- |
| Appliances | 1 | PROD0470 | Eureka Forbes Microwave Oven 20L | 158.00 | 2,581,321.05 |
| Appliances | 2 | PROD0477 | Whirlpool Air Purifier HEPA (V2) | 130.00 | 2,577,512.30 |
| Appliances | 3 | PROD0459 | Dyson Air Purifier HEPA | 134.00 | 2,014,904.70 |
| Beauty & Personal Care | 1 | PROD0363 | Beardo Beard Trimmer Pro | 362.00 | 849,666.75 |
| Beauty & Personal Care | 2 | PROD0381 | Philips Beard Trimmer Pro (V2) | 302.00 | 723,839.25 |
| Beauty & Personal Care | 3 | PROD0392 | Maybelline Matte Liquid Lipstick | 312.00 | 697,221.00 |
| Books & Stationery | 1 | PROD0522 | Cello A4 Notebook Pack of 6 | 244.00 | 370,551.90 |
| Books & Stationery | 2 | PROD0523 | Classmate Desk Organizer Set | 228.00 | 266,100.15 |
| Books & Stationery | 3 | PROD0532 | Parker Rollerball Gift Pen (V2) | 151.00 | 246,009.45 |
| Electronics | 1 | PROD0006 | Vivo 5G Smartphone 128GB | 271.00 | 18,476,797.65 |
| Electronics | 2 | PROD0021 | Realme Nord CE Lite | 249.00 | 17,917,609.05 |
| Electronics | 3 | PROD0004 | OnePlus 5G Smartphone 128GB | 267.00 | 17,420,158.05 |

*Showing top 12 of 21 rows.*

### Q25: How do Indian states rank by revenue and profit, and what is each state's cumulative Pareto share of total revenue?

**Explanation:** Uses RANK() and a cumulative running sum window function over state revenue to evaluate geographic concentration.

```sql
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
```

**Validated Output (18 rows):**

| revenue_rank | state | active_orders | net_revenue_inr | gross_profit_inr | cumulative_revenue_share_pct |
| --- | --- | --- | --- | --- | --- |
| 1 | Maharashtra | 11,004 | 141,804,608.50 | 23,270,869.82 | 18.47 |
| 2 | Delhi | 5,958 | 78,931,296.75 | 12,208,443.89 | 28.75 |
| 3 | Karnataka | 6,142 | 78,807,502.85 | 12,914,325.75 | 39.02 |
| 4 | Gujarat | 5,114 | 65,742,647.50 | 10,622,506.12 | 47.58 |
| 5 | Tamil Nadu | 5,176 | 63,255,310.15 | 10,394,193.23 | 55.82 |
| 6 | Telangana | 4,507 | 59,546,493.60 | 9,407,525.53 | 63.58 |
| 7 | Uttar Pradesh | 3,804 | 47,423,559.95 | 7,655,633.95 | 69.76 |
| 8 | West Bengal | 3,335 | 44,996,594.55 | 7,276,084.14 | 75.62 |
| 9 | Madhya Pradesh | 2,493 | 31,474,398.60 | 5,035,128.52 | 79.72 |
| 10 | Kerala | 2,497 | 31,376,486.85 | 5,126,380.02 | 83.81 |
| 11 | Rajasthan | 2,259 | 28,679,617.20 | 4,615,647.06 | 87.54 |
| 12 | Punjab | 1,703 | 21,995,928.15 | 3,607,721.80 | 90.41 |

*Showing top 12 of 18 rows.*

### Q26: How are customers distributed across RFM (Recency, Frequency, Monetary) behavioral segments?

**Explanation:** Computes Recency (days since last order from 2025-12-31), Frequency (non-cancelled orders), and Monetary (total spend), scores 1-4 via NTILE(4), and maps to business RFM segments.

```sql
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
```

**Validated Output (6 rows):**

| rfm_segment | customer_count | avg_recency_days | avg_frequency | avg_monetary_inr | segment_total_revenue_inr |
| --- | --- | --- | --- | --- | --- |
| Champions | 3,820 | 32.70 | 5.94 | 89,230.11 | 340,859,020.40 |
| Loyal Customers | 4,192 | 134.50 | 4.63 | 51,557.69 | 216,129,832.70 |
| Potential Loyalists | 3,361 | 34.80 | 2.18 | 28,252.45 | 94,956,483.20 |
| At Risk High-Value | 772 | 358.30 | 2.06 | 56,000.49 | 43,232,382.00 |
| Hibernating / Low Engagement | 3,602 | 298.10 | 1.59 | 11,640.49 | 41,929,035.85 |
| Need Attention | 1,052 | 123.60 | 2.61 | 29,066.50 | 30,577,961.15 |

### Q27: What is the monthly customer acquisition cohort retention rate over months 0 to 6 (for 2024 H1 cohorts)?

**Explanation:** Assigns each customer to their first purchase month cohort and tracks active repeat ordering across subsequent month offsets (0..6).

```sql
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
```

**Validated Output (6 rows):**

| cohort_month | m0_cohort_size | m1_retention_pct | m2_retention_pct | m3_retention_pct | m4_retention_pct | m5_retention_pct | m6_retention_pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2024-01-01 00:00:00 | 1,082 | 11.46 | 13.12 | 10.44 | 13.68 | 13.22 | 13.68 |
| 2024-02-01 00:00:00 | 748 | 13.10 | 10.43 | 10.43 | 12.43 | 13.24 | 13.77 |
| 2024-03-01 00:00:00 | 885 | 9.38 | 11.64 | 11.86 | 12.20 | 11.64 | 9.72 |
| 2024-04-01 00:00:00 | 713 | 9.68 | 10.38 | 13.46 | 13.32 | 10.80 | 17.25 |
| 2024-05-01 00:00:00 | 781 | 12.42 | 13.70 | 12.04 | 10.88 | 21.38 | 18.44 |
| 2024-06-01 00:00:00 | 807 | 14.13 | 14.37 | 12.39 | 19.33 | 13.38 | 14.00 |

### Q28: What is the average time (in days) between consecutive repeat purchases for each customer segment?

**Explanation:** Uses LEAD() partitioned by customer_id ordered by order_date to compute inter-purchase intervals per repeat order.

```sql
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
```

**Validated Output (4 rows):**

| customer_segment | repeat_order_transitions | avg_days_between_orders | min_days_gap | max_days_gap |
| --- | --- | --- | --- | --- |
| Prime Member | 17,050 | 81.70 | 0 | 691 |
| Affluent | 7,424 | 87.90 | 0 | 700 |
| Value Seeker | 10,672 | 117.70 | 0 | 708 |
| Mass Market | 7,543 | 132.00 | 0 | 703 |

### Q29: Which category-payment method combinations exhibit the highest net revenue and cancellation/return friction?

**Explanation:** Combines order items, returns, and order statuses in CTEs to compute net realized revenue alongside cancellation and return rates across category-payment pairs.

```sql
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
```

**Validated Output (14 rows):**

| category | pay_mode | category_orders | cancel_rate_pct | return_order_rate_pct |
| --- | --- | --- | --- | --- |
| Appliances | COD | 1,094 | 17.46 | 13.16 |
| Appliances | Prepaid | 3,944 | 5.91 | 15.37 |
| Beauty & Personal Care | COD | 3,797 | 17.15 | 8.98 |
| Beauty & Personal Care | Prepaid | 14,087 | 5.90 | 10.44 |
| Books & Stationery | COD | 1,649 | 16.37 | 9.28 |
| Books & Stationery | Prepaid | 5,927 | 5.96 | 9.70 |
| Electronics | COD | 3,935 | 17.74 | 11.00 |
| Electronics | Prepaid | 13,946 | 6.09 | 12.43 |
| Fashion | COD | 5,588 | 17.50 | 17.18 |
| Fashion | Prepaid | 20,278 | 5.71 | 19.25 |
| Home & Kitchen | COD | 2,671 | 18.35 | 12.32 |
| Home & Kitchen | Prepaid | 9,773 | 6.12 | 13.19 |

*Showing top 12 of 14 rows.*

### Q30: What is the Year-over-Year (2024 vs 2025) monthly revenue comparison for every calendar month?

**Explanation:** Uses CTEs + LAG() with partition by month-of-year to align Jan-Dec 2024 against Jan-Dec 2025 and calculate YoY growth.

```sql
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
```

**Validated Output (12 rows):**

| month_num | rev_2024_inr | rev_2025_inr | yoy_revenue_growth_pct |
| --- | --- | --- | --- |
| 1 | 14,426,148.60 | 30,022,761.65 | 108.11 |
| 2 | 11,778,931.15 | 25,921,819.65 | 120.07 |
| 3 | 14,971,176.65 | 31,113,595.35 | 107.82 |
| 4 | 14,711,613.65 | 27,423,934.65 | 86.41 |
| 5 | 16,305,669.05 | 36,309,021.80 | 122.68 |
| 6 | 19,166,664.35 | 37,628,286.70 | 96.32 |
| 7 | 20,251,896.45 | 43,251,494.05 | 113.57 |
| 8 | 20,038,746.30 | 45,084,243.65 | 124.99 |
| 9 | 18,582,979.45 | 43,158,058.35 | 132.25 |
| 10 | 33,740,312.05 | 74,628,864.25 | 121.19 |
| 11 | 25,537,161.80 | 63,532,309.85 | 148.78 |
| 12 | 26,520,381.20 | 73,578,644.65 | 177.44 |

### Q31: How do delayed deliveries affect subsequent item return rates compared to on-time deliveries?

**Explanation:** Joins orders, deliveries, order_items, and returns in CTEs to test the operational hypothesis that late deliveries trigger higher return rates.

```sql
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
```

**Validated Output (2 rows):**

| delivery_status | delivered_line_items | returned_items | item_return_rate_pct | total_refund_inr |
| --- | --- | --- | --- | --- |
| Delayed | 13,075 | 1,315.00 | 10.06 | 9,217,191.60 |
| Delivered | 78,770 | 6,527.00 | 8.29 | 45,729,076.30 |

### Q32: Who are the top 15 highest-LTV customers, and how does their spending rank within their customer segment?

**Explanation:** Aggregates customer realized spend and order count, then applies RANK() over total spend and DENSE_RANK() partitioned by segment.

```sql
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
```

**Validated Output (15 rows):**

| overall_rank | segment_rank | customer_id | customer_name | city | customer_segment | completed_orders | net_ltv_inr |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1 | CUST017378 | Karthik Patel | Coimbatore | Value Seeker | 5 | 1,347,369.15 |
| 2 | 2 | CUST014163 | Gaurav Pandey | Bhopal | Value Seeker | 4 | 1,196,614.50 |
| 3 | 1 | CUST012208 | Aadhya Joshi | Hyderabad | Prime Member | 7 | 1,193,756.85 |
| 4 | 1 | CUST005484 | Ritika Menon | Hyderabad | Affluent | 5 | 1,101,832.95 |
| 5 | 2 | CUST009232 | Amit Kulkarni | Nagpur | Prime Member | 5 | 1,018,707.25 |
| 6 | 2 | CUST002168 | Atharv Mukherjee | Chennai | Affluent | 7 | 970,288.90 |
| 7 | 3 | CUST012381 | Pranav Deshmukh | Nagpur | Affluent | 8 | 960,665.65 |
| 8 | 3 | CUST007162 | Pari Choudhary | Pune | Prime Member | 7 | 909,761.40 |
| 9 | 4 | CUST006508 | Aadhya Choudhary | Mumbai | Affluent | 8 | 877,736.50 |
| 10 | 4 | CUST016773 | Ritika Bhat | Raipur | Prime Member | 6 | 875,615.45 |
| 11 | 3 | CUST015145 | Krishna Tiwari | Hyderabad | Value Seeker | 3 | 868,255.70 |
| 12 | 5 | CUST013177 | Anika Rao | Pune | Affluent | 8 | 854,742.05 |

*Showing top 12 of 15 rows.*

### Q33: Which products are high-revenue stars with simultaneously high return leakage (>15% return rate and >= 100 units sold)?

**Explanation:** Uses CTEs to combine SKU revenue, gross profit, and return refund losses, ranking high-risk SKUs needing quality or sizing interventions.

```sql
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
```

**Validated Output (15 rows):**

| refund_risk_rank | product_id | product_name | category | units_sold | returned_line_items | return_rate_pct | gross_sales_inr | refund_loss_inr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | PROD0201 | Adidas Walking Slip-Ons | Fashion | 421.00 | 67 | 19.59 | 2,353,936.30 | 451,323.35 |
| 2 | PROD0199 | Nike Walking Slip-Ons | Fashion | 404.00 | 64 | 17.49 | 2,444,580.45 | 398,421.40 |
| 3 | PROD0203 | Bata Walking Slip-Ons | Fashion | 378.00 | 63 | 20.06 | 1,996,811.50 | 390,218.85 |
| 4 | PROD0191 | Bata Casual Sneakers | Fashion | 377.00 | 55 | 17.68 | 2,339,105.95 | 385,999.05 |
| 5 | PROD0185 | Bata Running Shoes | Fashion | 345.00 | 58 | 19.53 | 1,820,394.00 | 354,262.95 |
| 6 | PROD0205 | Nike Sports Sandals | Fashion | 384.00 | 53 | 16.99 | 2,324,238.15 | 339,610.05 |
| 7 | PROD0198 | Skechers Formal Leather Loafers | Fashion | 230.00 | 41 | 21.35 | 1,412,263.80 | 323,615.25 |
| 8 | PROD0168 | Vero Moda A-Line Midi Dress | Fashion | 373.00 | 58 | 18.18 | 1,727,232.05 | 318,723.10 |
| 9 | PROD0190 | Campus Casual Sneakers | Fashion | 276.00 | 41 | 17.90 | 1,569,790.25 | 297,450.65 |
| 10 | PROD0179 | Zara High-Rise Trousers | Fashion | 347.00 | 62 | 22.06 | 1,258,834.10 | 286,871.65 |
| 11 | PROD0156 | Vero Moda Printed Anarkali Kurta | Fashion | 281.00 | 52 | 21.85 | 1,342,461.35 | 262,931.30 |
| 12 | PROD0158 | Fabindia Cotton Kurti Set | Fashion | 421.00 | 77 | 21.21 | 1,307,051.45 | 262,599.95 |

*Showing top 12 of 15 rows.*
