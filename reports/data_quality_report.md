# ShopPulse Data Quality & Cleaning Report

## 1. Executive Audit Summary

All raw source CSVs in `data/raw/` were preserved untouched. The automated ETL pipeline (`src/data_cleaning.py`) profiled, deduplicated, standardized, validated, and enforced referential integrity across all 7 relational tables.

| Table | Raw Rows | Cleaned Rows | Rows Removed / Remediated | Raw Missing Cells | Raw Exact Duplicates |
|---|---:|---:|---:|---:|---:|
| `customers` | 18,085 | 18,000 | 85 | 236 | 85 |
| `products` | 602 | 600 | 2 | 0 | 0 |
| `orders` | 65,152 | 65,000 | 152 | 0 | 150 |
| `order_items` | 101,767 | 101,553 | 214 | 323 | 210 |
| `payments` | 67,847 | 67,757 | 90 | 110 | 90 |
| `deliveries` | 65,060 | 65,000 | 60 | 10,423 | 60 |
| `returns` | 7,889 | 7,842 | 47 | 0 | 45 |

## 2. Table-by-Table Cleaning Decisions & Findings

### `customers`
- **Raw Shape:** 18,085 rows × 7 columns
- **Missing Values Detected:** `age_group` (140), `city` (96)
- **Cleaning Actions:**
  - Removed 85 duplicate customer records on customer_id.
  - Standardized 280 city alias variants (e.g., Bangalore->Bengaluru, Bombay->Mumbai) and imputed 95 missing cities via state mode.
  - Imputed 140 missing age_group values with modal cohort '25-34'.
  - Standardized 450 non-ISO registration_date strings to YYYY-MM-DD.

### `products`
- **Raw Shape:** 602 rows × 7 columns
- **Missing Values Detected:** None
- **Cleaning Actions:**
  - Removed 0 duplicate product records.
  - Parsed 24 currency-formatted selling_price strings and 0 cost_price strings.
  - Normalized 30 inconsistent category casing/typo values.
  - Removed 2 invalid SKU records violating price > 0 and cost_price < selling_price.

### `orders`
- **Raw Shape:** 65,152 rows × 6 columns
- **Missing Values Detected:** None
- **Cleaning Actions:**
  - Removed 150 duplicate order rows.
  - Standardized 340 payment_method variants and 150 order_status casing variants.
  - Cleaned 220 currency-formatted total_amount values and 600 non-ISO order_date strings.
  - Removed 1 invalid order records (negative/null amount or date) and 1 orphan customer_id orders.

### `order_items`
- **Raw Shape:** 101,767 rows × 6 columns
- **Missing Values Detected:** `discount` (323)
- **Cleaning Actions:**
  - Removed 210 duplicate order_item rows.
  - Imputed 320 missing discount values as 0.00 INR.
  - Removed 1 invalid line items (quantity <= 0 or price <= 0). Outlier check (99.9th pct = 3): removed 2 extreme quantity anomalies [999, 500].
  - Removed 1 orphan order_items referencing missing order_id or product_id.

### `payments`
- **Raw Shape:** 67,847 rows × 5 columns
- **Missing Values Detected:** `payment_status` (110)
- **Cleaning Actions:**
  - Removed 90 duplicate payment records.
  - Normalized 140 payment_method strings, imputed 110 missing payment_status entries from order_status, and removed 0 orphan payment records.

### `deliveries`
- **Raw Shape:** 65,060 rows × 6 columns
- **Missing Values Detected:** `dispatch_date` (4,158), `actual_delivery_date` (6,265)
- **Cleaning Actions:**
  - Removed 60 duplicate delivery rows.
  - Removed 0 orphan delivery rows and repaired 25 chronological inversions (actual_delivery_date < dispatch_date).

### `returns`
- **Raw Shape:** 7,889 rows × 5 columns
- **Missing Values Detected:** None
- **Cleaning Actions:**
  - Removed 46 duplicate return rows.
  - Standardized 150 return_date formats, removed 1 orphan returns, and dropped 0 chronologically invalid returns (return_date < order_date).

## 3. Referential Integrity & Cross-Table Validation

- **Order Total Reconciliation:** Verified `orders.total_amount == SUM(quantity * unit_price - discount)` across all orders; reconciled **254** header/line-item discrepancies (caused by removed extreme quantity outliers).
- **Foreign Key Integrity:** **100% pass** across all 6 FK edges (`orders->customers`, `order_items->orders`, `order_items->products`, `payments->orders`, `deliveries->orders`, `returns->order_items`).
- **Chronological Integrity:** **100% pass** for `registration_date <= order_date`, `dispatch_date <= actual_delivery_date`, and `order_date <= return_date`.
