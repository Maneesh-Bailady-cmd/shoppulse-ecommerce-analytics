"""
ShopPulse Raw Dataset Generator
-------------------------------
Generates a realistic Indian e-commerce dataset (~65,000 orders across 2024-2025)
with 7 relational tables:
  1. customers
  2. products
  3. orders
  4. order_items
  5. payments
  6. deliveries
  7. returns

After generating the consistent relational dataset, realistic operational data-quality
defects (missing values, duplicates, mixed date formats, currency strings, typos/casing
inconsistencies, invalid constraints, extreme outliers, and orphan FKs) are injected
into data/raw/*.csv so that src/data_cleaning.py can detect, document, and remediate them.
"""

from __future__ import annotations

import json
import os
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"


# ---------------------------------------------------------------------------
# Reference Master Data (Indian Geography, Names, Brands, Categories)
# ---------------------------------------------------------------------------
CITIES = [
    # (city, state, tier, population_weight, base_delivery_days, delay_prob)
    ("Mumbai", "Maharashtra", 1, 0.105, 2, 0.07),
    ("Delhi", "Delhi", 1, 0.095, 2, 0.08),
    ("Bengaluru", "Karnataka", 1, 0.100, 2, 0.06),
    ("Hyderabad", "Telangana", 1, 0.075, 2, 0.07),
    ("Chennai", "Tamil Nadu", 1, 0.065, 3, 0.08),
    ("Pune", "Maharashtra", 1, 0.060, 2, 0.07),
    ("Kolkata", "West Bengal", 1, 0.055, 3, 0.10),
    ("Ahmedabad", "Gujarat", 1, 0.045, 3, 0.09),
    ("Jaipur", "Rajasthan", 2, 0.035, 4, 0.12),
    ("Lucknow", "Uttar Pradesh", 2, 0.035, 4, 0.14),
    ("Surat", "Gujarat", 2, 0.028, 3, 0.10),
    ("Kochi", "Kerala", 2, 0.026, 4, 0.11),
    ("Indore", "Madhya Pradesh", 2, 0.025, 4, 0.12),
    ("Chandigarh", "Punjab", 2, 0.022, 3, 0.10),
    ("Nagpur", "Maharashtra", 2, 0.022, 4, 0.12),
    ("Coimbatore", "Tamil Nadu", 2, 0.022, 4, 0.11),
    ("Visakhapatnam", "Andhra Pradesh", 2, 0.020, 4, 0.13),
    ("Bhopal", "Madhya Pradesh", 2, 0.018, 4, 0.14),
    ("Patna", "Bihar", 3, 0.022, 6, 0.24),
    ("Guwahati", "Assam", 3, 0.016, 7, 0.28),
    ("Bhubaneswar", "Odisha", 3, 0.018, 5, 0.19),
    ("Ranchi", "Jharkhand", 3, 0.014, 6, 0.23),
    ("Thiruvananthapuram", "Kerala", 2, 0.015, 4, 0.12),
    ("Vadodara", "Gujarat", 2, 0.015, 3, 0.10),
    ("Kanpur", "Uttar Pradesh", 3, 0.016, 5, 0.19),
    ("Varanasi", "Uttar Pradesh", 3, 0.012, 5, 0.21),
    ("Raipur", "Chhattisgarh", 3, 0.010, 6, 0.22),
    ("Ludhiana", "Punjab", 2, 0.008, 4, 0.13),
]

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
    "Krishna", "Ishaan", "Shaurya", "Atharv", "Rohan", "Kabir", "Karthik", "Pranav",
    "Ananya", "Diya", "Saanvi", "Aadhya", "Kiara", "Pari", "Myra", "Aarohi",
    "Anika", "Navya", "Riya", "Sneha", "Pooja", "Neha", "Kavya", "Shruti",
    "Rahul", "Amit", "Vikram", "Suresh", "Deepak", "Manish", "Nikhil", "Gaurav",
    "Priya", "Meera", "Tanvi", "Nandini", "Divya", "Swati", "Komal", "Ritika",
]

LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Reddy", "Nair", "Iyer", "Gupta", "Singh",
    "Kumar", "Joshi", "Kulkarni", "Deshmukh", "Mehta", "Shah", "Agarwal", "Banerjee",
    "Chatterjee", "Mukherjee", "Rao", "Menon", "Pillai", "Choudhary", "Mishra", "Tiwari",
    "Pandey", "Bhat", "Shetty", "Gowda", "Das", "Bose", "Kapoor", "Malhotra",
]

