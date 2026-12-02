# ShopPulse Dataset & Data Dictionary

This folder stores the raw and cleaned relational datasets powering **ShopPulse: E-Commerce Business Intelligence & Customer Analytics Platform**.

## Folder Structure

- `data/raw/`: Unmodified raw CSV exports containing realistic operational data quality issues (missing values, duplicates, mixed date formats, currency formatting strings, casing inconsistencies, and invalid boundary records). **Never modified by pipeline scripts.**
- `data/processed/`: Validated, deduplicated, standardized CSVs ready for PostgreSQL ingestion, Python EDA, Excel modeling, Power BI, and Streamlit. Also includes `cleaning_summary.json`.

---

## Entity-Relationship Overview

```
customers (1) ──────< (N) orders (1) ──────< (N) order_items (1) ────── (0..1) returns
                            │   │                    ▲
                            │   │                    │ (N)
                            │   └──── (1) deliveries │
                            └────────< (N) payments  └─── products (1)
```

---

## Data Dictionary

### 1. `customers`
| Column | Type | Constraint | Description |
|---|---|---|---|
| `customer_id` | VARCHAR(20) | PRIMARY KEY | Unique customer identifier (`CUST000001`) |
| `customer_name` | VARCHAR(120) | NOT NULL | Full name of customer |
| `age_group` | VARCHAR(20) | NOT NULL | Age bracket: `18-24`, `25-34`, `35-44`, `45-54`, `55+` |
| `city` | VARCHAR(80) | NOT NULL | Standardized Indian city name (e.g., `Bengaluru`, `Mumbai`) |
| `state` | VARCHAR(80) | NOT NULL | Indian state or union territory |
| `registration_date` | DATE | NOT NULL | Account sign-up date (`YYYY-MM-DD`) |
| `customer_segment` | VARCHAR(30) | NOT NULL | Behavioral tier: `Mass Market`, `Value Seeker`, `Prime Member`, `Affluent` |

### 2. `products`
| Column | Type | Constraint | Description |
|---|---|---|---|
| `product_id` | VARCHAR(20) | PRIMARY KEY | Unique SKU identifier (`PROD0001`) |
| `product_name` | VARCHAR(200) | NOT NULL | Descriptive SKU title |
| `category` | VARCHAR(80) | NOT NULL | Top-level category (`Electronics`, `Fashion`, `Home & Kitchen`, `Beauty & Personal Care`, `Appliances`, `Books & Stationery`, `Sports & Fitness`) |
| `subcategory` | VARCHAR(80) | NOT NULL | Subcategory classification |
| `brand` | VARCHAR(80) | NOT NULL | Product brand name |
| `selling_price` | NUMERIC(12,2) | NOT NULL, > 0 | Listed MRP/selling price in INR (₹) |
| `cost_price` | NUMERIC(12,2) | NOT NULL, < selling_price | Unit procurement/COGS cost in INR (₹) |

### 3. `orders`
| Column | Type | Constraint | Description |
|---|---|---|---|
| `order_id` | VARCHAR(20) | PRIMARY KEY | Unique order identifier (`ORD000001`) |
| `customer_id` | VARCHAR(20) | FK -> `customers` | Customer placing the order |
| `order_date` | DATE | NOT NULL | Order placement date (`2024-01-01` to `2025-12-31`) |
| `order_status` | VARCHAR(30) | NOT NULL | `Delivered`, `Cancelled`, `Returned`, `Shipped`, `Processing` |
| `payment_method` | VARCHAR(30) | NOT NULL | Chosen checkout method (`UPI`, `COD`, `Credit Card`, `Debit Card`, `Net Banking`, `Wallet`) |
| `total_amount` | NUMERIC(12,2) | NOT NULL, >= 0 | Net order amount in INR: `SUM(quantity * unit_price - discount)` |

### 4. `order_items`
| Column | Type | Constraint | Description |
|---|---|---|---|
| `order_item_id` | VARCHAR(24) | PRIMARY KEY | Unique line-item identifier (`ITEM000001`) |
| `order_id` | VARCHAR(20) | FK -> `orders` | Parent order ID |
| `product_id` | VARCHAR(20) | FK -> `products` | Purchased product SKU |
| `quantity` | INTEGER | NOT NULL, > 0 | Units ordered |
| `unit_price` | NUMERIC(12,2) | NOT NULL, > 0 | Unit selling price at checkout in INR |
| `discount` | NUMERIC(12,2) | NOT NULL, >= 0 | Total line-item discount applied in INR (`line_net = quantity * unit_price - discount`) |

### 5. `payments`
| Column | Type | Constraint | Description |
|---|---|---|---|
| `payment_id` | VARCHAR(24) | PRIMARY KEY | Unique payment transaction ID (`PAY000001`) |
| `order_id` | VARCHAR(20) | FK -> `orders` | Associated order ID (an order may have an initial failed attempt followed by a retry) |
| `payment_method` | VARCHAR(30) | NOT NULL | `UPI`, `COD`, `Credit Card`, `Debit Card`, `Net Banking`, `Wallet` |
| `payment_status` | VARCHAR(20) | NOT NULL | `Success`, `Failed`, `Pending`, `Refunded` |
| `payment_amount` | NUMERIC(12,2) | NOT NULL, >= 0 | Transaction amount in INR |

### 6. `deliveries`
| Column | Type | Constraint | Description |
|---|---|---|---|
| `delivery_id` | VARCHAR(24) | PRIMARY KEY | Unique shipment ID (`DEL000001`) |
| `order_id` | VARCHAR(20) | UNIQUE FK -> `orders` | Associated order ID |
| `dispatch_date` | DATE | NULLABLE | Date dispatched from fulfillment hub (NULL if cancelled pre-dispatch) |
| `estimated_delivery_date` | DATE | NOT NULL | Promised delivery ETA |
| `actual_delivery_date` | DATE | NULLABLE | Actual delivery completion date (NULL if in transit, cancelled, or failed) |
| `delivery_status` | VARCHAR(30) | NOT NULL | `Delivered`, `Delayed`, `In Transit`, `Cancelled`, `Failed Delivery` |

### 7. `returns`
| Column | Type | Constraint | Description |
|---|---|---|---|
| `return_id` | VARCHAR(24) | PRIMARY KEY | Unique return request ID (`RET000001`) |
| `order_item_id` | VARCHAR(24) | UNIQUE FK -> `order_items` | Returned line item |
| `return_date` | DATE | NOT NULL | Date return was initiated |
| `return_reason` | VARCHAR(80) | NOT NULL | Standardized return reason |
| `refund_amount` | NUMERIC(12,2) | NOT NULL, >= 0 | Refund credited in INR |
