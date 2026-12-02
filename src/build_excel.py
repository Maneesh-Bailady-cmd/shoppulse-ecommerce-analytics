"""
ShopPulse Advanced Excel Workbook Builder
-----------------------------------------
Generates excel/ShopPulse_Analytics.xlsx with 7 structured worksheets:
  1. Executive_Summary     : Dynamic KPI cards (SUMIFS/COUNTIFS/IF), Category & Payment tables, Charts
  2. Monthly_Sales_Report  : 24-month revenue, orders, AOV, MoM growth % (IF), Conditional Formatting, LineChart
  3. Pivot_Summary_Tables  : Multi-dimensional Category x Payment & State x Status matrices (SUMIFS/COUNTIFS) + Charts
  4. Product_Lookup_Tool   : Interactive XLOOKUP + IF margin/return risk diagnostics over all 600 SKUs
  5. Cleaned_Products      : Full 600-SKU cleaned product master
  6. Cleaned_Orders        : Full 65,000 cleaned orders enriched with state/channel for exact formula totals
  7. Raw_Data_Sample       : Unmodified first 2,500 raw order rows demonstrating pre-cleaning anomalies
"""

from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROC_DIR = BASE_DIR / "data" / "processed"
EXCEL_DIR = BASE_DIR / "excel"

NAVY_FILL = PatternFill("solid", fgColor="0F172A")
BLUE_FILL = PatternFill("solid", fgColor="1D4ED8")
SLATE_FILL = PatternFill("solid", fgColor="E2E8F0")
CARD_FILL = PatternFill("solid", fgColor="F8FAFC")
ACCENT_GREEN = PatternFill("solid", fgColor="DCFCE7")
ACCENT_RED = PatternFill("solid", fgColor="FEE2E2")
ACCENT_AMBER = PatternFill("solid", fgColor="FEF3C7")

HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
TITLE_FONT = Font(name="Calibri", size=16, bold=True, color="0F172A")
SUBTITLE_FONT = Font(name="Calibri", size=11, italic=True, color="475569")
SECTION_FONT = Font(name="Calibri", size=12, bold=True, color="1E3A8A")
KPI_LABEL_FONT = Font(name="Calibri", size=10, bold=True, color="475569")
KPI_VAL_FONT = Font(name="Calibri", size=15, bold=True, color="0F172A")
BODY_FONT = Font(name="Calibri", size=10.5, color="0F172A")
BOLD_FONT = Font(name="Calibri", size=10.5, bold=True, color="0F172A")

THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)

INR_FMT = "₹#,##0.00"
INR_INT_FMT = "₹#,##0"
INT_FMT = "#,##0"
PCT_FMT = "0.00%"


