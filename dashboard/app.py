"""
ShopPulse: E-Commerce Business Intelligence & Customer Analytics Platform
-------------------------------------------------------------------------
Clean, executive-grade Streamlit presentation interface over the validated
ShopPulse relational datasets (65,000 orders across 2024-2025).

Run locally:
    streamlit run dashboard/app.py
"""

from __future__ import annotations

import json
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"

st.set_page_config(
    page_title="ShopPulse | E-Commerce Business Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Restrained enterprise BI CSS (no flashy gradients or clutter)
st.markdown(
    """
    <style>
        .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
        div[data-testid="stMetric"] {
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 6px;
            padding: 12px 16px;
        }
        h1, h2, h3 { color: #0F172A; }
    </style>
    """,
    unsafe_allow_html=True,
)


def fmt_inr(val: float) -> str:
    if abs(val) >= 1e7:
        return f"₹{val / 1e7:,.2f} Cr"
    if abs(val) >= 1e5:
        return f"₹{val / 1e5:,.2f} L"
    return f"₹{val:,.0f}"


@st.cache_data(show_spinner="Loading ShopPulse warehouse tables...")
def load_data() -> dict[str, pd.DataFrame]:
    customers = pd.read_csv(PROC_DIR / "customers.csv", parse_dates=["registration_date"])
    products = pd.read_csv(PROC_DIR / "products.csv")
    orders = pd.read_csv(PROC_DIR / "orders.csv", parse_dates=["order_date"])
    order_items = pd.read_csv(PROC_DIR / "order_items.csv")
    payments = pd.read_csv(PROC_DIR / "payments.csv")
    deliveries = pd.read_csv(
        PROC_DIR / "deliveries.csv",
        parse_dates=["dispatch_date", "estimated_delivery_date", "actual_delivery_date"],
    )
    returns = pd.read_csv(PROC_DIR / "returns.csv", parse_dates=["return_date"])

    items_full = (
        order_items.merge(orders, on="order_id", how="inner")
        .merge(products, on="product_id", how="inner")
        .merge(customers[["customer_id", "city", "state", "customer_segment", "age_group"]], on="customer_id", how="inner")
        .merge(returns[["order_item_id", "return_id", "return_date", "return_reason", "refund_amount"]], on="order_item_id", how="left")
    )
    items_full["gross_sales"] = items_full["quantity"] * items_full["unit_price"]
    items_full["net_sales"] = items_full["gross_sales"] - items_full["discount"]
    items_full["gross_profit"] = items_full["net_sales"] - (items_full["quantity"] * items_full["cost_price"])
    items_full["is_returned"] = items_full["return_id"].notna()

    orders_full = orders.merge(customers[["customer_id", "city", "state", "customer_segment", "age_group"]], on="customer_id", how="left")
    orders_full["order_month"] = orders_full["order_date"].dt.to_period("M").astype(str)

    return {
        "customers": customers,
        "products": products,
        "orders": orders_full,
        "items": items_full,
        "payments": payments,
        "deliveries": deliveries,
        "returns": returns,
    }


@st.cache_data
def load_metadata() -> tuple[dict, dict]:
    eda = json.loads((PROC_DIR / "eda_metrics.json").read_text(encoding="utf-8"))
    cleaning = json.loads((PROC_DIR / "cleaning_summary.json").read_text(encoding="utf-8"))
    return eda, cleaning


def main() -> None:
    data = load_data()
    eda_metrics, cleaning_summary = load_metadata()

    st.sidebar.title("ShopPulse BI")
    st.sidebar.caption("Indian E-Commerce Analytics Platform")

    page = st.sidebar.radio(
        "Navigation",
        [
            "Project & Dataset Overview",
            "Executive Business KPIs & Sales",
            "Customer Analytics & RFM",
            "Product & Margin Analytics",
            "Operations: Payments, Delivery & Returns",
            "Business Insights & Recommendations",
        ],
    )

    st.sidebar.markdown("---")
    st.sidebar.subheader("Global Filters")
    min_d = data["orders"]["order_date"].min().date()
    max_d = data["orders"]["order_date"].max().date()
    date_range = st.sidebar.date_input("Order Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d)
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_d, end_d = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
    else:
        start_d, end_d = pd.Timestamp(min_d), pd.Timestamp(max_d)

    all_states = sorted(data["customers"]["state"].unique().tolist())
    sel_states = st.sidebar.multiselect("States (Empty = All)", all_states, default=[])

    all_cats = sorted(data["products"]["category"].unique().tolist())
    sel_cats = st.sidebar.multiselect("Categories (Empty = All)", all_cats, default=[])

    all_pay = sorted(data["orders"]["payment_method"].unique().tolist())
    sel_pay = st.sidebar.multiselect("Payment Methods (Empty = All)", all_pay, default=[])

    # Apply filters cleanly
    ord_f = data["orders"][(data["orders"]["order_date"] >= start_d) & (data["orders"]["order_date"] <= end_d)].copy()
    item_f = data["items"][(data["items"]["order_date"] >= start_d) & (data["items"]["order_date"] <= end_d)].copy()

    if sel_states:
        ord_f = ord_f[ord_f["state"].isin(sel_states)]
        item_f = item_f[item_f["state"].isin(sel_states)]
    if sel_pay:
        ord_f = ord_f[ord_f["payment_method"].isin(sel_pay)]
        item_f = item_f[item_f["payment_method"].isin(sel_pay)]
    if sel_cats:
        item_f = item_f[item_f["category"].isin(sel_cats)]
        valid_oids = set(item_f["order_id"].unique())
        ord_f = ord_f[ord_f["order_id"].isin(valid_oids)]

    active_ord = ord_f[ord_f["order_status"] != "Cancelled"]
    active_items = item_f[item_f["order_status"] != "Cancelled"]
    fulfilled_items = item_f[item_f["order_status"].isin(["Delivered", "Returned"])]

    # -----------------------------------------------------------------------
    # PAGE 1: PROJECT & DATASET OVERVIEW
    # -----------------------------------------------------------------------
    if page == "Project & Dataset Overview":
        st.title("ShopPulse: E-Commerce Business Intelligence Platform")
        st.markdown(
            "End-to-end analytical platform modeling an Indian multi-category e-commerce marketplace "
            "across **2024–2025** (`65,000` orders, `18,000` customers, `600` SKUs, `101,553` line items)."
        )

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Customers (Cleaned)", f"{len(data['customers']):,}")
        c2.metric("Product SKUs", f"{len(data['products']):,}")
        c3.metric("Total Orders", f"{len(data['orders']):,}")
        c4.metric("Order Line Items", f"{len(data['items']):,}")

        st.subheader("Data Quality & Cleaning Pipeline Summary")
        dq_rows = []
        for tbl, info in cleaning_summary["tables"].items():
            rp = info["raw_profile"]
            dq_rows.append(
                {
                    "Table": tbl,
                    "Raw Rows": rp["rows"],
                    "Cleaned Rows": info["clean_rows"],
                    "Removed / Remediated": rp["rows"] - info["clean_rows"],
                    "Raw Missing Cells": rp["missing_cells"],
                    "Raw Exact Duplicates": rp["exact_duplicate_rows"],
                }
            )
        st.dataframe(pd.DataFrame(dq_rows), width="stretch", hide_index=True)

        st.subheader("Relational Architecture & Stack")
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown(
                """
                - **Data Model (3NF):** `customers`, `products`, `orders`, `order_items`, `payments`, `deliveries`, `returns`
                - **ETL Pipeline:** Automated cleaning, deduplication, currency & date parsing, outlier investigation, and FK integrity checks (`src/data_cleaning.py`)
                - **SQL Analytics:** 33 PostgreSQL-standard queries across Beginner, Intermediate, and Advanced tiers (`sql/`)
                """
            )
        with col_b:
            st.markdown(
                """
                - **Python EDA & Statistics:** Cohort retention, RFM quartile segmentation, Chi-square & Pearson correlation tests (`src/analysis.py`)
                - **BI & Reporting:** Dynamic Excel workbook (`excel/ShopPulse_Analytics.xlsx`) + Power BI DAX/Theme blueprint (`powerbi/`)
                - **Actionable Strategy:** 16 quantified business insights with management action plans (`reports/business_insights.md`)
                """
            )

    # -----------------------------------------------------------------------
    # PAGE 2: EXECUTIVE KPIs & SALES
    # -----------------------------------------------------------------------
    elif page == "Executive Business KPIs & Sales":
        st.title("Executive Overview & Sales Performance")

        net_rev = float(active_items["net_sales"].sum())
        gross_profit = float(active_items["gross_profit"].sum())
        total_refunds = float(active_items["refund_amount"].sum())
        aov = float(active_ord["total_amount"].mean()) if len(active_ord) else 0.0
        cancel_rate = (ord_f["order_status"] == "Cancelled").mean() * 100.0 if len(ord_f) else 0.0
        ret_rate = fulfilled_items["is_returned"].mean() * 100.0 if len(fulfilled_items) else 0.0

        k1, k2, k3, k4, k5, k6 = st.columns(6)
        k1.metric("Net Revenue", fmt_inr(net_rev))
        k2.metric("Active Orders", f"{len(active_ord):,}")
        k3.metric("Active Customers", f"{active_ord['customer_id'].nunique():,}")
        k4.metric("Avg Order Value", fmt_inr(aov))
        k5.metric("Gross Profit", fmt_inr(gross_profit))
        k6.metric("Item Return Rate", f"{ret_rate:.2f}%")

        st.markdown("---")
        monthly = (
            active_items.assign(order_month=active_items["order_date"].dt.to_period("M").astype(str))
            .groupby("order_month", as_index=False)
            .agg(revenue=("net_sales", "sum"), orders=("order_id", "nunique"))
            .sort_values("order_month")
        )
        col_left, col_right = st.columns([1.4, 1])
        with col_left:
            st.subheader("Monthly Net Revenue Trend (₹)")
            chart_m = (
                alt.Chart(monthly)
                .mark_line(point=True, color="#1D4ED8", strokeWidth=2.5)
                .encode(
                    x=alt.X("order_month:N", title="Month"),
                    y=alt.Y("revenue:Q", title="Net Revenue (₹)"),
                    tooltip=["order_month", alt.Tooltip("revenue:Q", format=",.0f"), "orders"],
                )
                .properties(height=340)
            )
            st.altair_chart(chart_m, width="stretch")

        with col_right:
            st.subheader("Order Status Distribution")
            st_df = ord_f.groupby("order_status", as_index=False).agg(orders=("order_id", "count"))
            chart_st = (
                alt.Chart(st_df)
                .mark_bar(color="#0EA5E9")
                .encode(
                    x=alt.X("orders:Q", title="Order Count"),
                    y=alt.Y("order_status:N", sort="-x", title="Status"),
                    tooltip=["order_status", "orders"],
                )
                .properties(height=340)
            )
            st.altair_chart(chart_st, width="stretch")

        col_c1, col_c2 = st.columns(2)
        with col_c1:
            st.subheader("Revenue by Category")
            cat_df = (
                active_items.groupby("category", as_index=False)
                .agg(revenue=("net_sales", "sum"), profit=("gross_profit", "sum"))
                .sort_values("revenue", ascending=False)
            )
            chart_cat = (
                alt.Chart(cat_df)
                .mark_bar(color="#1D4ED8")
                .encode(
                    x=alt.X("revenue:Q", title="Net Revenue (₹)"),
                    y=alt.Y("category:N", sort="-x", title=None),
                    tooltip=["category", alt.Tooltip("revenue:Q", format=",.0f"), alt.Tooltip("profit:Q", format=",.0f")],
                )
                .properties(height=320)
            )
            st.altair_chart(chart_cat, width="stretch")

        with col_c2:
            st.subheader("Top 10 States by Active Revenue")
            st_rev = (
                active_items.groupby("state", as_index=False)
                .agg(revenue=("net_sales", "sum"), orders=("order_id", "nunique"))
                .sort_values("revenue", ascending=False)
                .head(10)
            )
            chart_sr = (
                alt.Chart(st_rev)
                .mark_bar(color="#10B981")
                .encode(
                    x=alt.X("revenue:Q", title="Net Revenue (₹)"),
                    y=alt.Y("state:N", sort="-x", title=None),
                    tooltip=["state", alt.Tooltip("revenue:Q", format=",.0f"), "orders"],
                )
                .properties(height=320)
            )
            st.altair_chart(chart_sr, width="stretch")

        st.caption(f"Filtered Summary — Cancellation Rate: {cancel_rate:.2f}% | Refunds Issued: {fmt_inr(total_refunds)}")

    # -----------------------------------------------------------------------
    # PAGE 3: CUSTOMER ANALYTICS & RFM
    # -----------------------------------------------------------------------
    elif page == "Customer Analytics & RFM":
        st.title("Customer Intelligence, RFM & Retention")

        buyer_df = pd.DataFrame(eda_metrics["buyer_split"])
        rfm_df = pd.DataFrame(eda_metrics["rfm_summary"])
        seg_df = pd.DataFrame(eda_metrics["segment_clv"])

        rep_row = buyer_df[buyer_df["buyer_type"] == "Repeat Customer"].iloc[0]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Repeat Customer Share", f"{rep_row['customer_share_pct']:.1f}%")
        c2.metric("Repeat Revenue Share", f"{rep_row['revenue_share_pct']:.1f}%")
        c3.metric("Repeat Customer Avg CLV", fmt_inr(rep_row["avg_clv"]))
        c4.metric("Champions Revenue Share", f"{rfm_df.loc[rfm_df['rfm_segment'] == 'Champions', 'revenue_share_pct'].iloc[0]:.1f}%")

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("RFM Behavioral Segments (Revenue & CLV)")
            chart_rfm = (
                alt.Chart(rfm_df)
                .mark_bar(color="#0EA5E9")
                .encode(
                    x=alt.X("total_revenue:Q", title="Total Revenue (₹)"),
                    y=alt.Y("rfm_segment:N", sort="-x", title=None),
                    tooltip=["rfm_segment", "customers", alt.Tooltip("avg_clv:Q", format=",.0f"), alt.Tooltip("total_revenue:Q", format=",.0f")],
                )
                .properties(height=330)
            )
            st.altair_chart(chart_rfm, width="stretch")

        with col2:
            st.subheader("Customer Tier CLV Comparison")
            st.dataframe(
                seg_df.rename(
                    columns={
                        "customer_segment": "Segment",
                        "active_customers": "Active Customers",
                        "avg_frequency": "Avg Orders",
                        "avg_clv": "Avg CLV (₹)",
                        "total_revenue": "Total Revenue (₹)",
                    }
                ),
                width="stretch",
                hide_index=True,
            )

        st.subheader("2024 Monthly Acquisition Cohort Retention Matrix (%)")
        cohort_df = pd.DataFrame.from_dict(eda_metrics["cohort_retention_pct"], orient="index")
        cohort_df.index.name = "Cohort Month"
        cohort_df.columns = [f"Month {c}" for c in cohort_df.columns]
        st.dataframe(cohort_df.style.format("{:.1f}%").background_gradient(cmap="YlGnBu", vmin=0, vmax=35), width="stretch")

    # -----------------------------------------------------------------------
    # PAGE 4: PRODUCT & MARGIN ANALYTICS
    # -----------------------------------------------------------------------
    elif page == "Product & Margin Analytics":
        st.title("Product Portfolio, Margin & Discount Analytics")

        cat_tbl = (
            active_items.groupby("category", as_index=False)
            .agg(
                units_sold=("quantity", "sum"),
                net_revenue=("net_sales", "sum"),
                gross_profit=("gross_profit", "sum"),
                total_discount=("discount", "sum"),
                returned_items=("is_returned", "sum"),
                line_items=("order_item_id", "count"),
            )
            .sort_values("net_revenue", ascending=False)
        )
        cat_tbl["gross_margin_pct"] = (cat_tbl["gross_profit"] * 100.0 / cat_tbl["net_revenue"]).round(2)
        cat_tbl["return_rate_pct"] = (cat_tbl["returned_items"] * 100.0 / cat_tbl["line_items"]).round(2)

        st.subheader("Category Profitability & Return Rate Matrix")
        st.dataframe(cat_tbl, width="stretch", hide_index=True)

        col_p1, col_p2 = st.columns(2)
        with col_p1:
            st.subheader("Top 10 Bestselling Products (by Revenue)")
            top10 = (
                active_items.groupby(["product_name", "category"], as_index=False)
                .agg(units_sold=("quantity", "sum"), net_revenue=("net_sales", "sum"), gross_profit=("gross_profit", "sum"))
                .sort_values("net_revenue", ascending=False)
                .head(10)
            )
            st.dataframe(top10, width="stretch", hide_index=True)

        with col_p2:
            st.subheader("Discount Depth vs. Realized Margin & Returns")
            disc_df = pd.DataFrame(eda_metrics["discount_impact"])
            st.dataframe(disc_df, width="stretch", hide_index=True)

        st.subheader("High-Return Star Products (>15% Return Rate, >=100 Units)")
        st.dataframe(pd.DataFrame(eda_metrics["high_return_star_products"]), width="stretch", hide_index=True)

    # -----------------------------------------------------------------------
    # PAGE 5: OPERATIONS ANALYTICS
    # -----------------------------------------------------------------------
    elif page == "Operations: Payments, Delivery & Returns":
        st.title("Operations: Payments, Logistics SLA & Reverse Logistics")

        o1, o2, o3, o4 = st.columns(4)
        o1.metric("COD Cancel Rate", f"{eda_metrics['statistical_tests']['cod_cancel_rate_pct']:.2f}%")
        o2.metric("Prepaid Cancel Rate", f"{eda_metrics['statistical_tests']['prepaid_cancel_rate_pct']:.2f}%")
        o3.metric("Avg Delivery Lead Time", f"{eda_metrics['kpis']['avg_delivery_days']:.2f} days")
        o4.metric("On-Time Delivery SLA", f"{eda_metrics['kpis']['on_time_delivery_pct']:.2f}%")

        col_o1, col_o2 = st.columns(2)
        with col_o1:
            st.subheader("Payment Method Cancellation & Transaction Success")
            pay_ord_df = pd.DataFrame(eda_metrics["payment_orders"])
            chart_pay = (
                alt.Chart(pay_ord_df)
                .mark_bar()
                .encode(
                    x=alt.X("payment_method:N", sort="-y", title="Payment Method"),
                    y=alt.Y("cancellation_rate_pct:Q", title="Cancellation Rate (%)"),
                    color=alt.condition(alt.datum.payment_method == "COD", alt.value("#EF4444"), alt.value("#1D4ED8")),
                    tooltip=["payment_method", "total_orders", "cancellation_rate_pct"],
                )
                .properties(height=320)
            )
            st.altair_chart(chart_pay, width="stretch")

        with col_o2:
            st.subheader("Return Reasons & Refund Impact")
            ret_df = pd.DataFrame(eda_metrics["return_reasons"])
            chart_ret = (
                alt.Chart(ret_df)
                .mark_bar(color="#F59E0B")
                .encode(
                    x=alt.X("total_refund:Q", title="Total Refund (₹)"),
                    y=alt.Y("return_reason:N", sort="-x", title=None),
                    tooltip=["return_reason", "return_count", "share_pct", alt.Tooltip("total_refund:Q", format=",.0f")],
                )
                .properties(height=320)
            )
            st.altair_chart(chart_ret, width="stretch")

        st.subheader("State-Wise Delivery Lead Time & Delay Rate")
        st_del_df = pd.DataFrame(eda_metrics["state_delivery"])
        st.dataframe(st_del_df, width="stretch", hide_index=True)

    # -----------------------------------------------------------------------
    # PAGE 6: BUSINESS INSIGHTS & RECOMMENDATIONS
    # -----------------------------------------------------------------------
    else:
        st.title("Executive Business Insights & Strategic Recommendations")
        insights_path = BASE_DIR / "reports" / "business_insights.md"
        if insights_path.exists():
            st.markdown(insights_path.read_text(encoding="utf-8"))
        else:
            st.info("Run the insights generation step to view reports/business_insights.md.")


if __name__ == "__main__":
    main()