CATALOG_BLUEPRINTS = {
    "Electronics": {
        "Smartphones": {
            "brands": ["Samsung", "Xiaomi", "Realme", "OnePlus", "Apple", "Vivo"],
            "items": ["5G Smartphone 128GB", "Pro Max 256GB", "Note Series 5G", "Nord CE Lite", "Ultra 5G"],
            "price_range": (11999, 79999),
            "margin_range": (0.11, 0.19),
            "return_rate": 0.055,
        },
        "Laptops & Accessories": {
            "brands": ["HP", "Lenovo", "Dell", "Asus", "Logitech", "Acer"],
            "items": ["Thin & Light Laptop i5", "Gaming Laptop RTX", "Wireless Mouse", "Mechanical Keyboard", "USB-C Hub"],
            "price_range": (899, 68999),
            "margin_range": (0.13, 0.24),
            "return_rate": 0.050,
        },
        "Audio & Wearables": {
            "brands": ["boAt", "Noise", "Sony", "JBL", "OnePlus", "Apple"],
            "items": ["TWS Earbuds ANC", "AMOLED Smartwatch", "Bluetooth Neckband", "Portable Soundbar", "Over-Ear Headphones"],
            "price_range": (1199, 19999),
            "margin_range": (0.22, 0.34),
            "return_rate": 0.075,
        },
        "Tablets & Peripherals": {
            "brands": ["Samsung", "Lenovo", "Apple", "SanDisk", "TP-Link"],
            "items": ["11-inch Wi-Fi Tablet", "1TB Portable SSD", "Dual-Band Wi-Fi 6 Router", "Power Bank 20000mAh"],
            "price_range": (1299, 39999),
            "margin_range": (0.15, 0.26),
            "return_rate": 0.045,
        },
    },
    "Fashion": {
        "Men's Apparel": {
            "brands": ["Allen Solly", "Peter England", "US Polo Assn", "Levi's", "HRX", "Roadster"],
            "items": ["Slim Fit Cotton Shirt", "Chino Trousers", "Polo T-Shirt", "Denim Jeans", "Hooded Sweatshirt"],
            "price_range": (599, 3499),
            "margin_range": (0.38, 0.52),
            "return_rate": 0.145,
        },
        "Women's Ethnic & Western": {
            "brands": ["Biba", "Fabindia", "W", "Aurelia", "Zara", "Vero Moda"],
            "items": ["Printed Anarkali Kurta", "Cotton Kurti Set", "A-Line Midi Dress", "Silk Blend Saree", "High-Rise Trousers"],
            "price_range": (799, 5499),
            "margin_range": (0.40, 0.55),
            "return_rate": 0.175,
        },
        "Footwear": {
            "brands": ["Nike", "Puma", "Adidas", "Campus", "Bata", "Skechers"],
            "items": ["Running Shoes", "Casual Sneakers", "Formal Leather Loafers", "Walking Slip-Ons", "Sports Sandals"],
            "price_range": (899, 6999),
            "margin_range": (0.34, 0.48),
            "return_rate": 0.185,
        },
        "Watches & Bags": {
            "brands": ["Titan", "Fastrack", "Wildcraft", "American Tourister", "Fossil"],
            "items": ["Analog Chronograph Watch", "Laptop Backpack 30L", "Cabin Trolley Bag", "Leather Crossbody Bag"],
            "price_range": (1199, 8999),
            "margin_range": (0.35, 0.50),
            "return_rate": 0.095,
        },
    },
    "Home & Kitchen": {
        "Cookware & Dining": {
            "brands": ["Prestige", "Pigeon", "Hawkins", "Milton", "Borosil"],
            "items": ["Non-Stick Cookware Set", "Stainless Steel Pressure Cooker", "Thermosteel Flask 1L", "Glass Lunchbox Set"],
            "price_range": (499, 4999),
            "margin_range": (0.28, 0.42),
            "return_rate": 0.065,
        },
        "Bedding & Bath": {
            "brands": ["Bombay Dyeing", "Spaces", "Wakefit", "Sleepwell"],
            "items": ["Cotton Bedsheet King Size", "Memory Foam Pillow", "Microfiber Bath Towel Set", "Orthopedic Mattress Topper"],
            "price_range": (599, 6499),
            "margin_range": (0.34, 0.46),
            "return_rate": 0.080,
        },
        "Home Decor & Lighting": {
            "brands": ["Philips", "Wipro", "Home Centre", "Solimo"],
            "items": ["Smart LED Bulb Pack", "Table Lamp", "Blackout Curtain Pair", "Wall Clock Minimalist"],
            "price_range": (399, 3499),
            "margin_range": (0.32, 0.45),
            "return_rate": 0.070,
        },
    },
    "Beauty & Personal Care": {
        "Skincare": {
            "brands": ["Minimalist", "Mamaearth", "Cetaphil", "Dot & Key", "Garnier"],
            "items": ["Vitamin C Face Serum", "Niacinamide Moisturizer", "SPF 50 Sunscreen Gel", "Gentle Face Cleanser"],
            "price_range": (249, 1499),
            "margin_range": (0.42, 0.56),
            "return_rate": 0.030,
        },
        "Haircare & Grooming": {
            "brands": ["Philips", "L'Oreal", "Beardo", "TRESemme", "Havells"],
            "items": ["Beard Trimmer Pro", "Keratin Repair Shampoo", "Hair Dryer 1600W", "Argan Hair Serum"],
            "price_range": (349, 2999),
            "margin_range": (0.36, 0.50),
            "return_rate": 0.040,
        },
        "Makeup & Fragrances": {
            "brands": ["Lakme", "Maybelline", "Sugar", "Fogg", "Titan Skinn"],
            "items": ["Matte Liquid Lipstick", "Compact Foundation", "Eau De Parfum 100ml", "Waterproof Mascara"],
            "price_range": (299, 2499),
            "margin_range": (0.44, 0.58),
            "return_rate": 0.035,
        },
    },
    "Appliances": {
        "Kitchen Appliances": {
            "brands": ["Philips", "Bajaj", "Preethi", "Wonderchef", "Morphy Richards"],
            "items": ["Mixer Grinder 750W", "Digital Air Fryer 4.5L", "Electric Kettle 1.5L", "Induction Cooktop"],
            "price_range": (999, 8999),
            "margin_range": (0.18, 0.28),
            "return_rate": 0.085,
        },
        "Cooling & Cleaning": {
            "brands": ["LG", "Whirlpool", "Samsung", "Dyson", "Eureka Forbes"],
            "items": ["Robotic Vacuum Cleaner", "Air Purifier HEPA", "Steam Iron 1800W", "Microwave Oven 20L"],
            "price_range": (1499, 24999),
            "margin_range": (0.14, 0.24),
            "return_rate": 0.080,
        },
    },
    "Books & Stationery": {
        "Books": {
            "brands": ["Penguin India", "HarperCollins", "Arihant", "Rupa", "Jaico"],
            "items": ["Atomic Habits Paperback", "UPSC General Studies Manual", "Indian Polity Reference", "Business Strategy Classics"],
            "price_range": (199, 1299),
            "margin_range": (0.32, 0.45),
            "return_rate": 0.025,
        },
        "Office Stationery": {
            "brands": ["Classmate", "Parker", "Casio", "Cello"],
            "items": ["Scientific Calculator", "Rollerball Gift Pen", "A4 Notebook Pack of 6", "Desk Organizer Set"],
            "price_range": (199, 1999),
            "margin_range": (0.35, 0.48),
            "return_rate": 0.020,
        },
    },
    "Sports & Fitness": {
        "Fitness Equipment": {
            "brands": ["Boldfit", "Decathlon", "Kore", "Nivia", "Fitkit"],
            "items": ["Adjustable Dumbbell Set", "Anti-Slip Yoga Mat 6mm", "Resistance Bands Kit", "Digital Skipping Rope"],
            "price_range": (349, 5999),
            "margin_range": (0.28, 0.40),
            "return_rate": 0.060,
        },
        "Outdoor & Cycling": {
            "brands": ["Hero", "Yonex", "Cosco", "Decathlon"],
            "items": ["Graphite Badminton Racquet", "Football Size 5", "Cycling Helmet", "Trekking Backpack 45L"],
            "price_range": (499, 7999),
            "margin_range": (0.26, 0.38),
            "return_rate": 0.065,
        },
    },
}


