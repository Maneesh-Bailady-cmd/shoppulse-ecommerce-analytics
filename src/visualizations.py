"""
ShopPulse EDA Visualization Suite
---------------------------------
Generates 8 high-resolution, publication-ready analytical charts in screenshots/
from data/processed/eda_metrics.json and processed datasets.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
SCREENSHOTS_DIR = BASE_DIR / "screenshots"

# Consistent executive color palette
NAVY = "#0F172A"
BLUE = "#1D4ED8"
SKY = "#0EA5E9"
EMERALD = "#10B981"
AMBER = "#F59E0B"
CORAL = "#EF4444"
SLATE = "#64748B"
LIGHT_BG = "#F8FAFC"


def set_style() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#CBD5E1",
            "axes.titleweight": "bold",
            "axes.titlesize": 13,
            "axes.labelsize": 10.5,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
            "grid.color": "#E2E8F0",
            "grid.linestyle": "--",
            "grid.alpha": 0.7,
        }
    )


def fmt_crore(x, _pos=None):
    return f"₹{x / 1e7:.1f} Cr"


def fmt_lakh(x, _pos=None):
    return f"₹{x / 1e5:.0f}L"


def chart_01_monthly_revenue_yoy(metrics: dict) -> None:
    df = pd.DataFrame(metrics["monthly_sales"])
    df["dt"] = pd.to_datetime(df["order_month"] + "-01")
    df["year"] = df["dt"].dt.year
    df["month_name"] = df["dt"].dt.strftime("%b")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.5), gridspec_kw={"width_ratios": [1.35, 1]})

    # Left: 24-month continuous trend + MoM bars/line
    x = np.arange(len(df))
    ax1.plot(x, df["revenue"] / 1e7, marker="o", linewidth=2.4, color=BLUE, label="Monthly Net Revenue (₹ Cr)")
    ax1.fill_between(x, df["revenue"] / 1e7, alpha=0.12, color=SKY)

    # Annotate Oct/Nov festive spikes
    for idx, row in df.iterrows():
        if row["dt"].month == 10:
            ax1.annotate(
                f"Festive Peak\n₹{row['revenue']/1e7:.2f} Cr",
                xy=(idx, row["revenue"] / 1e7),
                xytext=(idx - 1.5, row["revenue"] / 1e7 + 0.6),
                arrowprops=dict(arrowstyle="->", color=CORAL, lw=1.2),
                fontsize=8.5,
                fontweight="bold",
                color=CORAL,
            )

    ax1.set_xticks(x[::2])
    ax1.set_xticklabels(df["order_month"].iloc[::2], rotation=45, ha="right")
    ax1.set_ylabel("Revenue (₹ Crores)")
    ax1.set_title("24-Month Revenue Trajectory (2024–2025)")
    ax1.legend(loc="upper left")

    # Right: YoY monthly comparison
    piv = df.pivot(index="dt", columns="year", values="revenue")
    df_24 = df[df["year"] == 2024].reset_index(drop=True)
    df_25 = df[df["year"] == 2025].reset_index(drop=True)
    m_idx = np.arange(12)
    w = 0.38
    ax2.bar(m_idx - w / 2, df_24["revenue"] / 1e7, width=w, color=SLATE, alpha=0.85, label="2024")
    ax2.bar(m_idx + w / 2, df_25["revenue"] / 1e7, width=w, color=BLUE, label="2025")
    ax2.set_xticks(m_idx)
    ax2.set_xticklabels(df_24["month_name"])
    ax2.set_ylabel("Revenue (₹ Crores)")
    ax2.set_title(f"Year-over-Year Monthly Revenue (+{metrics['kpis']['yoy_growth_pct']:.1f}% YoY)")
    ax2.legend()

    fig.suptitle("ShopPulse Sales Performance: Seasonality & YoY Growth", fontsize=15, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(SCREENSHOTS_DIR / "01_monthly_revenue_yoy_trend.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def chart_02_category_revenue_margin(metrics: dict) -> None:
    df = pd.DataFrame(metrics["category_performance"]).sort_values("net_revenue", ascending=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.5))

    bars1 = ax1.barh(df["category"], df["net_revenue"] / 1e7, color=BLUE, alpha=0.9)
    ax1.set_xlabel("Net Realized Revenue (₹ Crores)")
    ax1.set_title("Net Revenue by Product Category")
    for b, share in zip(bars1, df["revenue_share_pct"]):
        ax1.text(b.get_width() + 0.3, b.get_y() + b.get_height() / 2, f"₹{b.get_width():.2f} Cr ({share:.1f}%)", va="center", fontsize=9)
    ax1.set_xlim(0, (df["net_revenue"].max() / 1e7) * 1.28)

    colors = [EMERALD if m >= 30 else (AMBER if m >= 20 else CORAL) for m in df["margin_pct"]]
    bars2 = ax2.barh(df["category"], df["margin_pct"], color=colors, alpha=0.9)
    ax2.set_xlabel("Realized Gross Margin (%)")
    ax2.set_title("Gross Profit Margin (%) by Category")
    for b, gp in zip(bars2, df["gross_profit"]):
        ax2.text(b.get_width() + 0.6, b.get_y() + b.get_height() / 2, f"{b.get_width():.1f}% (₹{gp/1e7:.2f} Cr)", va="center", fontsize=9)
    ax2.set_xlim(0, df["margin_pct"].max() * 1.32)

    fig.suptitle("Category Revenue Scale vs. Margin Profitability", fontsize=15, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(SCREENSHOTS_DIR / "02_category_revenue_margin.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def chart_03_rfm_and_repeat(metrics: dict) -> None:
    rfm = pd.DataFrame(metrics["rfm_summary"]).sort_values("total_revenue", ascending=True)
    buyer = pd.DataFrame(metrics["buyer_split"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.5), gridspec_kw={"width_ratios": [1.4, 1]})

    bars = ax1.barh(rfm["rfm_segment"], rfm["total_revenue"] / 1e7, color=SKY)
    ax1.set_xlabel("Total Revenue Contribution (₹ Crores)")
    ax1.set_title("RFM Segment Revenue & Customer Count")
    for b, cust, clv in zip(bars, rfm["customers"], rfm["avg_clv"]):
        ax1.text(
            b.get_width() + 0.25,
            b.get_y() + b.get_height() / 2,
            f"₹{b.get_width():.2f} Cr | {cust:,} cust (CLV ₹{clv:,.0f})",
            va="center",
            fontsize=8.5,
        )
    ax1.set_xlim(0, (rfm["total_revenue"].max() / 1e7) * 1.48)

    # Stacked bar comparison: Customer share vs Revenue share
    cats = ["Share of Active Customers", "Share of Net Revenue"]
    rep = buyer[buyer["buyer_type"] == "Repeat Customer"].iloc[0]
    one = buyer[buyer["buyer_type"] == "One-Time Buyer"].iloc[0]
    rep_vals = [rep["customer_share_pct"], rep["revenue_share_pct"]]
    one_vals = [one["customer_share_pct"], one["revenue_share_pct"]]

    b1 = ax2.bar(cats, rep_vals, width=0.5, label="Repeat Customers (2+ orders)", color=BLUE)
    b2 = ax2.bar(cats, one_vals, width=0.5, bottom=rep_vals, label="One-Time Buyers (1 order)", color="#CBD5E1")
    for i in range(2):
        ax2.text(i, rep_vals[i] / 2, f"{rep_vals[i]:.1f}%", ha="center", va="center", color="white", fontweight="bold", fontsize=11)
        ax2.text(i, rep_vals[i] + one_vals[i] / 2, f"{one_vals[i]:.1f}%", ha="center", va="center", color=NAVY, fontweight="bold", fontsize=11)
    ax2.set_ylim(0, 108)
    ax2.set_ylabel("Percentage (%)")
    ax2.set_title("Repeat vs. One-Time Buyer Leverage")
    ax2.legend(loc="upper right")

    fig.suptitle("Customer Intelligence: RFM Segmentation & Repeat Purchase Value", fontsize=15, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(SCREENSHOTS_DIR / "03_customer_rfm_and_repeat.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def chart_04_cohort_retention(metrics: dict) -> None:
    cohort_dict = metrics["cohort_retention_pct"]
    df = pd.DataFrame.from_dict(cohort_dict, orient="index")
    df.columns = [f"Month {c}" for c in df.columns]
    df = df.sort_index()

    fig, ax = plt.subplots(figsize=(11, 6.5))
    sns.heatmap(
        df,
        annot=True,
        fmt=".1f",
        cmap="YlGnBu",
        linewidths=0.5,
        cbar_kws={"label": "Active Retention Rate (%)"},
        vmin=0,
        vmax=40,
        ax=ax,
    )
    # Mask 100% column visually with note or keep clean
    ax.set_title("2024 Monthly Customer Acquisition Cohort Retention (%)", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Months Since First Purchase")
    ax.set_ylabel("Acquisition Cohort Month")
    plt.tight_layout()
    fig.savefig(SCREENSHOTS_DIR / "04_cohort_retention_heatmap.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def chart_05_payment_cod_vs_prepaid(metrics: dict) -> None:
    pay_ord = pd.DataFrame(metrics["payment_orders"]).sort_values("total_orders", ascending=False)
    pay_txn = pd.DataFrame(metrics["payment_transactions"]).sort_values("attempts", ascending=False)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.5))

    colors = [CORAL if m == "COD" else BLUE for m in pay_ord["payment_method"]]
    bars = ax1.bar(pay_ord["payment_method"], pay_ord["cancellation_rate_pct"], color=colors, width=0.55)
    ax1.set_ylabel("Order Cancellation Rate (%)")
    ax1.set_title("Cancellation Rate by Payment Method (COD vs. Digital)")
    ax1.tick_params(axis="x", rotation=20)
    for b, cnt in zip(bars, pay_ord["total_orders"]):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.4, f"{b.get_height():.1f}%\n({cnt:,})", ha="center", va="bottom", fontsize=8.5)
    ax1.set_ylim(0, pay_ord["cancellation_rate_pct"].max() * 1.25)

    # Right: Payment Gateway Success Rate
    pay_txn_sorted = pay_txn.sort_values("success_rate_pct", ascending=True)
    bars2 = ax2.barh(pay_txn_sorted["payment_method"], pay_txn_sorted["success_rate_pct"], color=EMERALD, alpha=0.88)
    ax2.set_xlabel("Transaction Success Rate (%)")
    ax2.set_title("Payment Attempt Success Rate by Method")
    ax2.set_xlim(0, 110)
    for b, fail_r in zip(bars2, pay_txn_sorted["failure_rate_pct"]):
        ax2.text(b.get_width() + 1.0, b.get_y() + b.get_height() / 2, f"{b.get_width():.1f}% (Fail: {fail_r:.1f}%)", va="center", fontsize=9)

    fig.suptitle(
        f"Payment Behavior: COD Cancellation ({metrics['statistical_tests']['cod_cancel_rate_pct']}%) vs. "
        f"Prepaid ({metrics['statistical_tests']['prepaid_cancel_rate_pct']}%)",
        fontsize=15,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    fig.savefig(SCREENSHOTS_DIR / "05_payment_cod_vs_prepaid.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def chart_06_returns_analysis(metrics: dict) -> None:
    cat_ret = pd.DataFrame(metrics["category_returns"]).sort_values("return_rate_pct", ascending=True)
    reasons = pd.DataFrame(metrics["return_reasons"]).sort_values("return_count", ascending=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.5))

    bars1 = ax1.barh(cat_ret["category"], cat_ret["return_rate_pct"], color=AMBER)
    ax1.set_xlabel("Item Return Rate (%)")
    ax1.set_title("Return Rate (%) & Refund Loss by Category")
    for b, ref in zip(bars1, cat_ret["refund_inr"]):
        ax1.text(b.get_width() + 0.25, b.get_y() + b.get_height() / 2, f"{b.get_width():.1f}% (₹{ref/1e5:.1f}L)", va="center", fontsize=9)
    ax1.set_xlim(0, cat_ret["return_rate_pct"].max() * 1.35)

    bars2 = ax2.barh(reasons["return_reason"], reasons["return_count"], color=CORAL, alpha=0.85)
    ax2.set_xlabel("Returned Line Items")
    ax2.set_title("Root Causes of Product Returns")
    for b, sh in zip(bars2, reasons["share_pct"]):
        ax2.text(b.get_width() + 40, b.get_y() + b.get_height() / 2, f"{int(b.get_width()):,} ({sh:.1f}%)", va="center", fontsize=9)
    ax2.set_xlim(0, reasons["return_count"].max() * 1.28)

    fig.suptitle("Reverse Logistics & Return Leakage Diagnostics", fontsize=15, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(SCREENSHOTS_DIR / "06_returns_analysis.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def chart_07_delivery_regional_sla(metrics: dict) -> None:
    st = pd.DataFrame(metrics["state_delivery"]).sort_values("avg_delivery_days", ascending=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6.2))

    colors = [CORAL if d >= 5.0 else (AMBER if d >= 3.8 else EMERALD) for d in st["avg_delivery_days"]]
    bars1 = ax1.barh(st["state"], st["avg_delivery_days"], color=colors)
    ax1.axvline(metrics["kpis"]["avg_delivery_days"], color=NAVY, linestyle="--", linewidth=1.2, label=f"National Avg ({metrics['kpis']['avg_delivery_days']:.2f}d)")
    ax1.set_xlabel("Average Delivery Lead Time (Days)")
    ax1.set_title("State-Wise Average Delivery Speed")
    ax1.legend(loc="lower right")
    for b in bars1:
        ax1.text(b.get_width() + 0.08, b.get_y() + b.get_height() / 2, f"{b.get_width():.2f}d", va="center", fontsize=8.5)
    ax1.set_xlim(0, st["avg_delivery_days"].max() * 1.15)

    st_delay = st.sort_values("delay_rate_pct", ascending=True)
    bars2 = ax2.barh(st_delay["state"], st_delay["delay_rate_pct"], color=SLATE)
    ax2.set_xlabel("SLA Delay Rate (%)")
    ax2.set_title("Late Delivery Rate (%) by State")
    for b in bars2:
        ax2.text(b.get_width() + 0.4, b.get_y() + b.get_height() / 2, f"{b.get_width():.1f}%", va="center", fontsize=8.5)
    ax2.set_xlim(0, st_delay["delay_rate_pct"].max() * 1.18)

    fig.suptitle(
        f"Logistics SLA Performance (On-Time: {metrics['kpis']['on_time_delivery_pct']:.1f}% | Avg Lead Time: {metrics['kpis']['avg_delivery_days']:.2f} Days)",
        fontsize=15,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    fig.savefig(SCREENSHOTS_DIR / "07_delivery_regional_sla.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def chart_08_discount_impact(metrics: dict) -> None:
    df = pd.DataFrame(metrics["discount_impact"])
    order = ["0% (Full Price)", "1-10% Discount", "11-20% Discount", ">20% Deep Discount"]
    df["discount_band"] = pd.Categorical(df["discount_band"], categories=order, ordered=True)
    df = df.sort_values("discount_band")

    fig, ax1 = plt.subplots(figsize=(10.5, 5.2))
    x = np.arange(len(df))
    bars = ax1.bar(x, df["net_revenue"] / 1e7, width=0.5, color=BLUE, alpha=0.85, label="Net Revenue (₹ Cr)")
    ax1.set_ylabel("Net Revenue (₹ Crores)", color=BLUE)
    ax1.set_xticks(x)
    ax1.set_xticklabels(df["discount_band"])
    ax1.tick_params(axis="y", labelcolor=BLUE)

    ax2 = ax1.twinx()
    ax2.plot(x, df["margin_pct"], color=CORAL, marker="D", linewidth=2.5, markersize=8, label="Realized Gross Margin (%)")
    ax2.plot(x, df["return_rate_pct"], color=AMBER, marker="o", linestyle="--", linewidth=2.0, label="Return Rate (%)")
    ax2.set_ylabel("Margin / Return Rate (%)", color=NAVY)
    ax2.set_ylim(0, max(df["margin_pct"].max(), df["return_rate_pct"].max()) * 1.35)

    for i, (rev, mar) in enumerate(zip(df["net_revenue"], df["margin_pct"])):
        ax1.text(i, rev / 1e7 + 0.3, f"₹{rev/1e7:.1f} Cr", ha="center", fontsize=9, fontweight="bold", color=BLUE)
        ax2.text(i, mar + 1.2, f"{mar:.1f}%", ha="center", fontsize=9, fontweight="bold", color=CORAL)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right")
    plt.title("Discount Depth Trade-off: Revenue Volume vs. Margin Erosion & Returns", fontsize=13.5, fontweight="bold", pad=12)
    plt.tight_layout()
    fig.savefig(SCREENSHOTS_DIR / "08_discount_impact_analysis.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    set_style()
    metrics = json.loads((PROC_DIR / "eda_metrics.json").read_text(encoding="utf-8"))

    chart_01_monthly_revenue_yoy(metrics)
    chart_02_category_revenue_margin(metrics)
    chart_03_rfm_and_repeat(metrics)
    chart_04_cohort_retention(metrics)
    chart_05_payment_cod_vs_prepaid(metrics)
    chart_06_returns_analysis(metrics)
    chart_07_delivery_regional_sla(metrics)
    chart_08_discount_impact(metrics)

    print("Generated 8 analytical charts in screenshots/ successfully.")


if __name__ == "__main__":
    main()
