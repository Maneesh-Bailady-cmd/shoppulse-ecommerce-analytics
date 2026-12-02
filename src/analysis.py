"""
ShopPulse Exploratory Data Analysis & Statistical Engine
------------------------------------------------------
Computes comprehensive, reproducible business metrics across 6 analytical pillars:
  A. Sales & Seasonality Analysis
  B. Customer Analytics (New vs Repeat, Frequency, CLV, RFM, Cohort Retention)
  C. Product & Margin Analytics (Top/Bottom SKUs, Category Profitability, Discount Impact)
  D. Payment Analytics (Method Mix, Success/Failure Rates, COD vs Prepaid Cancellation)
  E. Returns & Refund Analytics (Return Rate, Reasons, Monthly Refund Trend, High-Return SKUs)
  F. Delivery & Logistics SLA Analysis (Lead Time, On-Time %, State/City Performance)

Exports all verified metrics to data/processed/eda_metrics.json for downstream
reporting, Excel cross-checks, and Streamlit presentation.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"


def load_clean_tables() -> dict[str, pd.DataFrame]:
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
    return {
        "customers": customers,
        "products": products,
        "orders": orders,
        "order_items": order_items,
        "payments": payments,
        "deliveries": deliveries,
        "returns": returns,
    }


def compute_all_metrics(tables: dict[str, pd.DataFrame] | None = None) -> dict:
    if tables is None:
        tables = load_clean_tables()

    customers = tables["customers"]
    products = tables["products"]
    orders = tables["orders"]
    order_items = tables["order_items"]
    payments = tables["payments"]
    deliveries = tables["deliveries"]
    returns = tables["returns"]

    # Enriched line items
    items_full = (
        order_items.merge(orders, on="order_id", how="inner")
        .merge(products, on="product_id", how="inner")
        .merge(customers[["customer_id", "city", "state", "customer_segment", "age_group"]], on="customer_id", how="inner")
        .merge(returns[["order_item_id", "return_id", "return_date", "return_reason", "refund_amount"]], on="order_item_id", how="left")
    )
    items_full["gross_sales"] = items_full["quantity"] * items_full["unit_price"]
    items_full["net_sales"] = items_full["gross_sales"] - items_full["discount"]
    items_full["cogs"] = items_full["quantity"] * items_full["cost_price"]
    items_full["gross_profit"] = items_full["net_sales"] - items_full["cogs"]
    items_full["discount_pct"] = np.where(
        items_full["gross_sales"] > 0, items_full["discount"] / items_full["gross_sales"], 0.0
    )
    items_full["is_returned"] = items_full["return_id"].notna()

    active_orders = orders[orders["order_status"] != "Cancelled"].copy()
    active_items = items_full[items_full["order_status"] != "Cancelled"].copy()
    fulfilled_items = items_full[items_full["order_status"].isin(["Delivered", "Returned"])].copy()

    # -----------------------------------------------------------------------
    # A. SALES ANALYSIS
    # -----------------------------------------------------------------------
    total_orders = int(len(orders))
    active_order_count = int(len(active_orders))
    cancelled_orders = int((orders["order_status"] == "Cancelled").sum())
    total_revenue = float(active_orders["total_amount"].sum())
    total_refunds = float(returns["refund_amount"].sum())
    net_retained_revenue = total_revenue - total_refunds
    total_gross_profit = float(active_items["gross_profit"].sum())
    # Realized profit after deducting refund amounts (restocking/loss adjustment on returned items: refund - recovered COGS or full margin loss)
    returned_profit_lost = float(active_items.loc[active_items["is_returned"], "gross_profit"].sum())
    net_profit_after_returns = total_gross_profit - returned_profit_lost
    overall_aov = float(active_orders["total_amount"].mean())

    active_orders["order_month"] = active_orders["order_date"].dt.to_period("M").astype(str)
    active_orders["year"] = active_orders["order_date"].dt.year
    active_orders["month_num"] = active_orders["order_date"].dt.month
    active_orders["day_of_week"] = active_orders["order_date"].dt.day_name()
    active_orders["is_weekend"] = active_orders["order_date"].dt.dayofweek >= 5

    monthly = (
        active_orders.groupby("order_month", as_index=False)
        .agg(orders=("order_id", "count"), revenue=("total_amount", "sum"), aov=("total_amount", "mean"))
        .sort_values("order_month")
    )
    monthly["mom_growth_pct"] = monthly["revenue"].pct_change() * 100.0

    rev_2024 = float(active_orders.loc[active_orders["year"] == 2024, "total_amount"].sum())
    rev_2025 = float(active_orders.loc[active_orders["year"] == 2025, "total_amount"].sum())
    yoy_growth_pct = ((rev_2025 - rev_2024) / rev_2024) * 100.0

    # Seasonal / Festive vs Non-festive daily average
    daily = active_orders.groupby("order_date", as_index=False).agg(orders=("order_id", "count"), revenue=("total_amount", "sum"))
    daily["month"] = daily["order_date"].dt.month
    daily["is_weekend"] = daily["order_date"].dt.dayofweek >= 5
    festive_daily_rev = float(daily.loc[daily["month"].isin([10, 11]), "revenue"].mean())
    non_festive_daily_rev = float(daily.loc[~daily["month"].isin([10, 11]), "revenue"].mean())
    weekend_daily_rev = float(daily.loc[daily["is_weekend"], "revenue"].mean())
    weekday_daily_rev = float(daily.loc[~daily["is_weekend"], "revenue"].mean())

    # -----------------------------------------------------------------------
    # B. CUSTOMER ANALYSIS (Repeat, CLV, RFM, Cohort Retention)
    # -----------------------------------------------------------------------
    cust_agg = active_orders.groupby("customer_id", as_index=False).agg(
        last_order=("order_date", "max"),
        first_order=("order_date", "min"),
        frequency=("order_id", "count"),
        monetary=("total_amount", "sum"),
    )
    ref_date = pd.Timestamp("2025-12-31")
    cust_agg["recency_days"] = (ref_date - cust_agg["last_order"]).dt.days
    cust_agg["buyer_type"] = np.where(cust_agg["frequency"] == 1, "One-Time Buyer", "Repeat Customer")

    buyer_split = (
        cust_agg.groupby("buyer_type", as_index=False)
        .agg(
            customers=("customer_id", "count"),
            orders=("frequency", "sum"),
            revenue=("monetary", "sum"),
            avg_clv=("monetary", "mean"),
        )
    )
    buyer_split["revenue_share_pct"] = buyer_split["revenue"] * 100.0 / buyer_split["revenue"].sum()
    buyer_split["customer_share_pct"] = buyer_split["customers"] * 100.0 / buyer_split["customers"].sum()

    # RFM Quartile Scoring (1-4)
    cust_agg["r_score"] = pd.qcut(cust_agg["recency_days"].rank(method="first", ascending=False), 4, labels=[1, 2, 3, 4]).astype(int)
    cust_agg["f_score"] = pd.qcut(cust_agg["frequency"].rank(method="first", ascending=True), 4, labels=[1, 2, 3, 4]).astype(int)
    cust_agg["m_score"] = pd.qcut(cust_agg["monetary"].rank(method="first", ascending=True), 4, labels=[1, 2, 3, 4]).astype(int)

    def map_rfm(row):
        r, f, m = row["r_score"], row["f_score"], row["m_score"]
        if r >= 3 and f >= 3 and m >= 3:
            return "Champions"
        if f >= 3 and m >= 2:
            return "Loyal Customers"
        if r >= 3 and f <= 2:
            return "Potential Loyalists"
        if r == 2 and f >= 2:
            return "Need Attention"
        if r == 1 and (f >= 3 or m >= 3):
            return "At Risk High-Value"
        return "Hibernating / Low Engagement"

    cust_agg["rfm_segment"] = cust_agg.apply(map_rfm, axis=1)
    rfm_summary = (
        cust_agg.groupby("rfm_segment", as_index=False)
        .agg(
            customers=("customer_id", "count"),
            avg_recency=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_clv=("monetary", "mean"),
            total_revenue=("monetary", "sum"),
        )
        .sort_values("total_revenue", ascending=False)
    )
    rfm_summary["revenue_share_pct"] = rfm_summary["total_revenue"] * 100.0 / rfm_summary["total_revenue"].sum()

    # Segment CLV
    cust_seg_clv = (
        cust_agg.merge(customers[["customer_id", "customer_segment"]], on="customer_id")
        .groupby("customer_segment", as_index=False)
        .agg(
            active_customers=("customer_id", "count"),
            avg_frequency=("frequency", "mean"),
            avg_clv=("monetary", "mean"),
            total_revenue=("monetary", "sum"),
        )
        .sort_values("avg_clv", ascending=False)
    )

    # Cohort retention (2024-01 to 2024-12 cohorts, months 0..6)
    co = active_orders[["customer_id", "order_date"]].copy()
    co["order_month"] = co["order_date"].dt.to_period("M")
    co["cohort_month"] = co.groupby("customer_id")["order_month"].transform("min")
    co["month_offset"] = (co["order_month"].dt.year - co["cohort_month"].dt.year) * 12 + (
        co["order_month"].dt.month - co["cohort_month"].dt.month
    )
    co_2024 = co[(co["cohort_month"] >= "2024-01") & (co["cohort_month"] <= "2024-12") & (co["month_offset"] <= 6)]
    cohort_counts = (
        co_2024.groupby(["cohort_month", "month_offset"])["customer_id"]
        .nunique()
        .unstack(fill_value=0)
    )
    cohort_sizes = cohort_counts[0]
    cohort_retention = cohort_counts.divide(cohort_sizes, axis=0) * 100.0
    cohort_retention.index = cohort_retention.index.astype(str)

    # -----------------------------------------------------------------------
    # C. PRODUCT & DISCOUNT ANALYSIS
    # -----------------------------------------------------------------------
    cat_perf = (
        active_items.groupby("category", as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            units_sold=("quantity", "sum"),
            net_revenue=("net_sales", "sum"),
            gross_profit=("gross_profit", "sum"),
            total_discount=("discount", "sum"),
        )
        .sort_values("net_revenue", ascending=False)
    )
    cat_perf["margin_pct"] = cat_perf["gross_profit"] * 100.0 / cat_perf["net_revenue"]
    cat_perf["revenue_share_pct"] = cat_perf["net_revenue"] * 100.0 / cat_perf["net_revenue"].sum()

    prod_perf = (
        active_items.groupby(["product_id", "product_name", "category", "subcategory", "brand"], as_index=False)
        .agg(
            units_sold=("quantity", "sum"),
            line_items=("order_item_id", "count"),
            returned_items=("is_returned", "sum"),
            net_revenue=("net_sales", "sum"),
            gross_profit=("gross_profit", "sum"),
            refund_loss=("refund_amount", "sum"),
        )
    )
    prod_perf["margin_pct"] = prod_perf["gross_profit"] * 100.0 / prod_perf["net_revenue"]
    prod_perf["return_rate_pct"] = prod_perf["returned_items"] * 100.0 / prod_perf["line_items"]

    # Discount buckets
    active_items["discount_band"] = pd.cut(
        active_items["discount_pct"] * 100.0,
        bins=[-0.01, 0.0, 10.0, 20.0, 100.0],
        labels=["0% (Full Price)", "1-10% Discount", "11-20% Discount", ">20% Deep Discount"],
    )
    discount_perf = (
        active_items.groupby("discount_band", observed=False, as_index=False)
        .agg(
            line_items=("order_item_id", "count"),
            avg_units=("quantity", "mean"),
            net_revenue=("net_sales", "sum"),
            gross_profit=("gross_profit", "sum"),
            return_rate_pct=("is_returned", lambda s: s.mean() * 100.0),
        )
    )
    discount_perf["margin_pct"] = discount_perf["gross_profit"] * 100.0 / discount_perf["net_revenue"]
    discount_perf["discount_band"] = discount_perf["discount_band"].astype(str)

    # Pearson correlation: discount_pct vs item gross margin %
    item_margin_pct = np.where(active_items["net_sales"] > 0, active_items["gross_profit"] / active_items["net_sales"], 0.0)
    disc_margin_corr, disc_margin_pval = stats.pearsonr(active_items["discount_pct"], item_margin_pct)

    # -----------------------------------------------------------------------
    # D. PAYMENT ANALYSIS & STATISTICAL TESTING
    # -----------------------------------------------------------------------
    pay_method_orders = (
        orders.groupby("payment_method", as_index=False)
        .agg(
            total_orders=("order_id", "count"),
            cancelled_orders=("order_status", lambda s: (s == "Cancelled").sum()),
            delivered_revenue=("total_amount", lambda s: s[orders.loc[s.index, "order_status"] != "Cancelled"].sum()),
            avg_ticket=("total_amount", "mean"),
        )
        .sort_values("total_orders", ascending=False)
    )
    pay_method_orders["cancellation_rate_pct"] = pay_method_orders["cancelled_orders"] * 100.0 / pay_method_orders["total_orders"]
    pay_method_orders["order_share_pct"] = pay_method_orders["total_orders"] * 100.0 / pay_method_orders["total_orders"].sum()

    pay_txns = (
        payments.groupby("payment_method", as_index=False)
        .agg(
            attempts=("payment_id", "count"),
            success=("payment_status", lambda s: (s == "Success").sum()),
            failed=("payment_status", lambda s: (s == "Failed").sum()),
            refunded=("payment_status", lambda s: (s == "Refunded").sum()),
            pending=("payment_status", lambda s: (s == "Pending").sum()),
        )
        .sort_values("attempts", ascending=False)
    )
    pay_txns["success_rate_pct"] = pay_txns["success"] * 100.0 / pay_txns["attempts"]
    pay_txns["failure_rate_pct"] = pay_txns["failed"] * 100.0 / pay_txns["attempts"]

    # Chi-square test: COD vs Prepaid cancellation independence
    is_cod = orders["payment_method"] == "COD"
    is_cancel = orders["order_status"] == "Cancelled"
    ct_cod_cancel = pd.crosstab(is_cod, is_cancel)
    chi2_cod, p_cod, _, _ = stats.chi2_contingency(ct_cod_cancel)
    cod_cancel_rate = float(is_cancel[is_cod].mean() * 100.0)
    prepaid_cancel_rate = float(is_cancel[~is_cod].mean() * 100.0)

    # -----------------------------------------------------------------------
    # E. RETURNS ANALYSIS
    # -----------------------------------------------------------------------
    total_fulfilled_items = int(len(fulfilled_items))
    total_returned_items = int(fulfilled_items["is_returned"].sum())
    overall_item_return_rate = total_returned_items * 100.0 / total_fulfilled_items
    order_return_rate = float((orders["order_status"] == "Returned").sum() * 100.0 / len(orders[orders["order_status"].isin(["Delivered", "Returned"])]))

    ret_reasons = (
        returns.groupby("return_reason", as_index=False)
        .agg(return_count=("return_id", "count"), total_refund=("refund_amount", "sum"), avg_refund=("refund_amount", "mean"))
        .sort_values("return_count", ascending=False)
    )
    ret_reasons["share_pct"] = ret_reasons["return_count"] * 100.0 / ret_reasons["return_count"].sum()

    cat_returns = (
        fulfilled_items.groupby("category", as_index=False)
        .agg(
            fulfilled_items=("order_item_id", "count"),
            returned_items=("is_returned", "sum"),
            refund_inr=("refund_amount", "sum"),
        )
    )
    cat_returns["return_rate_pct"] = cat_returns["returned_items"] * 100.0 / cat_returns["fulfilled_items"]
    cat_returns = cat_returns.sort_values("return_rate_pct", ascending=False)

    returns["return_month"] = returns["return_date"].dt.to_period("M").astype(str)
    monthly_refunds = (
        returns.groupby("return_month", as_index=False)
        .agg(returns_count=("return_id", "count"), refund_inr=("refund_amount", "sum"))
        .sort_values("return_month")
    )

    # -----------------------------------------------------------------------
    # F. DELIVERY ANALYSIS
    # -----------------------------------------------------------------------
    deliv_full = deliveries.merge(orders[["order_id", "customer_id", "order_date", "order_status", "payment_method"]], on="order_id").merge(
        customers[["customer_id", "city", "state"]], on="customer_id"
    )
    completed_deliv = deliv_full[deliv_full["actual_delivery_date"].notna()].copy()
    completed_deliv["delivery_days"] = (completed_deliv["actual_delivery_date"] - completed_deliv["order_date"]).dt.days
    completed_deliv["dispatch_days"] = (completed_deliv["dispatch_date"] - completed_deliv["order_date"]).dt.days
    completed_deliv["delay_days"] = (completed_deliv["actual_delivery_date"] - completed_deliv["estimated_delivery_date"]).dt.days

    avg_delivery_days = float(completed_deliv["delivery_days"].mean())
    on_time_count = int((completed_deliv["delivery_status"] == "Delivered").sum())
    delayed_count = int((completed_deliv["delivery_status"] == "Delayed").sum())
    on_time_pct = on_time_count * 100.0 / len(completed_deliv)
    delayed_pct = delayed_count * 100.0 / len(completed_deliv)

    state_deliv = (
        completed_deliv.groupby("state", as_index=False)
        .agg(
            deliveries=("delivery_id", "count"),
            avg_delivery_days=("delivery_days", "mean"),
            delayed_orders=("delivery_status", lambda s: (s == "Delayed").sum()),
        )
    )
    state_deliv["delay_rate_pct"] = state_deliv["delayed_orders"] * 100.0 / state_deliv["deliveries"]
    state_deliv = state_deliv.sort_values("avg_delivery_days", ascending=False)

    city_deliv = (
        completed_deliv.groupby(["city", "state"], as_index=False)
        .agg(
            deliveries=("delivery_id", "count"),
            avg_delivery_days=("delivery_days", "mean"),
            delayed_orders=("delivery_status", lambda s: (s == "Delayed").sum()),
        )
    )
    city_deliv["delay_rate_pct"] = city_deliv["delayed_orders"] * 100.0 / city_deliv["deliveries"]
    city_deliv = city_deliv.sort_values("avg_delivery_days", ascending=False)

    # State cancellation rates
    state_orders = (
        orders.merge(customers[["customer_id", "state"]], on="customer_id")
        .groupby("state", as_index=False)
        .agg(
            total_orders=("order_id", "count"),
            cancelled_orders=("order_status", lambda s: (s == "Cancelled").sum()),
            active_revenue=("total_amount", lambda s: s[orders.loc[s.index, "order_status"] != "Cancelled"].sum()),
        )
    )
    state_orders["cancellation_rate_pct"] = state_orders["cancelled_orders"] * 100.0 / state_orders["total_orders"]
    state_orders = state_orders.sort_values("active_revenue", ascending=False)

    # Return rate: Delayed vs On-Time deliveries (chi-square test)
    deliv_ret_df = fulfilled_items.merge(deliveries[["order_id", "delivery_status"]], on="order_id")
    deliv_ret_df = deliv_ret_df[deliv_ret_df["delivery_status"].isin(["Delivered", "Delayed"])]
    ontime_ret_rate = float(deliv_ret_df.loc[deliv_ret_df["delivery_status"] == "Delivered", "is_returned"].mean() * 100.0)
    delayed_ret_rate = float(deliv_ret_df.loc[deliv_ret_df["delivery_status"] == "Delayed", "is_returned"].mean() * 100.0)
    ct_del_ret = pd.crosstab(deliv_ret_df["delivery_status"], deliv_ret_df["is_returned"])
    chi2_del_ret, p_del_ret, _, _ = stats.chi2_contingency(ct_del_ret)

    metrics = {
        "kpis": {
            "total_customers_registered": int(len(customers)),
            "ordering_customers": int(orders["customer_id"].nunique()),
            "active_customers": int(active_orders["customer_id"].nunique()),
            "total_products": int(len(products)),
            "total_orders": total_orders,
            "active_orders": active_order_count,
            "cancelled_orders": cancelled_orders,
            "overall_cancellation_rate_pct": round(cancelled_orders * 100.0 / total_orders, 2),
            "total_revenue_inr": round(total_revenue, 2),
            "total_refunds_inr": round(total_refunds, 2),
            "net_retained_revenue_inr": round(net_retained_revenue, 2),
            "total_gross_profit_inr": round(total_gross_profit, 2),
            "net_profit_after_returns_inr": round(net_profit_after_returns, 2),
            "gross_margin_pct": round(total_gross_profit * 100.0 / float(active_items["net_sales"].sum()), 2),
            "overall_aov_inr": round(overall_aov, 2),
            "rev_2024_inr": round(rev_2024, 2),
            "rev_2025_inr": round(rev_2025, 2),
            "yoy_growth_pct": round(yoy_growth_pct, 2),
            "festive_daily_rev_inr": round(festive_daily_rev, 2),
            "non_festive_daily_rev_inr": round(non_festive_daily_rev, 2),
            "weekend_daily_rev_inr": round(weekend_daily_rev, 2),
            "weekday_daily_rev_inr": round(weekday_daily_rev, 2),
            "item_return_rate_pct": round(overall_item_return_rate, 2),
            "order_return_rate_pct": round(order_return_rate, 2),
            "avg_delivery_days": round(avg_delivery_days, 2),
            "on_time_delivery_pct": round(on_time_pct, 2),
            "delayed_delivery_pct": round(delayed_pct, 2),
        },
        "statistical_tests": {
            "cod_cancel_rate_pct": round(cod_cancel_rate, 2),
            "prepaid_cancel_rate_pct": round(prepaid_cancel_rate, 2),
            "cod_vs_prepaid_chi2": round(float(chi2_cod), 2),
            "cod_vs_prepaid_pvalue": float(p_cod),
            "discount_vs_margin_pearson_r": round(float(disc_margin_corr), 4),
            "discount_vs_margin_pvalue": float(disc_margin_pval),
            "ontime_item_return_rate_pct": round(ontime_ret_rate, 2),
            "delayed_item_return_rate_pct": round(delayed_ret_rate, 2),
            "delayed_vs_ontime_return_chi2": round(float(chi2_del_ret), 2),
            "delayed_vs_ontime_return_pvalue": float(p_del_ret),
        },
        "monthly_sales": monthly.round(2).to_dict(orient="records"),
        "buyer_split": buyer_split.round(2).to_dict(orient="records"),
        "rfm_summary": rfm_summary.round(2).to_dict(orient="records"),
        "segment_clv": cust_seg_clv.round(2).to_dict(orient="records"),
        "cohort_retention_pct": cohort_retention.round(2).to_dict(orient="index"),
        "category_performance": cat_perf.round(2).to_dict(orient="records"),
        "top_10_products": prod_perf.sort_values("net_revenue", ascending=False).head(10).round(2).to_dict(orient="records"),
        "bottom_10_products": prod_perf.sort_values("net_revenue", ascending=True).head(10).round(2).to_dict(orient="records"),
        "high_return_star_products": prod_perf[(prod_perf["units_sold"] >= 100) & (prod_perf["return_rate_pct"] > 15.0)]
        .sort_values("refund_loss", ascending=False)
        .head(10)
        .round(2)
        .to_dict(orient="records"),
        "discount_impact": discount_perf.round(2).to_dict(orient="records"),
        "payment_orders": pay_method_orders.round(2).to_dict(orient="records"),
        "payment_transactions": pay_txns.round(2).to_dict(orient="records"),
        "return_reasons": ret_reasons.round(2).to_dict(orient="records"),
        "category_returns": cat_returns.round(2).to_dict(orient="records"),
        "monthly_refunds": monthly_refunds.round(2).to_dict(orient="records"),
        "state_delivery": state_deliv.round(2).to_dict(orient="records"),
        "city_delivery": city_deliv.round(2).to_dict(orient="records"),
        "state_orders": state_orders.round(2).to_dict(orient="records"),
    }
    return metrics


def main() -> None:
    print("Running ShopPulse EDA & statistical analysis...")
    metrics = compute_all_metrics()
    out_path = PROC_DIR / "eda_metrics.json"
    out_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"Saved comprehensive EDA metrics -> {out_path.relative_to(BASE_DIR)}")
    print("Headline KPIs:", json.dumps(metrics["kpis"], indent=2))


if __name__ == "__main__":
    main()