def style_header_row(ws, row_idx: int, max_col: int) -> None:
    for c in range(1, max_col + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = NAVY_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[row_idx].height = 24


def auto_fit_columns(ws, min_w: int = 12, max_w: int = 38) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col[:250]:
            val = str(cell.value or "")
            if val.startswith("="):
                val = "123,456,789.00"
            max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = max(min_w, min(max_w, max_len + 4))


def main() -> None:
    EXCEL_DIR.mkdir(parents=True, exist_ok=True)
    print("Loading datasets for Excel workbook build...")

    customers = pd.read_csv(PROC_DIR / "customers.csv")
    products = pd.read_csv(PROC_DIR / "products.csv")
    orders = pd.read_csv(PROC_DIR / "orders.csv")
    order_items = pd.read_csv(PROC_DIR / "order_items.csv")
    returns = pd.read_csv(PROC_DIR / "returns.csv")
    raw_orders_sample = pd.read_csv(RAW_DIR / "orders.csv", nrows=2500)

    # Enrich orders with customer state and Prepaid/COD channel for clean SUMIFS/COUNTIFS
    orders_enr = orders.merge(customers[["customer_id", "state", "customer_segment"]], on="customer_id", how="left")
    orders_enr["order_month"] = orders_enr["order_date"].str.slice(0, 7)
    orders_enr["payment_channel"] = orders_enr["payment_method"].apply(lambda m: "COD" if m == "COD" else "Prepaid")

    # Enrich products with realized sales & returns stats for Lookup tool & Category Summary
    items_full = (
        order_items.merge(orders[["order_id", "order_status", "order_date", "payment_method"]], on="order_id")
        .merge(products, on="product_id")
        .merge(returns[["order_item_id", "return_id", "refund_amount"]], on="order_item_id", how="left")
    )
    items_full["net_sales"] = items_full["quantity"] * items_full["unit_price"] - items_full["discount"]
    items_full["gross_profit"] = items_full["net_sales"] - (items_full["quantity"] * items_full["cost_price"])
    items_full["is_returned"] = items_full["return_id"].notna().astype(int)
    items_full["refund_amount"] = items_full["refund_amount"].fillna(0.0)
    active_items = items_full[items_full["order_status"] != "Cancelled"].copy()

    prod_stats = (
        active_items.groupby("product_id", as_index=False)
        .agg(
            units_sold=("quantity", "sum"),
            net_revenue=("net_sales", "sum"),
            gross_profit=("gross_profit", "sum"),
            returned_items=("is_returned", "sum"),
            line_items=("order_item_id", "count"),
        )
    )
    products_enr = products.merge(prod_stats, on="product_id", how="left").fillna(0)

    # Category summary fact (for exact category revenue, COGS, profit, returns)
    cat_agg = (
        active_items.groupby("category", as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            units_sold=("quantity", "sum"),
            net_revenue=("net_sales", "sum"),
            gross_profit=("gross_profit", "sum"),
            returned_items=("is_returned", "sum"),
            line_items=("order_item_id", "count"),
            refund_loss=("refund_amount", "sum"),
        )
        .sort_values("net_revenue", ascending=False)
    )

    wb = openpyxl.Workbook()
    ws_exec = wb.active
    ws_exec.title = "Executive_Summary"
    ws_monthly = wb.create_sheet("Monthly_Sales_Report")
    ws_pivot = wb.create_sheet("Pivot_Summary_Tables")
    ws_lookup = wb.create_sheet("Product_Lookup_Tool")
    ws_prod = wb.create_sheet("Cleaned_Products")
    ws_ord = wb.create_sheet("Cleaned_Orders")
    ws_raw = wb.create_sheet("Raw_Data_Sample")

    # -----------------------------------------------------------------------
    # SHEET 5: Cleaned_Products (600 rows)
    # -----------------------------------------------------------------------
    prod_cols = [
        "product_id", "product_name", "category", "subcategory", "brand",
        "selling_price", "cost_price", "units_sold", "net_revenue", "gross_profit", "returned_items", "line_items",
    ]
    ws_prod.append(prod_cols)
    style_header_row(ws_prod, 1, len(prod_cols))
    for row in products_enr[prod_cols].itertuples(index=False):
        ws_prod.append(list(row))
    for r in range(2, len(products_enr) + 2):
        for c in (6, 7, 9, 10):
            ws_prod.cell(r, c).number_format = INR_FMT
        for c in (8, 11, 12):
            ws_prod.cell(r, c).number_format = INT_FMT
    ws_prod.freeze_panes = "A2"
    auto_fit_columns(ws_prod)

    # -----------------------------------------------------------------------
    # SHEET 6: Cleaned_Orders (65,000 rows)
    # -----------------------------------------------------------------------
    ord_cols = [
        "order_id", "customer_id", "order_date", "order_month", "order_status",
        "payment_method", "payment_channel", "state", "customer_segment", "total_amount",
    ]
    ws_ord.append(ord_cols)
    style_header_row(ws_ord, 1, len(ord_cols))
    for row in orders_enr[ord_cols].itertuples(index=False):
        ws_ord.append(list(row))
    n_ord_last = len(orders_enr) + 1
    for r in range(2, n_ord_last + 1):
        ws_ord.cell(r, 10).number_format = INR_FMT
    ws_ord.freeze_panes = "A2"
    ws_ord.column_dimensions["A"].width = 14
    ws_ord.column_dimensions["B"].width = 15
    ws_ord.column_dimensions["C"].width = 13
    ws_ord.column_dimensions["D"].width = 13
    ws_ord.column_dimensions["E"].width = 14
    ws_ord.column_dimensions["F"].width = 16
    ws_ord.column_dimensions["G"].width = 15
    ws_ord.column_dimensions["H"].width = 18
    ws_ord.column_dimensions["I"].width = 16
    ws_ord.column_dimensions["J"].width = 16

    # -----------------------------------------------------------------------
    # SHEET 7: Raw_Data_Sample (2,500 rows)
    # -----------------------------------------------------------------------
    ws_raw.append(list(raw_orders_sample.columns))
    style_header_row(ws_raw, 1, len(raw_orders_sample.columns))
    for row in raw_orders_sample.itertuples(index=False):
        ws_raw.append(list(row))
    ws_raw.freeze_panes = "A2"
    auto_fit_columns(ws_raw)

    # -----------------------------------------------------------------------
    # SHEET 1: Executive_Summary
    # -----------------------------------------------------------------------
    ws_exec.views.sheetView[0].showGridLines = True
    ws_exec["A1"] = "SHOPPULSE — EXECUTIVE BUSINESS INTELLIGENCE SUMMARY"
    ws_exec["A1"].font = TITLE_FONT
    ws_exec["A2"] = "Dynamic KPI & Category Performance Dashboard driven by live SUMIFS, COUNTIFS, and IF formulas over 65,000 cleaned orders (2024–2025)"
    ws_exec["A2"].font = SUBTITLE_FONT

    # KPI Cards Row 4-5
    kpi_defs = [
        ("Total Orders", f'=COUNTIFS(Cleaned_Orders!A2:A{n_ord_last},"<>")', INT_FMT),
        ("Active (Non-Cancelled) Orders", f'=COUNTIFS(Cleaned_Orders!E2:E{n_ord_last},"<>Cancelled")', INT_FMT),
        ("Net Realized Revenue (₹)", f'=SUMIFS(Cleaned_Orders!J2:J{n_ord_last},Cleaned_Orders!E2:E{n_ord_last},"<>Cancelled")', INR_INT_FMT),
        ("Average Order Value (₹)", "=C5/B5", INR_FMT),
        ("Cancellation Rate (%)", f'=COUNTIFS(Cleaned_Orders!E2:E{n_ord_last},"Cancelled")/A5', PCT_FMT),
        ("Total Gross Profit (₹)", "=SUM(Cleaned_Products!J2:J601)", INR_INT_FMT),
    ]
    for idx, (label, formula, num_fmt) in enumerate(kpi_defs, start=1):
        c_lbl = ws_exec.cell(4, idx, label)
        c_lbl.font = KPI_LABEL_FONT
        c_lbl.fill = SLATE_FILL
        c_lbl.alignment = Alignment(horizontal="center", vertical="center")
        c_lbl.border = THIN_BORDER

        c_val = ws_exec.cell(5, idx, formula)
        c_val.font = KPI_VAL_FONT
        c_val.fill = CARD_FILL
        c_val.number_format = num_fmt
        c_val.alignment = Alignment(horizontal="center", vertical="center")
        c_val.border = THIN_BORDER
    ws_exec.row_dimensions[4].height = 22
    ws_exec.row_dimensions[5].height = 30

    # Category Performance Table (Rows 8..16) using SUMIFS on Cleaned_Products
    ws_exec["A7"] = "Category Revenue, Profitability & Return Performance (Live SUMIFS)"
    ws_exec["A7"].font = SECTION_FONT
    cat_headers = [
        "Category", "SKU Count", "Units Sold", "Net Revenue (₹)", "Gross Profit (₹)",
        "Gross Margin %", "Return Rate %", "Margin Health (IF)",
    ]
    for col_i, h in enumerate(cat_headers, start=1):
        ws_exec.cell(8, col_i, h)
    style_header_row(ws_exec, 8, len(cat_headers))

    for r_off, cat_name in enumerate(cat_agg["category"].tolist(), start=9):
        ws_exec.cell(r_off, 1, cat_name).font = BOLD_FONT
        ws_exec.cell(r_off, 2, f'=COUNTIFS(Cleaned_Products!C2:C601,A{r_off})').number_format = INT_FMT
        ws_exec.cell(r_off, 3, f'=SUMIFS(Cleaned_Products!H2:H601,Cleaned_Products!C2:C601,A{r_off})').number_format = INT_FMT
        ws_exec.cell(r_off, 4, f'=SUMIFS(Cleaned_Products!I2:I601,Cleaned_Products!C2:C601,A{r_off})').number_format = INR_INT_FMT
        ws_exec.cell(r_off, 5, f'=SUMIFS(Cleaned_Products!J2:J601,Cleaned_Products!C2:C601,A{r_off})').number_format = INR_INT_FMT
        ws_exec.cell(r_off, 6, f"=IF(D{r_off}>0,E{r_off}/D{r_off},0)").number_format = PCT_FMT
        ws_exec.cell(r_off, 7, f'=IF(SUMIFS(Cleaned_Products!L2:L601,Cleaned_Products!C2:C601,A{r_off})>0,SUMIFS(Cleaned_Products!K2:K601,Cleaned_Products!C2:C601,A{r_off})/SUMIFS(Cleaned_Products!L2:L601,Cleaned_Products!C2:C601,A{r_off}),0)').number_format = PCT_FMT
        ws_exec.cell(r_off, 8, f'=IF(F{r_off}>=0.35,"High Margin",IF(F{r_off}>=0.20,"Moderate Margin","Low Margin / Volume"))')
        for c in range(1, 9):
            ws_exec.cell(r_off, c).border = THIN_BORDER

    # Conditional formatting on Margin %
    ws_exec.conditional_formatting.add(
        "F9:F15",
        ColorScaleRule(start_type="min", start_color="FEE2E2", mid_type="percentile", mid_value=50, mid_color="FEF3C7", end_type="max", end_color="DCFCE7"),
    )

    # Payment Channel Summary Table (Rows 18..21)
    ws_exec["A17"] = "Payment Channel Risk Comparison: COD vs. Prepaid (Live COUNTIFS / SUMIFS)"
    ws_exec["A17"].font = SECTION_FONT
    pay_headers = ["Payment Channel", "Total Orders", "Cancelled Orders", "Cancellation Rate %", "Active Revenue (₹)", "Risk Flag (IF)"]
    for col_i, h in enumerate(pay_headers, start=1):
        ws_exec.cell(18, col_i, h)
    style_header_row(ws_exec, 18, len(pay_headers))

    for r_off, ch in enumerate(["Prepaid", "COD"], start=19):
        ws_exec.cell(r_off, 1, ch).font = BOLD_FONT
        ws_exec.cell(r_off, 2, f'=COUNTIFS(Cleaned_Orders!G2:G{n_ord_last},A{r_off})').number_format = INT_FMT
        ws_exec.cell(r_off, 3, f'=COUNTIFS(Cleaned_Orders!G2:G{n_ord_last},A{r_off},Cleaned_Orders!E2:E{n_ord_last},"Cancelled")').number_format = INT_FMT
        ws_exec.cell(r_off, 4, f"=IF(B{r_off}>0,C{r_off}/B{r_off},0)").number_format = PCT_FMT
        ws_exec.cell(r_off, 5, f'=SUMIFS(Cleaned_Orders!J2:J{n_ord_last},Cleaned_Orders!G2:G{n_ord_last},A{r_off},Cleaned_Orders!E2:E{n_ord_last},"<>Cancelled")').number_format = INR_INT_FMT
        ws_exec.cell(r_off, 6, f'=IF(D{r_off}>0.12,"High Cancellation Risk","Healthy Conversion")')
        for c in range(1, 7):
            ws_exec.cell(r_off, c).border = THIN_BORDER

    # Chart on Executive Summary: Category Net Revenue
    cat_chart = BarChart()
    cat_chart.type = "bar"
    cat_chart.title = "Net Revenue by Product Category (₹)"
    cat_chart.y_axis.title = "Category"
    cat_chart.x_axis.title = "Revenue (INR)"
    data_ref = Reference(ws_exec, min_col=4, min_row=8, max_row=15)
    cats_ref = Reference(ws_exec, min_col=1, min_row=9, max_row=15)
    cat_chart.add_data(data_ref, titles_from_data=True)
    cat_chart.set_categories(cats_ref)
    cat_chart.legend = None
    cat_chart.width = 16
    cat_chart.height = 9
    ws_exec.add_chart(cat_chart, "A23")
    auto_fit_columns(ws_exec, min_w=16, max_w=32)

    # -----------------------------------------------------------------------
    # SHEET 2: Monthly_Sales_Report (24 months)
    # -----------------------------------------------------------------------
    ws_monthly["A1"] = "SHOPPULSE — MONTHLY SALES & GROWTH REPORT (2024–2025)"
    ws_monthly["A1"].font = TITLE_FONT
    ws_monthly["A2"] = "Calculated dynamically via SUMIFS & COUNTIFS against Cleaned_Orders"
    ws_monthly["A2"].font = SUBTITLE_FONT

    m_headers = [
        "Order Month", "Total Orders", "Cancelled Orders", "Active Orders",
        "Net Revenue (₹)", "Average Order Value (₹)", "MoM Revenue Growth %", "Seasonality Flag (IF)",
    ]
    for col_i, h in enumerate(m_headers, start=1):
        ws_monthly.cell(4, col_i, h)
    style_header_row(ws_monthly, 4, len(m_headers))

    months_sorted = sorted(orders_enr["order_month"].unique().tolist())
    for i, m_str in enumerate(months_sorted):
        r = 5 + i
        ws_monthly.cell(r, 1, m_str).font = BOLD_FONT
        ws_monthly.cell(r, 2, f'=COUNTIFS(Cleaned_Orders!D2:D{n_ord_last},A{r})').number_format = INT_FMT
        ws_monthly.cell(r, 3, f'=COUNTIFS(Cleaned_Orders!D2:D{n_ord_last},A{r},Cleaned_Orders!E2:E{n_ord_last},"Cancelled")').number_format = INT_FMT
        ws_monthly.cell(r, 4, f"=B{r}-C{r}").number_format = INT_FMT
        ws_monthly.cell(r, 5, f'=SUMIFS(Cleaned_Orders!J2:J{n_ord_last},Cleaned_Orders!D2:D{n_ord_last},A{r},Cleaned_Orders!E2:E{n_ord_last},"<>Cancelled")').number_format = INR_INT_FMT
        ws_monthly.cell(r, 6, f"=IF(D{r}>0,E{r}/D{r},0)").number_format = INR_FMT
        if i == 0:
            ws_monthly.cell(r, 7, 0.0).number_format = PCT_FMT
        else:
            ws_monthly.cell(r, 7, f"=IF(E{r-1}>0,(E{r}-E{r-1})/E{r-1},0)").number_format = PCT_FMT
        ws_monthly.cell(r, 8, f'=IF(OR(RIGHT(A{r},2)="10",RIGHT(A{r},2)="11"),"Festive Peak",IF(G{r}>=0.10,"High Growth","Baseline"))')
        for c in range(1, 9):
            ws_monthly.cell(r, c).border = THIN_BORDER

    ws_monthly.conditional_formatting.add("E5:E28", DataBarRule(start_type="min", end_type="max", color="1D4ED8"))
    ws_monthly.conditional_formatting.add(
        "G5:G28",
        ColorScaleRule(start_type="min", start_color="FEE2E2", mid_type="num", mid_value=0, mid_color="FFFFFF", end_type="max", end_color="DCFCE7"),
    )

    m_chart = LineChart()
    m_chart.title = "Monthly Net Revenue Trend (₹)"
    m_chart.y_axis.title = "Revenue (INR)"
    m_chart.x_axis.title = "Month"
    m_data = Reference(ws_monthly, min_col=5, min_row=4, max_row=28)
    m_cats = Reference(ws_monthly, min_col=1, min_row=5, max_row=28)
    m_chart.add_data(m_data, titles_from_data=True)
    m_chart.set_categories(m_cats)
    m_chart.width = 20
    m_chart.height = 10
    ws_monthly.add_chart(m_chart, "J4")
    auto_fit_columns(ws_monthly, min_w=15, max_w=24)

    # -----------------------------------------------------------------------
    # SHEET 3: Pivot_Summary_Tables (Multi-Dimensional Cross-Tabs + Charts)
    # -----------------------------------------------------------------------
    ws_pivot["A1"] = "SHOPPULSE — PIVOT SUMMARY MATRICES & CROSS-TABS"
    ws_pivot["A1"].font = TITLE_FONT
    ws_pivot["A2"] = "Multi-dimensional Pivot-style matrices driven dynamically by SUMIFS & COUNTIFS"
    ws_pivot["A2"].font = SUBTITLE_FONT

    # Matrix 1: Payment Method x Order Status (Counts via COUNTIFS)
    ws_pivot["A4"] = "1. Order Volume Matrix: Payment Method × Order Status"
    ws_pivot["A4"].font = SECTION_FONT
    statuses = ["Delivered", "Returned", "Cancelled", "Shipped", "Processing"]
    p1_headers = ["Payment Method", *statuses, "Total Orders", "Cancellation Rate %"]
    for col_i, h in enumerate(p1_headers, start=1):
        ws_pivot.cell(5, col_i, h)
    style_header_row(ws_pivot, 5, len(p1_headers))

    pay_methods = ["UPI", "COD", "Credit Card", "Debit Card", "Net Banking", "Wallet"]
    for r_off, pm in enumerate(pay_methods, start=6):
        ws_pivot.cell(r_off, 1, pm).font = BOLD_FONT
        for s_idx, st in enumerate(statuses, start=2):
            ws_pivot.cell(
                r_off, s_idx,
                f'=COUNTIFS(Cleaned_Orders!F2:F{n_ord_last},$A{r_off},Cleaned_Orders!E2:E{n_ord_last},"{st}")'
            ).number_format = INT_FMT
        ws_pivot.cell(r_off, 7, f"=SUM(B{r_off}:F{r_off})").number_format = INT_FMT
        ws_pivot.cell(r_off, 8, f"=IF(G{r_off}>0,D{r_off}/G{r_off},0)").number_format = PCT_FMT
        for c in range(1, 9):
            ws_pivot.cell(r_off, c).border = THIN_BORDER

    # Matrix 2: Top 10 States Revenue & Cancellation Matrix
    ws_pivot["A14"] = "2. Regional Performance Matrix: Top 12 States Revenue × Order Status"
    ws_pivot["A14"].font = SECTION_FONT
    p2_headers = ["State", "Total Orders", "Cancelled Orders", "Cancellation Rate %", "Active Revenue (₹)", "Avg Order Value (₹)"]
    for col_i, h in enumerate(p2_headers, start=1):
        ws_pivot.cell(15, col_i, h)
    style_header_row(ws_pivot, 15, len(p2_headers))

    top_states = (
        orders_enr[orders_enr["order_status"] != "Cancelled"]
        .groupby("state")["total_amount"]
        .sum()
        .sort_values(ascending=False)
        .head(12)
        .index.tolist()
    )
    for r_off, st_name in enumerate(top_states, start=16):
        ws_pivot.cell(r_off, 1, st_name).font = BOLD_FONT
        ws_pivot.cell(r_off, 2, f'=COUNTIFS(Cleaned_Orders!H2:H{n_ord_last},$A{r_off})').number_format = INT_FMT
        ws_pivot.cell(r_off, 3, f'=COUNTIFS(Cleaned_Orders!H2:H{n_ord_last},$A{r_off},Cleaned_Orders!E2:E{n_ord_last},"Cancelled")').number_format = INT_FMT
        ws_pivot.cell(r_off, 4, f"=IF(B{r_off}>0,C{r_off}/B{r_off},0)").number_format = PCT_FMT
        ws_pivot.cell(r_off, 5, f'=SUMIFS(Cleaned_Orders!J2:J{n_ord_last},Cleaned_Orders!H2:H{n_ord_last},$A{r_off},Cleaned_Orders!E2:E{n_ord_last},"<>Cancelled")').number_format = INR_INT_FMT
        ws_pivot.cell(r_off, 6, f"=IF((B{r_off}-C{r_off})>0,E{r_off}/(B{r_off}-C{r_off}),0)").number_format = INR_FMT
        for c in range(1, 7):
            ws_pivot.cell(r_off, c).border = THIN_BORDER

    st_chart = BarChart()
    st_chart.type = "col"
    st_chart.title = "Active Net Revenue by Top 12 States (₹)"
    st_data = Reference(ws_pivot, min_col=5, min_row=15, max_row=27)
    st_cats = Reference(ws_pivot, min_col=1, min_row=16, max_row=27)
    st_chart.add_data(st_data, titles_from_data=True)
    st_chart.set_categories(st_cats)
    st_chart.legend = None
    st_chart.width = 18
    st_chart.height = 10
    ws_pivot.add_chart(st_chart, "J5")
    auto_fit_columns(ws_pivot, min_w=14, max_w=24)

    # -----------------------------------------------------------------------
    # SHEET 4: Product_Lookup_Tool (XLOOKUP + IF)
    # -----------------------------------------------------------------------
    ws_lookup["A1"] = "SHOPPULSE — INTERACTIVE SKU LOOKUP & DIAGNOSTIC TOOL (XLOOKUP)"
    ws_lookup["A1"].font = TITLE_FONT
    ws_lookup["A2"] = "Change any Product ID in Column A (Rows 5–14) to dynamically retrieve SKU metrics via _xlfn.XLOOKUP"
    ws_lookup["A2"].font = SUBTITLE_FONT

    l_headers = [
        "Input Product ID", "Product Name (XLOOKUP)", "Category (XLOOKUP)", "Brand (XLOOKUP)",
        "Selling Price (₹)", "Units Sold", "Net Revenue (₹)", "Gross Profit (₹)", "Margin %", "Return Rate %", "Diagnostic Flag (IF)",
    ]
    for col_i, h in enumerate(l_headers, start=1):
        ws_lookup.cell(4, col_i, h)
    style_header_row(ws_lookup, 4, len(l_headers))

    sample_pids = products_enr.sort_values("net_revenue", ascending=False)["product_id"].head(10).tolist()
    for r_off, pid in enumerate(sample_pids, start=5):
        ws_lookup.cell(r_off, 1, pid).font = BOLD_FONT
        ws_lookup.cell(r_off, 1).fill = ACCENT_AMBER
        ws_lookup.cell(r_off, 2, f'=_xlfn.XLOOKUP(A{r_off},Cleaned_Products!$A$2:$A$601,Cleaned_Products!$B$2:$B$601,"Not Found")')
        ws_lookup.cell(r_off, 3, f'=_xlfn.XLOOKUP(A{r_off},Cleaned_Products!$A$2:$A$601,Cleaned_Products!$C$2:$C$601,"-")')
        ws_lookup.cell(r_off, 4, f'=_xlfn.XLOOKUP(A{r_off},Cleaned_Products!$A$2:$A$601,Cleaned_Products!$E$2:$E$601,"-")')
        ws_lookup.cell(r_off, 5, f'=_xlfn.XLOOKUP(A{r_off},Cleaned_Products!$A$2:$A$601,Cleaned_Products!$F$2:$F$601,0)').number_format = INR_FMT
        ws_lookup.cell(r_off, 6, f'=_xlfn.XLOOKUP(A{r_off},Cleaned_Products!$A$2:$A$601,Cleaned_Products!$H$2:$H$601,0)').number_format = INT_FMT
        ws_lookup.cell(r_off, 7, f'=_xlfn.XLOOKUP(A{r_off},Cleaned_Products!$A$2:$A$601,Cleaned_Products!$I$2:$I$601,0)').number_format = INR_INT_FMT
        ws_lookup.cell(r_off, 8, f'=_xlfn.XLOOKUP(A{r_off},Cleaned_Products!$A$2:$A$601,Cleaned_Products!$J$2:$J$601,0)').number_format = INR_INT_FMT
        ws_lookup.cell(r_off, 9, f"=IF(G{r_off}>0,H{r_off}/G{r_off},0)").number_format = PCT_FMT
        ws_lookup.cell(r_off, 10, f'=_xlfn.XLOOKUP(A{r_off},Cleaned_Products!$A$2:$A$601,Cleaned_Products!$K$2:$K$601,0)/MAX(1,_xlfn.XLOOKUP(A{r_off},Cleaned_Products!$A$2:$A$601,Cleaned_Products!$L$2:$L$601,1))').number_format = PCT_FMT
        ws_lookup.cell(r_off, 11, f'=IF(J{r_off}>0.12,"High Return Alert",IF(I{r_off}>=0.25,"Profit Star","Core Revenue Driver"))')
        for c in range(1, 12):
            ws_lookup.cell(r_off, c).border = THIN_BORDER
    auto_fit_columns(ws_lookup, min_w=14, max_w=34)

    out_path = EXCEL_DIR / "ShopPulse_Analytics.xlsx"
    wb.save(out_path)
    print(f"Saved Excel workbook -> {out_path.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()
