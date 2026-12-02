# ShopPulse — E-Commerce Business Intelligence & Customer Analytics Platform

![Python](https://img.shields.io/badge/Python-3.12%2B-blue?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-PostgreSQL%20%2F%20DuckDB-336791?logo=postgresql&logoColor=white)
![Excel](https://img.shields.io/badge/Excel-Dynamic%20Workbook-217346?logo=microsoft-excel&logoColor=white)
![PowerBI](https://img.shields.io/badge/Power%20BI-DAX%20%26%20Star%20Schema-F2C811?logo=powerbi&logoColor=black)
![Streamlit](https://img.shields.io/badge/Streamlit-Analytics%20App-FF4B4B?logo=streamlit&logoColor=white)

## 1. Project Introduction

**ShopPulse** is an end-to-end Data Engineering, Business Intelligence, and Customer Analytics project modeled on the analytical operations of a large Indian multi-category e-commerce marketplace (similar in scale and business context to Flipkart).

Spanning **24 months (January 2024 – December 2025)** across **65,000 cleaned orders**, **101,553 order line items**, **18,000 customers**, **600 SKUs**, **67,757 payment transactions**, **65,000 delivery records**, and **7,842 returns**, the project covers the complete analytics lifecycle: raw data ingestion, automated ETL cleaning, 3NF relational modeling, 33 tiered SQL analytical queries, statistical EDA, dynamic Excel reporting, Power BI semantic modeling, Streamlit presentation, and 16 quantified management recommendations.

---

## 2. Business Problem & Objectives

### Business Problem
Fast-growing Indian e-commerce marketplaces face simultaneous margin, conversion, and reverse-logistics pressures:
- High-ticket **Electronics** drives top-line GMV while compressing blended gross margins.
- **Cash on Delivery (COD)** expands Tier-2/3 reach but introduces elevated order cancellations and doorstep refusals.
- **Fashion** sizing mismatches and **Electronics** transit defects trigger costly refund leakage.
- **Last-mile SLA disparities** between Tier-1 metros and East/Tier-3 hubs erode customer retention.

### Project Objectives
1. Design a normalized **3NF relational schema** enforcing primary keys, foreign keys, and business constraints.
2. Build an **automated Python ETL & data-cleaning pipeline** that preserves raw files untouched and audits every remediation step.
3. Answer **33 progressive SQL business questions** (Beginner → Intermediate → Advanced CTEs, Window Functions, Cohort Retention, and RFM).
4. Perform **statistical EDA** in Python (Chi-square hypothesis tests, Pearson correlation, CLV, RFM, and cohort heatmaps).
5. Deliver **BI reporting layers** across Microsoft Excel, Power BI asset blueprints, and a Streamlit analytics application.
6. Synthesize **16 evidence-backed business insights** linking operational levers directly to financial KPIs.

---

## 3. Tools & Technologies

| Layer | Technologies Used |
|---|---|
| **Programming & ETL** | Python 3.14, Pandas, NumPy, SciPy |
| **Visualization & Notebooks** | Matplotlib, Seaborn, Altair, Jupyter Notebooks |
| **Database & SQL** | PostgreSQL DDL (`sql/schema.sql`), `psycopg2`, DuckDB (validated local SQL execution) |
| **Spreadsheet Analytics** | Microsoft Excel (`openpyxl`: `XLOOKUP`, `SUMIFS`, `COUNTIFS`, `IF`, Conditional Formatting, Charts) |
| **BI & Dashboarding** | Power BI (DAX Measures Library, Theme JSON, Star Schema Docs) + Streamlit (`dashboard/app.py`) |
| **Version Control** | Git & GitHub |

---

## 4. Dataset Description & Database Schema

The warehouse consists of **7 relational tables** documented in [`data/README.md`](data/README.md) and defined in [`sql/schema.sql`](sql/schema.sql):

```
customers (1) ──────< (N) orders (1) ──────< (N) order_items (1) ────── (0..1) returns
                            │   │                    ▲
                            │   │                    │ (N)
                            │   └──── (1) deliveries │
                            └────────< (N) payments  └─── products (1)
```

| Table | Raw Rows | Cleaned Rows | Key Columns |
|---|---:|---:|---|
| `customers` | 18,085 | 18,000 | `customer_id` (PK), `age_group`, `city`, `state`, `registration_date`, `customer_segment` |
| `products` | 602 | 600 | `product_id` (PK), `category`, `subcategory`, `brand`, `selling_price`, `cost_price` |
| `orders` | 65,152 | 65,000 | `order_id` (PK), `customer_id` (FK), `order_date`, `order_status`, `payment_method`, `total_amount` |
| `order_items` | 101,767 | 101,553 | `order_item_id` (PK), `order_id` (FK), `product_id` (FK), `quantity`, `unit_price`, `discount` |
| `payments` | 67,847 | 67,757 | `payment_id` (PK), `order_id` (FK), `payment_method`, `payment_status`, `payment_amount` |
| `deliveries` | 65,060 | 65,000 | `delivery_id` (PK), `order_id` (FK), `dispatch_date`, `estimated_delivery_date`, `actual_delivery_date`, `delivery_status` |
| `returns` | 7,889 | 7,842 | `return_id` (PK), `order_item_id` (FK), `return_date`, `return_reason`, `refund_amount` |

---

## 5. Data Cleaning Workflow

The pipeline in [`src/data_cleaning.py`](src/data_cleaning.py) reads unmodified files from `data/raw/`, outputs clean CSVs to `data/processed/`, and logs full diagnostics to [`reports/data_quality_report.md`](reports/data_quality_report.md):
- **Deduplication:** Removed `85` customer, `150` order, `210` order-item, `90` payment, `60` delivery, and `46` return duplicates.
- **Standardization:** Normalized Indian city aliases (`Bangalore` → `Bengaluru`, `Bombay` → `Mumbai`, `New Delhi` → `Delhi`), fixed category typos (`Electrnics` → `Electronics`), unified payment methods (`Cash on Delivery` → `COD`, `upi` → `UPI`), and parsed heterogeneous date strings (`DD/MM/YYYY`, `DD-Mon-YYYY`, `YYYY/MM/DD`) to ISO `YYYY-MM-DD`.
- **Currency & Type Repair:** Stripped `₹`, `Rs.`, and commas from numeric price/amount strings.
- **Missing Value Imputation:** Imputed missing `city` via state mode, `age_group` via modal cohort (`25-34`), `discount` as `0.00`, and `payment_status` deterministically from `order_status`.
- **Outlier & Constraint Validation:** Dropped invalid negative/cost-exceeding SKUs, removed extreme quantity glitches (`999`, `500`), repaired `25` chronological delivery inversions (`actual_delivery_date < dispatch_date`), dropped orphan foreign keys, and reconciled `254` order header totals against line-item sums.

---

## 6. SQL Analytics (33 Validated Queries)

All 33 queries are organized by complexity and validated via [`src/sql_runner.py`](src/sql_runner.py) with actual query outputs documented in [`reports/sql_query_results.md`](reports/sql_query_results.md):

- **Beginner ([`sql/beginner_queries.sql`](sql/beginner_queries.sql), Q01–Q11):** Platform GMV & AOV, order status breakdown, customer segments, top states, category catalog pricing, payment mix, return reasons, and high-value orders.
- **Intermediate ([`sql/intermediate_queries.sql`](sql/intermediate_queries.sql), Q12–Q22):** Category revenue & gross margin (`JOIN` + `WHERE`), COD vs Prepaid cancellation rates (`CASE WHEN`), state cancellation hotspots (`HAVING`), high-return subcategories (`LEFT JOIN`), discount band margin erosion, repeat vs one-time revenue share (subqueries), and monthly `DATE_TRUNC` trends.
- **Advanced ([`sql/advanced_queries.sql`](sql/advanced_queries.sql), Q23–Q33):** MoM growth (`LAG`) & cumulative revenue running totals, Top 3 SKUs per category (`DENSE_RANK`), State revenue Pareto (`RANK` + window sum), 6-tier RFM segmentation (`NTILE(4)`), 2024 monthly cohort retention matrix, repeat purchase interval (`LEAD`), YoY monthly comparisons, delayed-delivery return impact, and high-risk refund SKUs.

---

## 7. Exploratory Data Analysis & Visual Findings

### Monthly Revenue Trajectory & YoY Growth (+125.2%)
![Monthly Revenue and YoY Trend](screenshots/01_monthly_revenue_yoy_trend.png)

### Category Revenue Scale vs. Margin Profitability
![Category Revenue vs Margin](screenshots/02_category_revenue_margin.png)

### Customer RFM Segmentation & Repeat Buyer Leverage
![Customer RFM and Repeat Split](screenshots/03_customer_rfm_and_repeat.png)

### 2024 Monthly Acquisition Cohort Retention Heatmap
![Cohort Retention Heatmap](screenshots/04_cohort_retention_heatmap.png)

### Payment Behavior: COD vs. Prepaid Cancellation Gap
![Payment COD vs Prepaid](screenshots/05_payment_cod_vs_prepaid.png)

### Reverse Logistics & Return Leakage Diagnostics
![Returns Analysis](screenshots/06_returns_analysis.png)

### State-Wise Delivery SLA Performance
![Delivery Regional SLA](screenshots/07_delivery_regional_sla.png)

### Discount Depth Trade-Off: Margin Erosion & Return Spike
![Discount Impact Analysis](screenshots/08_discount_impact_analysis.png)

---

## 8. Key Findings & Business Recommendations

Full 5-part structured analysis for all **16 insights** is documented in [`reports/business_insights.md`](reports/business_insights.md) and [`reports/executive_summary.md`](reports/executive_summary.md).

| KPI / Dimension | Verified Metric | Key Actionable Recommendation |
|---|---|---|
| **Net Realized Revenue** | **₹76.77 Cr** (`₹71.27 Cr` post-refunds) | Pre-stock regional hubs ahead of Oct/Nov festive surge (`+72.8%` daily lift) |
| **Gross Profit & Margin** | **₹12.38 Cr** (`16.13%` blended margin) | Cap Electronics markdowns; cross-sell Fashion (`36.6%`) & Beauty (`40.6%`) |
| **COD vs Prepaid Cancel** | **17.71% vs 5.95%** (`p < 0.0001`) | Add OTP COD verification & instant `2–3%` UPI prepaid checkout nudges |
| **Repeat Buyer Revenue** | **95.06%** (`₹72.98 Cr` from `83.1%` buyers) | Launch 30-day second-order triggers & win-back offers for `819` At-Risk High-Value buyers |
| **Returns & Refund Loss** | **8.54% item rate** (`₹5.49 Cr` refunds) | Add AI size-fit guides in Fashion (`15.7%` returns) & QC packaging for Electronics (`54%` of ₹ refunds) |
| **Delivery SLA Gap** | **3.36d avg** (`85.89%` on-time) | Open East-India micro-hubs (Guwahati `7.77d`, Patna `6.59d`) to cut late-delivery returns (`10.06%` vs `8.29%`) |

---

## 9. BI Deliverables: Excel, Power BI Assets & Streamlit

- **Microsoft Excel ([`excel/ShopPulse_Analytics.xlsx`](excel/ShopPulse_Analytics.xlsx)):** 7-sheet workbook featuring `Executive_Summary`, `Monthly_Sales_Report`, `Pivot_Summary_Tables`, `Product_Lookup_Tool` (`XLOOKUP`), `Cleaned_Products`, `Cleaned_Orders` (all 65,000 orders), and `Raw_Data_Sample` powered by live `SUMIFS`, `COUNTIFS`, `IF`, Conditional Formatting, and native Excel charts.
- **Power BI Blueprint ([`powerbi/`](powerbi/)):** Contains [`dashboard_documentation.md`](powerbi/dashboard_documentation.md), [`dax_measures.dax`](powerbi/dax_measures.dax), and [`shoppulse_theme.json`](powerbi/shoppulse_theme.json) covering all 4 dashboard pages (Executive, Customer, Product, Operations).
- **Streamlit App ([`dashboard/app.py`](dashboard/app.py)):** Interactive 6-page BI application with global date, state, category, and payment filters.

---

## 10. Repository Structure

```
ShopPulse-Ecommerce-Analytics/
├── data/
│   ├── raw/                        # Unmodified raw CSVs with realistic defects
│   ├── processed/                  # Cleaned relational CSVs + JSON audit/metrics
│   └── README.md                   # Data dictionary & ER diagram
├── notebooks/
│   ├── 01_Data_Cleaning.ipynb
│   ├── 02_EDA.ipynb
│   ├── 03_Customer_Analytics.ipynb
│   └── 04_Business_Insights.ipynb
├── sql/
│   ├── schema.sql                  # PostgreSQL 3NF DDL + indexes
│   ├── beginner_queries.sql        # Q01–Q11
│   ├── intermediate_queries.sql    # Q12–Q22
│   └── advanced_queries.sql        # Q23–Q33
├── excel/
│   └── ShopPulse_Analytics.xlsx
├── powerbi/
│   ├── dashboard_documentation.md
│   ├── dax_measures.dax
│   └── shoppulse_theme.json
├── src/
│   ├── data_generator.py
│   ├── data_cleaning.py
│   ├── load_postgres.py
│   ├── sql_runner.py
│   ├── analysis.py
│   ├── visualizations.py
│   ├── build_excel.py
│   └── build_notebooks.py
├── dashboard/
│   └── app.py
├── reports/
│   ├── data_quality_report.md
│   ├── sql_query_results.md
│   ├── business_insights.md
│   └── executive_summary.md
├── screenshots/                    # 8 analytical EDA PNG charts
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 11. How to Reproduce the Analysis

1. **Create environment & install dependencies:**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate      # Windows
   pip install -r requirements.txt
   ```
2. **Generate raw data, run ETL cleaning, and compute EDA + charts:**
   ```bash
   python src/data_generator.py
   python src/data_cleaning.py
   python src/analysis.py
   python src/visualizations.py
   ```
3. **Validate all 33 SQL queries locally (or load into PostgreSQL):**
   ```bash
   python src/sql_runner.py
   # Optional live PostgreSQL load:
   # set SHOPPULSE_PG_URI=postgresql://postgres:password@localhost:5432/shoppulse
   # python src/load_postgres.py
   ```
4. **Rebuild Excel workbook & launch Streamlit dashboard:**
   ```bash
   python src/build_excel.py
   streamlit run dashboard/app.py
   ```

---

## 12. Project Limitations

- **Synthetic Simulation:** Data was programmatically generated (`SEED=42`) to mirror realistic Indian e-commerce dynamics rather than extracted from proprietary company production logs.
- **PostgreSQL Execution Environment:** Standard PostgreSQL DDL (`sql/schema.sql`), loader (`src/load_postgres.py`), and 33 PostgreSQL-dialect queries were authored; because no PostgreSQL daemon is installed on the build host, all 33 queries were executed and validated against the cleaned relational tables using DuckDB rather than a live PostgreSQL server.
- **Power BI Binary File:** Power BI Desktop is not installed on the build host, so a `.pbix` binary file was not generated; instead, complete DAX measures, theme JSON, star-schema specifications, and Power Query instructions are provided in `powerbi/`.
- **Excel Pivot Objects:** `excel/ShopPulse_Analytics.xlsx` implements dynamic multi-dimensional `SUMIFS`/`COUNTIFS` cross-tabs, `XLOOKUP`, `IF`, Conditional Formatting, and native Excel charts via `openpyxl`; native interactive Excel PivotCache objects must be inserted via Excel Desktop GUI if desired.