def generate_customers(rng: np.random.Generator, n_customers: int = 18000) -> pd.DataFrame:
    city_names = [c[0] for c in CITIES]
    city_weights = np.array([c[3] for c in CITIES])
    city_weights = city_weights / city_weights.sum()
    city_state_map = {c[0]: c[1] for c in CITIES}

    chosen_cities = rng.choice(city_names, size=n_customers, p=city_weights)
    states = [city_state_map[c] for c in chosen_cities]

    firsts = rng.choice(FIRST_NAMES, size=n_customers)
    lasts = rng.choice(LAST_NAMES, size=n_customers)
    names = [f"{f} {l}" for f, l in zip(firsts, lasts)]

    age_groups = rng.choice(
        ["18-24", "25-34", "35-44", "45-54", "55+"],
        size=n_customers,
        p=[0.22, 0.41, 0.22, 0.10, 0.05],
    )
    segments = rng.choice(
        ["Mass Market", "Value Seeker", "Prime Member", "Affluent"],
        size=n_customers,
        p=[0.36, 0.31, 0.22, 0.11],
    )

    start_reg = date(2022, 1, 1)
    # Skew registration so ~65% registered before 2024-06 and ~35% during 2024-2025
    reg_offsets = rng.integers(0, (date(2025, 11, 30) - start_reg).days, size=n_customers)
    reg_dates = [(start_reg + timedelta(days=int(d))).isoformat() for d in reg_offsets]

    return pd.DataFrame(
        {
            "customer_id": [f"CUST{i:06d}" for i in range(1, n_customers + 1)],
            "customer_name": names,
            "age_group": age_groups,
            "city": chosen_cities,
            "state": states,
            "registration_date": reg_dates,
            "customer_segment": segments,
        }
    )


