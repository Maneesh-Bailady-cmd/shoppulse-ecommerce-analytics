"""
ShopPulse Jupyter Notebook Generator
------------------------------------
Creates the 4 structured analytical notebooks in notebooks/:
  - 01_Data_Cleaning.ipynb
  - 02_EDA.ipynb
  - 03_Customer_Analytics.ipynb
  - 04_Business_Insights.ipynb
"""

from __future__ import annotations

from pathlib import Path
import nbformat as nbf

BASE_DIR = Path(__file__).resolve().parent.parent
NB_DIR = BASE_DIR / "notebooks"


def md(text: str):
    return nbf.v4.new_markdown_cell(text)


def code(src: str):
    return nbf.v4.new_code_cell(src.strip())


def build_01_cleaning():
    nb = nbf.v4.new_notebook()
    nb.cells = [
        md(
            "# 01. ShopPulse Data Cleaning & Quality Audit\n\n"
            "This notebook inspects raw datasets in `data/raw/`, documents anomalies, runs the "
            "reproducible cleaning pipeline (`src/data_cleaning.py`), and validates referential integrity on `data/processed/`."
        ),
        code(
            """
import json
from pathlib import Path
import pandas as pd

BASE_DIR = Path("..").resolve()
RAW_DIR = BASE_DIR / "data" / "raw"
PROC_DIR = BASE_DIR / "data" / "processed"

tables = ["customers", "products", "orders", "order_items", "payments", "deliveries", "returns"]
raw_counts = {t: len(pd.read_csv(RAW_DIR / f"{t}.csv", dtype=str)) for t in tables}
clean_counts = {t: len(pd.read_csv(PROC_DIR / f"{t}.csv")) for t in tables}

audit_df = pd.DataFrame({
    "Table": tables,
    "Raw_Rows": [raw_counts[t] for t in tables],
    "Clean_Rows": [clean_counts[t] for t in tables],
})
audit_df["Rows_Removed_Or_Fixed"] = audit_df["Raw_Rows"] - audit_df["Clean_Rows"]
audit_df
"""
        ),
        code(
            """
summary = json.loads((PROC_DIR / "cleaning_summary.json").read_text(encoding="utf-8"))
for tbl, info in summary["tables"].items():
    print(f"=== {tbl.upper()} ===")
    for act in info["actions"]:
        print("  -", act)
print("\\nOrder total mismatches reconciled:", summary["order_total_mismatches"])
"""
        ),
        code(
            """
# Referential integrity verification on cleaned tables
cust = pd.read_csv(PROC_DIR / "customers.csv")
prod = pd.read_csv(PROC_DIR / "products.csv")
orders = pd.read_csv(PROC_DIR / "orders.csv")
items = pd.read_csv(PROC_DIR / "order_items.csv")
pay = pd.read_csv(PROC_DIR / "payments.csv")
deliv = pd.read_csv(PROC_DIR / "deliveries.csv")
ret = pd.read_csv(PROC_DIR / "returns.csv")

assert orders["customer_id"].isin(cust["customer_id"]).all()
assert items["order_id"].isin(orders["order_id"]).all()
assert items["product_id"].isin(prod["product_id"]).all()
assert pay["order_id"].isin(orders["order_id"]).all()
assert deliv["order_id"].isin(orders["order_id"]).all()
assert ret["order_item_id"].isin(items["order_item_id"]).all()
print("All 6 foreign-key integrity checks PASSED (100% referential integrity).")
"""
        ),
    ]
    return nb


