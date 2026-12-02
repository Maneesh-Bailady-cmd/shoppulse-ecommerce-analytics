# ShopPulse Power BI Dashboard Design & Implementation Blueprint

> [!NOTE]
> Power BI Desktop is not installed on the build host, so no `.pbix` binary file was generated in this repository. Instead, this folder provides the complete **Power BI implementation asset kit**:
> - [`dax_measures.dax`](file:///c:/Users/phant/Downloads/analytics/powerbi/dax_measures.dax): Ready-to-use DAX measure definitions for all 4 pages
> - [`shoppulse_theme.json`](file:///c:/Users/phant/Downloads/analytics/powerbi/shoppulse_theme.json): Corporate color theme JSON
> - Cleaned star-schema source CSVs in [`data/processed/`](file:///c:/Users/phant/Downloads/analytics/data/processed/)

---

## 1. Data Model & Star Schema Relationships

Load the 7 CSV tables from `data/processed/` and generate a `DimDate` table covering `2024-01-01` to `2025-12-31`:

```
DimDate[Date] (1) ──────────< (*) orders[order_date]
customers[customer_id] (1) ─< (*) orders[customer_id]
orders[order_id] (1) ───────< (*) order_items[order_id]
products[product_id] (1) ───< (*) order_items[product_id]
orders[order_id] (1) ───────< (*) payments[order_id]
orders[order_id] (1) ─────── (1)  deliveries[order_id]
order_items[order_item_id] (1) ── (0..1) returns[order_item_id]
```

**Power Query M Transformation Checklist:**
1. Promote headers and enforce explicit types (`Date`, `Decimal Number`, `Whole Number`, `Text`).
2. Add computed columns in `order_items`:
   - `GrossSales = [quantity] * [unit_price]`
   - `NetSales = [quantity] * [unit_price] - [discount]`
   - `DiscountPct = DIVIDE([discount], [GrossSales], 0)`
3. Add `PaymentChannel = if [payment_method] = "COD" then "COD" else "Prepaid"` in `orders`.
4. Add `DeliveryDays = Duration.Days([actual_delivery_date] - [order_date])` in `deliveries` (via merged `order_date`).

---

## 2. Dashboard Page Architecture

### Global Slicer Panel (Synced Across Pages)
- **Date Range / Year-Month** (`DimDate[Year]`, `DimDate[Month]`)
- **State / City Tier** (`customers[state]`, `customers[city]`)
- **Product Category** (`products[category]`)
- **Payment Method** (`orders[payment_method]`)

---

### Page 1: Executive Overview
**KPI Cards (Top Row):**
- `[Total Revenue]` (`₹76.77 Cr`), `[Active Orders]` (`59,488`), `[Total Customers]` (`16,799`), `[Average Order Value]` (`₹12,905`), `[Total Gross Profit]` (`₹12.38 Cr`), `[Return Rate %]` (`8.54%`)

**Visuals:**
1. **Monthly Revenue Trend** — Line & Clustered Column Chart (`DimDate[YearMonth]` vs `[Total Revenue]` and `[Revenue MoM %]`)
2. **Revenue by Category** — Horizontal Bar Chart (`products[category]` vs `[Total Revenue]`, tooltip `[Gross Margin %]`)
3. **Orders by Status** — Donut / Bar Chart (`orders[order_status]` vs `[Total Orders]`)
4. **Top 10 Products** — Ranked Bar Chart (`products[product_name]` Top N = 10 by `[Total Revenue]`)
5. **Revenue by State** — Filled Map / Choropleth of India (`customers[state]` vs `[Total Revenue]`, tooltip `[Cancellation Rate %]`)

---

### Page 2: Customer Analytics
**KPI Cards:** `[Repeat Customer Share %]`, `[Repeat Revenue Share %]`, `[Average Purchase Frequency]`, `[Estimated Customer LTV]`

**Visuals:**
1. **New vs Repeat Customers** — Stacked Column / Donut comparing 1-order vs 2+ order buyers
2. **Customer Segmentation** — Clustered Bar (`customers[customer_segment]` vs `[Estimated Customer LTV]` & `[Total Customers]`)
3. **RFM Analysis** — Treemap / Scatter (`RFM Segment` customer count vs average monetary CLV)
4. **Customer Retention** — Matrix Heatmap (Acquisition Cohort Month × Month Offset 0–6 retention %)
5. **Purchase Frequency Distribution** — Histogram of orders per customer (`1`, `2`, `3`, `4`, `5+`)

---

### Page 3: Product Analytics
**KPI Cards:** `[Total Units Sold]`, `[Total Gross Profit]`, `[Gross Margin %]`, `[Average Discount %]`

**Visuals:**
1. **Bestselling Products** — Table with Conditional Data Bars (`product_name`, `category`, `[Total Units Sold]`, `[Total Revenue]`, `[Gross Margin %]`)
2. **Revenue vs Profit by Category** — Clustered Bar (`products[category]` vs `[Total Revenue]` & `[Total Gross Profit]`)
3. **Discount Analysis** — Combo Chart (Discount Band vs `[Total Revenue]` & `[Gross Margin %]`)
4. **Product Return Rates** — Scatter Plot (`[Total Units Sold]` on X, `[Return Rate %]` on Y, `[Total Refunds]` as bubble size) to spotlight high-return stars

---

### Page 4: Operations Analytics
**KPI Cards:** `[On-Time Delivery %]` (`85.89%`), `[Delayed Order Rate %]` (`14.11%`), `[Avg Delivery Days]` (`3.36`), `[Cancellation Rate %]` (`8.48%`), `[Payment Success Rate %]`

**Visuals:**
1. **Delivery Performance by State** — Bar Chart (`customers[state]` vs `[Avg Delivery Days]` with national benchmark line)
2. **Delayed Orders Trend** — Monthly Area Chart (`[Delayed Order Rate %]` highlighting Monsoon & Festive spikes)
3. **Cancellation Analysis** — Clustered Bar (`orders[payment_method]` vs `[Cancellation Rate %]`, contrasting COD `18.3%` vs Prepaid `5.6%`)
4. **Return Reasons** — Horizontal Bar (`returns[return_reason]` vs `[Returned Items]` & `[Total Refunds]`)
5. **Payment Method Performance** — Matrix (`payment_method` × `Success`, `Failed`, `Refunded`, `Pending`, `[Payment Success Rate %]`)