def generate_products(rng: np.random.Generator, n_products: int = 600) -> tuple[pd.DataFrame, dict]:
    records = []
    product_meta = {}
    idx = 1

    # Distribute 600 products evenly across all subcategories with slight weighting
    subcats = []
    for cat, sub_dict in CATALOG_BLUEPRINTS.items():
        for sub, spec in sub_dict.items():
            subcats.append((cat, sub, spec))

    per_sub = n_products // len(subcats)
    remainder = n_products % len(subcats)

    for s_i, (cat, sub, spec) in enumerate(subcats):
        count = per_sub + (1 if s_i < remainder else 0)
        lo_p, hi_p = spec["price_range"]
        lo_m, hi_m = spec["margin_range"]
        for k in range(count):
            brand = spec["brands"][k % len(spec["brands"])]
            base_item = spec["items"][(k // len(spec["brands"])) % len(spec["items"])]
            variant = f"V{(k // (len(spec['brands']) * len(spec['items']))) + 1}"
            if variant == "V1":
                pname = f"{brand} {base_item}"
            else:
                pname = f"{brand} {base_item} ({variant})"

            # Realistic INR price ending in 9 or 99
            raw_price = rng.uniform(lo_p, hi_p)
            selling_price = round(max(149.0, (round(raw_price / 50) * 50) - 1), 2)
            margin = float(rng.uniform(lo_m, hi_m))
            cost_price = round(selling_price * (1.0 - margin), 2)

            pid = f"PROD{idx:04d}"
            records.append(
                {
                    "product_id": pid,
                    "product_name": pname,
                    "category": cat,
                    "subcategory": sub,
                    "brand": brand,
                    "selling_price": selling_price,
                    "cost_price": cost_price,
                }
            )
            product_meta[pid] = {
                "category": cat,
                "subcategory": sub,
                "selling_price": selling_price,
                "return_rate": spec["return_rate"],
            }
            idx += 1

    return pd.DataFrame(records), product_meta


def build_daily_order_weights() -> tuple[list[date], np.ndarray]:
    start = date(2024, 1, 1)
    end = date(2025, 12, 31)
    days = []
    weights = []
    cur = start
    while cur <= end:
        days.append(cur)
        w = 1.0
        # 18% YoY growth in 2025
        if cur.year == 2025:
            w *= 1.18
        # Weekend lift (Sat/Sun)
        if cur.weekday() in (5, 6):
            w *= 1.18
        # Monthly / Indian festival seasonality
        if cur.month == 1 and 18 <= cur.day <= 27:
            w *= 1.45  # Republic Day Sale
        elif cur.month in (6, 7) and 10 <= cur.day <= 22:
            w *= 1.25  # End of Season Sale
        elif cur.month == 8 and 10 <= cur.day <= 16:
            w *= 1.30  # Freedom Sale
        elif cur.month == 10 and 1 <= cur.day <= 15:
            w *= 2.05  # Big Billion / Dussehra Surge
        elif cur.month == 10 and cur.day > 15:
            w *= 1.55
        elif cur.month == 11 and 1 <= cur.day <= 14:
            w *= 1.85  # Diwali Festive Wave
        elif cur.month == 12 and 18 <= cur.day <= 31:
            w *= 1.35  # Year-End Sale
        elif cur.month in (2, 4):
            w *= 0.88  # Lean post-sale months
        weights.append(w)
        cur += timedelta(days=1)

    w_arr = np.array(weights, dtype=float)
    w_arr /= w_arr.sum()
    return days, w_arr


def generate_clean_relational_data(
    n_customers: int = 18000,
    n_products: int = 600,
    n_orders: int = 65000,
) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(SEED)

    customers_df = generate_customers(rng, n_customers)
    products_df, product_meta = generate_products(rng, n_products)

    city_lookup = {c[0]: (c[2], c[4], c[5]) for c in CITIES}  # city -> (tier, base_days, delay_prob)

    # Customer arrays for fast indexing
    cust_ids = customers_df["customer_id"].to_numpy()
    cust_reg = np.array([date.fromisoformat(d) for d in customers_df["registration_date"]])
    cust_seg = customers_df["customer_segment"].to_numpy()
    cust_city = customers_df["city"].to_numpy()

    # Segment-based order propensity so Prime Member & Affluent buy more frequently
    seg_weight_map = {
        "Mass Market": 0.65,
        "Value Seeker": 0.90,
        "Prime Member": 1.65,
        "Affluent": 1.45,
    }
    cust_weights = np.array([seg_weight_map[s] for s in cust_seg], dtype=float)
    cust_weights /= cust_weights.sum()

    # Product popularity weights (Pareto-like: Fashion & Electronics move more units)
    cat_vol_weight = {
        "Fashion": 1.8,
        "Electronics": 1.2,
        "Beauty & Personal Care": 1.5,
        "Home & Kitchen": 1.1,
        "Books & Stationery": 0.9,
        "Sports & Fitness": 0.75,
        "Appliances": 0.65,
    }
    prod_ids = products_df["product_id"].to_numpy()
    prod_cats = products_df["category"].to_numpy()
    prod_prices = products_df["selling_price"].to_numpy()
    prod_weights = np.array([cat_vol_weight[c] * rng.uniform(0.4, 1.8) for c in prod_cats], dtype=float)
    prod_weights /= prod_weights.sum()

    all_days, day_weights = build_daily_order_weights()
    all_days_arr = np.array(all_days)

    # Sample order customers and dates (respecting registration_date <= order_date)
    chosen_cust_idx = rng.choice(n_customers, size=n_orders, p=cust_weights)
    chosen_day_idx = rng.choice(len(all_days), size=n_orders, p=day_weights)
    order_dates = all_days_arr[chosen_day_idx]

    # Ensure order_date >= registration_date; if earlier, shift registration_date back or push order_date forward
    for i in range(n_orders):
        ci = chosen_cust_idx[i]
        if order_dates[i] < cust_reg[ci]:
            # Shift order date into valid post-registration window within 2024-2025
            min_d = max(cust_reg[ci], date(2024, 1, 1))
            span = max(1, (date(2025, 12, 31) - min_d).days)
            order_dates[i] = min_d + timedelta(days=int(rng.integers(0, span)))

    # Sort orders chronologically for natural IDs
    sort_idx = np.argsort(order_dates)
    chosen_cust_idx = chosen_cust_idx[sort_idx]
    order_dates = order_dates[sort_idx]

    # Payment methods by segment
    pay_methods_list = ["UPI", "COD", "Credit Card", "Debit Card", "Net Banking", "Wallet"]

    orders_rows = []
    items_rows = []
    payments_rows = []
    deliveries_rows = []
    returns_rows = []

    item_counter = 1
    pay_counter = 1
    del_counter = 1
    ret_counter = 1

    cutoff_recent = date(2025, 12, 24)

    for o_i in range(n_orders):
        oid = f"ORD{o_i + 1:06d}"
        ci = chosen_cust_idx[o_i]
        cid = cust_ids[ci]
        seg = cust_seg[ci]
        city = cust_city[ci]
        odate = order_dates[o_i]

        # Segment-driven payment method probability
        if seg == "Affluent":
            pm_probs = [0.42, 0.09, 0.30, 0.08, 0.06, 0.05]
        elif seg == "Prime Member":
            pm_probs = [0.50, 0.14, 0.18, 0.08, 0.05, 0.05]
        elif seg == "Value Seeker":
            pm_probs = [0.47, 0.27, 0.10, 0.08, 0.04, 0.04]
        else:
            pm_probs = [0.42, 0.35, 0.07, 0.09, 0.03, 0.04]
        pmethod = rng.choice(pay_methods_list, p=pm_probs)

        # Basket size (1 to 4 items)
        n_items = int(rng.choice([1, 2, 3, 4], p=[0.62, 0.24, 0.10, 0.04]))
        chosen_p_idx = rng.choice(n_products, size=n_items, replace=False, p=prod_weights)

        order_total = 0.0
        order_line_items = []
        is_festive = odate.month in (10, 11) or (odate.month == 1 and 18 <= odate.day <= 27)

        for pi in chosen_p_idx:
            pid = prod_ids[pi]
            cat = prod_cats[pi]
            unit_p = float(prod_prices[pi])
            qty = int(rng.choice([1, 2, 3], p=[0.84, 0.13, 0.03]))

            # Discount rate depends on festive season and category
            disc_roll = rng.random()
            if is_festive:
                disc_pct = float(rng.choice([0.05, 0.10, 0.15, 0.25, 0.35], p=[0.10, 0.25, 0.30, 0.25, 0.10]))
            elif disc_roll < 0.30:
                disc_pct = 0.0
            else:
                disc_pct = float(rng.choice([0.05, 0.10, 0.15, 0.20, 0.30], p=[0.30, 0.35, 0.20, 0.10, 0.05]))

            if cat in ("Electronics", "Appliances") and disc_pct > 0.20:
                disc_pct = 0.20  # Realistic cap on electronics discounting

            gross_line = qty * unit_p
            disc_amt = round(gross_line * disc_pct, 2)
            net_line = round(gross_line - disc_amt, 2)
            order_total += net_line

            iid = f"ITEM{item_counter:07d}"
            item_counter += 1
            item_rec = {
                "order_item_id": iid,
                "order_id": oid,
                "product_id": pid,
                "quantity": qty,
                "unit_price": unit_p,
                "discount": disc_amt,
                "_net": net_line,
                "_cat": cat,
                "_ret_rate": product_meta[pid]["return_rate"],
                "_disc_pct": disc_pct,
            }
            items_rows.append({k: v for k, v in item_rec.items() if not k.startswith("_")})
            order_line_items.append(item_rec)

        order_total = round(order_total, 2)

        # Determine Payment & Cancellation Dynamics
        # COD has notably higher cancellation rate (~22%) vs digital (~6.5%)
        tier, base_days, city_delay_prob = city_lookup[city]
        if pmethod == "COD":
            cancel_prob = 0.22 if tier == 3 else (0.19 if tier == 2 else 0.16)
        else:
            cancel_prob = 0.075 if tier == 3 else 0.06

        # Recent orders (< 7 days before 2025-12-31) can be Shipped or Processing
        if odate >= cutoff_recent and rng.random() < 0.45:
            order_status = "Processing" if odate >= date(2025, 12, 29) else "Shipped"
        elif rng.random() < cancel_prob:
            order_status = "Cancelled"
        else:
            order_status = "Delivered"  # May upgrade to 'Returned' if item returned

        # Payment records
        if pmethod == "COD":
            if order_status == "Cancelled":
                payments_rows.append({
                    "payment_id": f"PAY{pay_counter:07d}",
                    "order_id": oid,
                    "payment_method": pmethod,
                    "payment_status": "Failed",
                    "payment_amount": order_total,
                })
                pay_counter += 1
            elif order_status in ("Processing", "Shipped"):
                payments_rows.append({
                    "payment_id": f"PAY{pay_counter:07d}",
                    "order_id": oid,
                    "payment_method": pmethod,
                    "payment_status": "Pending",
                    "payment_amount": order_total,
                })
                pay_counter += 1
            else:
                payments_rows.append({
                    "payment_id": f"PAY{pay_counter:07d}",
                    "order_id": oid,
                    "payment_method": pmethod,
                    "payment_status": "Success",
                    "payment_amount": order_total,
                })
                pay_counter += 1
        else:
            # Digital payments: ~5% initial failure + retry
            if order_status == "Cancelled" and rng.random() < 0.35:
                # Failed checkout payment causing cancellation
                payments_rows.append({
                    "payment_id": f"PAY{pay_counter:07d}",
                    "order_id": oid,
                    "payment_method": pmethod,
                    "payment_status": "Failed",
                    "payment_amount": order_total,
                })
                pay_counter += 1
            else:
                if rng.random() < 0.055:
                    # First attempt failed, second attempt succeeded
                    payments_rows.append({
                        "payment_id": f"PAY{pay_counter:07d}",
                        "order_id": oid,
                        "payment_method": pmethod,
                        "payment_status": "Failed",
                        "payment_amount": order_total,
                    })
                    pay_counter += 1
                pstatus = "Refunded" if order_status == "Cancelled" else "Success"
                payments_rows.append({
                    "payment_id": f"PAY{pay_counter:07d}",
                    "order_id": oid,
                    "payment_method": pmethod,
                    "payment_status": pstatus,
                    "payment_amount": order_total,
                })
                pay_counter += 1

        # Delivery record
        est_days = base_days + (1 if is_festive else 0)
        est_date = odate + timedelta(days=est_days)

        # Monsoon (Jul-Aug) and Festive (Oct-Nov) raise delay probability
        eff_delay_prob = city_delay_prob
        if odate.month in (7, 8):
            eff_delay_prob += 0.07
        elif odate.month in (10, 11):
            eff_delay_prob += 0.09

        if order_status == "Cancelled":
            # ~35% cancelled after dispatch (RTO / doorstep refusal, especially COD)
            if rng.random() < (0.45 if pmethod == "COD" else 0.15):
                disp_date = odate + timedelta(days=1)
                del_status = "Failed Delivery"
            else:
                disp_date = None
                del_status = "Cancelled"
            act_date = None
        elif order_status == "Processing":
            disp_date = None
            act_date = None
            del_status = "In Transit"
        elif order_status == "Shipped":
            disp_date = odate + timedelta(days=1)
            act_date = None
            del_status = "In Transit"
        else:
            disp_date = odate + timedelta(days=int(rng.choice([0, 1, 2], p=[0.20, 0.65, 0.15])))
            if rng.random() < eff_delay_prob:
                delay_extra = int(rng.choice([1, 2, 3, 4], p=[0.40, 0.30, 0.20, 0.10]))
                act_date = est_date + timedelta(days=delay_extra)
                del_status = "Delayed"
            else:
                early_or_ontime = int(rng.choice([-1, 0], p=[0.35, 0.65]))
                act_date = max(disp_date, est_date + timedelta(days=early_or_ontime))
                del_status = "Delivered"

        deliveries_rows.append(
            {
                "delivery_id": f"DEL{del_counter:07d}",
                "order_id": oid,
                "dispatch_date": disp_date.isoformat() if disp_date else None,
                "estimated_delivery_date": est_date.isoformat(),
                "actual_delivery_date": act_date.isoformat() if act_date else None,
                "delivery_status": del_status,
            }
        )
        del_counter += 1

        # Returns (only for Delivered orders)
        any_returned = False
        if order_status == "Delivered" and act_date is not None:
            for item in order_line_items:
                r_prob = item["_ret_rate"]
                # Slightly higher return propensity on high discounts (>20%) and delayed deliveries
                if item["_disc_pct"] >= 0.25:
                    r_prob *= 1.25
                if del_status == "Delayed":
                    r_prob *= 1.20
                if rng.random() < r_prob:
                    any_returned = True
                    ret_delay = int(rng.integers(1, 11))
                    rdate = act_date + timedelta(days=ret_delay)
                    if item["_cat"] == "Fashion":
                        reason = rng.choice(
                            [
                                "Size / Fit Issue",
                                "Quality Not As Expected",
                                "Changed Mind",
                                "Wrong Item Delivered",
                                "Defective / Damaged",
                            ],
                            p=[0.52, 0.22, 0.12, 0.08, 0.06],
                        )
                    elif item["_cat"] in ("Electronics", "Appliances"):
                        reason = rng.choice(
                            [
                                "Defective / Damaged",
                                "Quality Not As Expected",
                                "Missing Parts / Accessories",
                                "Wrong Item Delivered",
                                "Changed Mind",
                            ],
                            p=[0.44, 0.24, 0.15, 0.10, 0.07],
                        )
                    else:
                        reason = rng.choice(
                            [
                                "Quality Not As Expected",
                                "Defective / Damaged",
                                "Wrong Item Delivered",
                                "Changed Mind",
                                "Missing Parts / Accessories",
                            ],
                            p=[0.35, 0.25, 0.18, 0.14, 0.08],
                        )

                    returns_rows.append(
                        {
                            "return_id": f"RET{ret_counter:07d}",
                            "order_item_id": item["order_item_id"],
                            "return_date": rdate.isoformat(),
                            "return_reason": reason,
                            "refund_amount": item["_net"],
                        }
                    )
                    ret_counter += 1

        final_status = "Returned" if any_returned else order_status
        orders_rows.append(
            {
                "order_id": oid,
                "customer_id": cid,
                "order_date": odate.isoformat(),
                "order_status": final_status,
                "payment_method": pmethod,
                "total_amount": order_total,
            }
        )

    return {
        "customers": customers_df,
        "products": products_df,
        "orders": pd.DataFrame(orders_rows),
        "order_items": pd.DataFrame(items_rows),
        "payments": pd.DataFrame(payments_rows),
        "deliveries": pd.DataFrame(deliveries_rows),
        "returns": pd.DataFrame(returns_rows),
    }


def inject_realistic_dirt(tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """
    Inject realistic data quality defects into copies of the tables so the
    cleaning pipeline demonstrates real-world ETL remediation without modifying
    core analytical distributions.
    """
    rng = np.random.default_rng(SEED + 99)
    dirty = {k: v.copy() for k, v in tables.items()}

    # 1. CUSTOMERS defects
    c = dirty["customers"].astype(object)
    n_c = len(c)
    # Missing age_group & city
    c.loc[rng.choice(n_c, size=140, replace=False), "age_group"] = np.nan
    c.loc[rng.choice(n_c, size=95, replace=False), "city"] = np.nan
    # City aliases / typos
    bengaluru_idx = c.index[c["city"] == "Bengaluru"].to_numpy()
    if len(bengaluru_idx) > 120:
        c.loc[rng.choice(bengaluru_idx, size=120, replace=False), "city"] = "Bangalore"
    mumbai_idx = c.index[c["city"] == "Mumbai"].to_numpy()
    if len(mumbai_idx) > 90:
        c.loc[rng.choice(mumbai_idx, size=90, replace=False), "city"] = "Bombay"
    delhi_idx = c.index[c["city"] == "Delhi"].to_numpy()
    if len(delhi_idx) > 70:
        c.loc[rng.choice(delhi_idx, size=70, replace=False), "city"] = "New Delhi"
    # Mixed registration_date formats
    date_mix_idx = rng.choice(n_c, size=450, replace=False)
    for idx in date_mix_idx[:225]:
        d = date.fromisoformat(str(c.at[idx, "registration_date"]))
        c.at[idx, "registration_date"] = d.strftime("%d/%m/%Y")
    for idx in date_mix_idx[225:]:
        d = date.fromisoformat(str(c.at[idx, "registration_date"]))
        c.at[idx, "registration_date"] = d.strftime("%d-%b-%Y")
    # Duplicate customer rows
    dup_c = c.sample(n=85, random_state=SEED)
    c = pd.concat([c, dup_c], ignore_index=True)
    dirty["customers"] = c

    # 2. PRODUCTS defects
    p = dirty["products"].astype(object)
    n_p = len(p)
    # Category casing/typos
    cat_typo_idx = rng.choice(n_p, size=36, replace=False)
    p.loc[cat_typo_idx[:12], "category"] = p.loc[cat_typo_idx[:12], "category"].str.lower()
    p.loc[cat_typo_idx[12:24], "category"] = p.loc[cat_typo_idx[12:24], "category"].str.upper()
    elec_idx = p.index[p["category"] == "Electronics"].to_numpy()
    if len(elec_idx) >= 6:
        p.loc[elec_idx[:6], "category"] = "Electrnics"
    # Currency formatting strings in selling_price
    price_str_idx = rng.choice(n_p, size=24, replace=False)
    for idx in price_str_idx:
        val = float(p.at[idx, "selling_price"])
        p.at[idx, "selling_price"] = f"₹{val:,.2f}"
    # Invalid negative/zero price row + cost >= selling row
    invalid_p = pd.DataFrame(
        [
            {
                "product_id": "PROD9991",
                "product_name": "Corrupted Test SKU Negative Price",
                "category": "Electronics",
                "subcategory": "Audio & Wearables",
                "brand": "Generic",
                "selling_price": -499.0,
                "cost_price": 300.0,
            },
            {
                "product_id": "PROD9992",
                "product_name": "Corrupted Test SKU Cost Exceeds Price",
                "category": "Fashion",
                "subcategory": "Footwear",
                "brand": "Generic",
                "selling_price": 999.0,
                "cost_price": 1299.0,
            },
        ]
    )
    p = pd.concat([p, invalid_p], ignore_index=True)
    dirty["products"] = p

    # 3. ORDERS defects
    o = dirty["orders"].astype(object)
    n_o = len(o)
    # Payment method inconsistencies
    upi_idx = o.index[o["payment_method"] == "UPI"].to_numpy()
    o.loc[rng.choice(upi_idx, size=180, replace=False), "payment_method"] = "upi"
    cod_idx = o.index[o["payment_method"] == "COD"].to_numpy()
    o.loc[rng.choice(cod_idx, size=160, replace=False), "payment_method"] = "Cash on Delivery"
    # Status casing
    del_idx = o.index[o["order_status"] == "Delivered"].to_numpy()
    o.loc[rng.choice(del_idx, size=150, replace=False), "order_status"] = "delivered"
    # Mixed order_date formats
    om_idx = rng.choice(n_o, size=600, replace=False)
    for idx in om_idx[:300]:
        d = date.fromisoformat(str(o.at[idx, "order_date"]))
        o.at[idx, "order_date"] = d.strftime("%d/%m/%Y")
    for idx in om_idx[300:]:
        d = date.fromisoformat(str(o.at[idx, "order_date"]))
        o.at[idx, "order_date"] = d.strftime("%Y/%m/%d")
    # Currency formatted total_amount
    amt_idx = rng.choice(n_o, size=220, replace=False)
    for idx in amt_idx:
        val = float(o.at[idx, "total_amount"])
        o.at[idx, "total_amount"] = f"Rs. {val:,.2f}"
    # Orphan customer_id & negative total_amount invalid records
    orphan_orders = pd.DataFrame(
        [
            {
                "order_id": "ORD999991",
                "customer_id": "CUST999999",
                "order_date": "2025-05-12",
                "order_status": "Delivered",
                "payment_method": "UPI",
                "total_amount": 1499.0,
            },
            {
                "order_id": "ORD999992",
                "customer_id": "CUST000010",
                "order_date": "2025-06-18",
                "order_status": "Delivered",
                "payment_method": "UPI",
                "total_amount": -250.0,
            },
        ]
    )
    # Duplicate orders
    dup_o = o.sample(n=150, random_state=SEED)
    o = pd.concat([o, dup_o, orphan_orders], ignore_index=True)
    dirty["orders"] = o

    # 4. ORDER ITEMS defects
    oi = dirty["order_items"].astype(object)
    # Missing discount values (should become 0.0)
    oi.loc[rng.choice(len(oi), size=320, replace=False), "discount"] = np.nan
    # Invalid quantities (0 or negative) + extreme outlier quantities (999) + orphan order/product
    bad_oi = pd.DataFrame(
        [
            {
                "order_item_id": "ITEM9999901",
                "order_id": "ORD000005",
                "product_id": "PROD0001",
                "quantity": -2,
                "unit_price": 1999.0,
                "discount": 0.0,
            },
            {
                "order_item_id": "ITEM9999902",
                "order_id": "ORD000008",
                "product_id": "PROD9999",
                "quantity": 1,
                "unit_price": 999.0,
                "discount": 0.0,
            },
            {
                "order_item_id": "ITEM9999903",
                "order_id": "ORD000012",
                "product_id": "PROD0010",
                "quantity": 999,
                "unit_price": 1499.0,
                "discount": 0.0,
            },
            {
                "order_item_id": "ITEM9999904",
                "order_id": "ORD000015",
                "product_id": "PROD0020",
                "quantity": 500,
                "unit_price": 2999.0,
                "discount": 0.0,
            },
        ]
    )
    dup_oi = oi.sample(n=210, random_state=SEED)
    oi = pd.concat([oi, dup_oi, bad_oi], ignore_index=True)
    dirty["order_items"] = oi

    # 5. PAYMENTS defects
    pay = dirty["payments"].astype(object)
    pay.loc[rng.choice(len(pay), size=110, replace=False), "payment_status"] = np.nan
    upi_p_idx = pay.index[pay["payment_method"] == "UPI"].to_numpy()
    pay.loc[rng.choice(upi_p_idx, size=140, replace=False), "payment_method"] = "upi"
    dup_pay = pay.sample(n=90, random_state=SEED)
    pay = pd.concat([pay, dup_pay], ignore_index=True)
    dirty["payments"] = pay

    # 6. DELIVERIES defects
    d_df = dirty["deliveries"].astype(object)
    # Invalid chronological delivery (actual < dispatch)
    bad_del_idx = rng.choice(len(d_df[d_df["actual_delivery_date"].notna()]), size=25, replace=False)
    valid_del_rows = d_df.index[d_df["actual_delivery_date"].notna()].to_numpy()[bad_del_idx]
    for idx in valid_del_rows:
        disp = date.fromisoformat(str(d_df.at[idx, "dispatch_date"]))
        d_df.at[idx, "actual_delivery_date"] = (disp - timedelta(days=2)).isoformat()
    dup_d = d_df.sample(n=60, random_state=SEED)
    d_df = pd.concat([d_df, dup_d], ignore_index=True)
    dirty["deliveries"] = d_df

    # 7. RETURNS defects
    r_df = dirty["returns"].astype(object)
    # Mixed return_date formats + impossible return_date < 2020 + orphan order_item_id
    rm_idx = rng.choice(len(r_df), size=150, replace=False)
    for idx in rm_idx:
        d = date.fromisoformat(str(r_df.at[idx, "return_date"]))
        r_df.at[idx, "return_date"] = d.strftime("%d/%m/%Y")
    bad_ret = pd.DataFrame(
        [
            {
                "return_id": "RET9999901",
                "order_item_id": "ITEM9999999",
                "return_date": "2025-07-01",
                "return_reason": "Defective / Damaged",
                "refund_amount": 1299.0,
            },
            {
                "return_id": "RET9999902",
                "order_item_id": str(r_df.at[0, "order_item_id"]),
                "return_date": "2020-01-01",
                "return_reason": "Changed Mind",
                "refund_amount": 500.0,
            },
        ]
    )
    dup_r = r_df.sample(n=45, random_state=SEED)
    r_df = pd.concat([r_df, dup_r, bad_ret], ignore_index=True)
    dirty["returns"] = r_df

    return dirty


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print("Generating relational Indian e-commerce dataset (65,000 orders)...")
    clean_tables = generate_clean_relational_data(
        n_customers=18000,
        n_products=600,
        n_orders=65000,
    )
    print("Injecting realistic raw data quality anomalies into data/raw/...")
    raw_tables = inject_realistic_dirt(clean_tables)

    summary = {}
    for name, df in raw_tables.items():
        out_path = RAW_DIR / f"{name}.csv"
        df.to_csv(out_path, index=False)
        summary[name] = int(len(df))
        print(f"  Saved {out_path.relative_to(BASE_DIR)} -> {len(df):,} rows, {df.shape[1]} cols")

    print("\nRaw generation complete:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