def build_02_eda():
    nb = nbf.v4.new_notebook()
    nb.cells = [
        md(
            "# 02. ShopPulse Exploratory Data Analysis (EDA)\n\n"
            "Covers Sales, Product & Margin, Payment, Returns, and Delivery SLA analysis over the 65,000-order cleaned warehouse."
        ),
        code(
            """
import json
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = Path("..").resolve()
metrics = json.loads((BASE_DIR / "data" / "processed" / "eda_metrics.json").read_text(encoding="utf-8"))
pd.Series(metrics["kpis"], name="Value").to_frame()
"""
        ),
        code(
            """
cat_df = pd.DataFrame(metrics["category_performance"])
cat_df[["category", "orders", "units_sold", "net_revenue", "gross_profit", "margin_pct", "revenue_share_pct"]]
"""
        ),
        code(
            """
pay_df = pd.DataFrame(metrics["payment_orders"])
print("Statistical Test (COD vs Prepaid Cancellation):")
print(metrics["statistical_tests"])
pay_df
"""
        ),
        code(
            """
ret_reasons = pd.DataFrame(metrics["return_reasons"])
cat_returns = pd.DataFrame(metrics["category_returns"])
display(ret_reasons)
display(cat_returns)
"""
        ),
        code(
            """
state_del = pd.DataFrame(metrics["state_delivery"])
state_del.head(10)
"""
        ),
    ]
    return nb


def build_03_customer_analytics():
    nb = nbf.v4.new_notebook()
    nb.cells = [
        md(
            "# 03. ShopPulse Customer Analytics: Repeat Behavior, CLV, RFM & Cohort Retention\n\n"
            "Deep dive into buyer frequency, lifetime value by tier, RFM quartile segmentation, and 2024 monthly cohort retention."
        ),
        code(
            """
import json
from pathlib import Path
import pandas as pd

BASE_DIR = Path("..").resolve()
metrics = json.loads((BASE_DIR / "data" / "processed" / "eda_metrics.json").read_text(encoding="utf-8"))

print("=== One-Time vs Repeat Buyers ===")
display(pd.DataFrame(metrics["buyer_split"]))

print("\\n=== Customer Tier CLV ===")
display(pd.DataFrame(metrics["segment_clv"]))
"""
        ),
        code(
            """
print("=== RFM Behavioral Segmentation ===")
rfm_df = pd.DataFrame(metrics["rfm_summary"])
display(rfm_df)
"""
        ),
        code(
            """
print("=== 2024 Monthly Cohort Retention Matrix (%) ===")
cohort_df = pd.DataFrame.from_dict(metrics["cohort_retention_pct"], orient="index")
cohort_df.columns = [f"Month_{c}" for c in cohort_df.columns]
cohort_df
"""
        ),
    ]
    return nb


def build_04_insights():
    nb = nbf.v4.new_notebook()
    nb.cells = [
        md(
            "# 04. ShopPulse Business Insights & Hypothesis Validation\n\n"
            "Validates key management questions including Discount Margin Erosion, Delayed-Delivery Return Impact, "
            "High-Return Star SKUs, and Regional Cancellation Hotspots."
        ),
        code(
            """
import json
from pathlib import Path
import pandas as pd

BASE_DIR = Path("..").resolve()
metrics = json.loads((BASE_DIR / "data" / "processed" / "eda_metrics.json").read_text(encoding="utf-8"))

print("=== Discount Band Margin & Return Impact ===")
display(pd.DataFrame(metrics["discount_impact"]))

print("\\n=== Top High-Return Star Products (>15% Return Rate, >=100 Units) ===")
display(pd.DataFrame(metrics["high_return_star_products"]))
"""
        ),
        code(
            """
print("=== State Cancellation & Revenue Overview ===")
display(pd.DataFrame(metrics["state_orders"]).sort_values("cancellation_rate_pct", ascending=False))
"""
        ),
    ]
    return nb


def main() -> None:
    NB_DIR.mkdir(parents=True, exist_ok=True)
    builders = {
        "01_Data_Cleaning.ipynb": build_01_cleaning,
        "02_EDA.ipynb": build_02_eda,
        "03_Customer_Analytics.ipynb": build_03_customer_analytics,
        "04_Business_Insights.ipynb": build_04_insights,
    }
    for fname, fn in builders.items():
        path = NB_DIR / fname
        nbf.write(fn(), path)
        print(f"Created notebook -> {path.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()
