"""
data_generation.py
===================
Generates a realistic, referentially-consistent SYNTHETIC e-commerce dataset
for the "E-Commerce Customer & Sales Analytics" portfolio project.

IMPORTANT: This script creates synthetic data for portfolio and analytical
demonstration purposes only. It does not represent any real company.

Tables produced (data/raw/):
    customers.csv
    products.csv
    orders.csv
    order_items.csv
    returns.csv

Design goals:
    - Multi-year date range so trends/seasonality/growth can be analyzed
    - Power-law customer purchase frequency (a minority of customers drive
      a majority of repeat orders -> realistic RFM / retention analysis)
    - Deliberate, DOCUMENTED anomalies so the analysis has something to find:
        * "Footwear" category has an unusually high return rate
        * The "North-East" region has weaker revenue + slower delivery
        * Heavy discounts (>30%) start eroding / reversing profit margin
        * A clear seasonal spike around Oct-Nov (festive sales) each year
        * Overall year-over-year growth trend
    - Fixed random seed -> fully reproducible

Run:
    python python/data_generation.py
"""

import os
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from faker import Faker

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SEED = 42
np.random.seed(SEED)
fake = Faker()
Faker.seed(SEED)

N_CUSTOMERS = 16000
N_PRODUCTS = 1200
TARGET_ORDERS = 56000

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(PROJECT_ROOT, "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

# Overall business timeline
BUSINESS_START = datetime(2022, 1, 1)
BUSINESS_END = datetime(2026, 7, 31)          # data cut-off (today = 2026-08-13)
SIGNUP_END = datetime(2026, 6, 1)             # last date a customer could sign up

# ---------------------------------------------------------------------------
# Reference / lookup data
# ---------------------------------------------------------------------------
# city -> (state, region)
CITY_LOOKUP = {
    "Delhi": ("Delhi", "North"),
    "Chandigarh": ("Punjab", "North"),
    "Jaipur": ("Rajasthan", "North"),
    "Jodhpur": ("Rajasthan", "North"),
    "Lucknow": ("Uttar Pradesh", "North"),
    "Kanpur": ("Uttar Pradesh", "North"),
    "Gurugram": ("Haryana", "North"),
    "Mumbai": ("Maharashtra", "West"),
    "Pune": ("Maharashtra", "West"),
    "Nagpur": ("Maharashtra", "West"),
    "Ahmedabad": ("Gujarat", "West"),
    "Surat": ("Gujarat", "West"),
    "Panaji": ("Goa", "West"),
    "Bengaluru": ("Karnataka", "South"),
    "Mysuru": ("Karnataka", "South"),
    "Chennai": ("Tamil Nadu", "South"),
    "Coimbatore": ("Tamil Nadu", "South"),
    "Hyderabad": ("Telangana", "South"),
    "Warangal": ("Telangana", "South"),
    "Kochi": ("Kerala", "South"),
    "Thiruvananthapuram": ("Kerala", "South"),
    "Visakhapatnam": ("Andhra Pradesh", "South"),
    "Kolkata": ("West Bengal", "East"),
    "Howrah": ("West Bengal", "East"),
    "Patna": ("Bihar", "East"),
    "Bhubaneswar": ("Odisha", "East"),
    "Bhopal": ("Madhya Pradesh", "Central"),
    "Indore": ("Madhya Pradesh", "Central"),
    "Raipur": ("Chhattisgarh", "Central"),
    "Guwahati": ("Assam", "North-East"),
    "Shillong": ("Meghalaya", "North-East"),
}
CITIES = list(CITY_LOOKUP.keys())
# Slightly fewer customers in the North-East (deliberate, documented weak region)
CITY_WEIGHTS = np.array(
    [0.5 if CITY_LOOKUP[c][1] == "North-East" else 1.0 for c in CITIES]
)
CITY_WEIGHTS = CITY_WEIGHTS / CITY_WEIGHTS.sum()

GENDERS = ["Male", "Female", "Other"]
GENDER_WEIGHTS = [0.48, 0.48, 0.04]

CUSTOMER_SEGMENTS = ["New", "Regular", "Premium", "VIP"]
CUSTOMER_SEGMENT_WEIGHTS = [0.30, 0.45, 0.18, 0.07]

# category -> (subcategories, brands, cost multiplier range, base price range)
CATEGORY_CONFIG = {
    "Electronics": {
        "subcategories": ["Laptops", "Cameras", "Audio", "Tablets", "Accessories"],
        "brands": ["Sonik", "Voltech", "Zenbyte", "Quantex", "Nimbus"],
        "price_range": (1500, 90000),
        "margin_range": (0.10, 0.25),
    },
    "Mobiles & Accessories": {
        "subcategories": ["Smartphones", "Phone Cases", "Chargers", "Power Banks"],
        "brands": ["Nexafone", "Pixio", "Chargix", "Voltech"],
        "price_range": (300, 75000),
        "margin_range": (0.08, 0.22),
    },
    "Fashion - Men": {
        "subcategories": ["Shirts", "Trousers", "Ethnic Wear", "Winter Wear"],
        "brands": ["Urban Thread", "Kohlwear", "StyleForge", "Rugged Co"],
        "price_range": (299, 4500),
        "margin_range": (0.25, 0.50),
    },
    "Fashion - Women": {
        "subcategories": ["Dresses", "Ethnic Wear", "Tops", "Winter Wear"],
        "brands": ["Urban Thread", "Aarohi", "StyleForge", "Meadow Lane"],
        "price_range": (299, 6000),
        "margin_range": (0.25, 0.50),
    },
    "Footwear": {
        "subcategories": ["Casual Shoes", "Sports Shoes", "Sandals", "Formal Shoes"],
        "brands": ["StrideOn", "Rugged Co", "Sprintix", "Comfeet"],
        "price_range": (399, 6500),
        "margin_range": (0.20, 0.40),
    },
    "Home & Kitchen": {
        "subcategories": ["Cookware", "Storage", "Decor", "Small Appliances"],
        "brands": ["HomeCraft", "Nimbus", "KitchenPro", "Everline"],
        "price_range": (199, 12000),
        "margin_range": (0.18, 0.35),
    },
    "Furniture": {
        "subcategories": ["Living Room", "Bedroom", "Office", "Storage Units"],
        "brands": ["Everline", "HomeCraft", "WoodCraft Studio"],
        "price_range": (1500, 45000),
        "margin_range": (0.15, 0.30),
    },
    "Beauty & Personal Care": {
        "subcategories": ["Skincare", "Haircare", "Makeup", "Fragrances"],
        "brands": ["Lumiere", "PureLeaf", "GlowLab", "Meadow Lane"],
        "price_range": (99, 3500),
        "margin_range": (0.30, 0.55),
    },
    "Sports & Fitness": {
        "subcategories": ["Gym Equipment", "Activewear", "Outdoor", "Yoga"],
        "brands": ["Sprintix", "Rugged Co", "PeakForm"],
        "price_range": (299, 15000),
        "margin_range": (0.18, 0.35),
    },
    "Books & Stationery": {
        "subcategories": ["Fiction", "Non-Fiction", "Office Supplies", "Kids Books"],
        "brands": ["PagePress", "InkWell", "Everline"],
        "price_range": (99, 1500),
        "margin_range": (0.20, 0.40),
    },
    "Toys & Baby Products": {
        "subcategories": ["Toys", "Baby Care", "Baby Gear"],
        "brands": ["LittleJoy", "Nimbus", "TinyTots"],
        "price_range": (199, 8000),
        "margin_range": (0.20, 0.38),
    },
    "Grocery & Gourmet": {
        "subcategories": ["Snacks", "Beverages", "Staples", "Organic"],
        "brands": ["PureLeaf", "FarmFresh", "GourmetHouse"],
        "price_range": (49, 2500),
        "margin_range": (0.10, 0.22),
    },
    "Automotive Accessories": {
        "subcategories": ["Car Care", "Bike Accessories", "Car Electronics"],
        "brands": ["Voltech", "Rugged Co", "AutoGear"],
        "price_range": (199, 9000),
        "margin_range": (0.18, 0.32),
    },
    "Health & Wellness": {
        "subcategories": ["Supplements", "Personal Care Devices", "Fitness Health"],
        "brands": ["PureLeaf", "GlowLab", "PeakForm"],
        "price_range": (149, 6000),
        "margin_range": (0.20, 0.40),
    },
}
CATEGORIES = list(CATEGORY_CONFIG.keys())

PAYMENT_METHODS = ["UPI", "Credit Card", "Debit Card", "Net Banking", "Cash on Delivery", "Wallet"]
PAYMENT_WEIGHTS = [0.34, 0.20, 0.16, 0.10, 0.12, 0.08]

ORDER_STATUSES = ["Delivered", "Shipped", "Processing", "Pending", "Cancelled", "Returned"]
ORDER_STATUS_WEIGHTS = [0.68, 0.07, 0.04, 0.03, 0.09, 0.09]

RETURN_REASONS = [
    "Defective / Damaged Product",
    "Not as Described",
    "Wrong Item Delivered",
    "Size / Fit Issue",
    "Changed Mind",
    "Late Delivery",
    "Better Price Found Elsewhere",
]


def seasonal_factor(dt: datetime) -> float:
    """
    Pure seasonality multiplier (no growth component):
      - a festive-season spike in Oct/Nov each year (Diwali / big sale season)
      - a year-end sale bump in December
      - a post-festive dip in Jan/Feb
    """
    if dt.month in (10, 11):
        return 1.65
    elif dt.month == 12:
        return 1.25
    elif dt.month in (1, 2):
        return 0.80
    return 1.0


def signup_month_weight(dt: datetime) -> float:
    """
    Demand weight used ONLY for spreading customer SIGNUP dates across the
    timeline: a mild, realistic year-over-year acquisition growth trend
    (the business signs up somewhat more customers each year) plus the same
    seasonal pattern (more people join around festive shopping season).
    This is intentionally gentle -- overall business growth in the dataset
    emerges mainly from the growing, cumulative customer base placing
    repeat orders over time, not from an artificial demand multiplier.
    """
    year_growth = 1.0 + 0.12 * (dt.year - BUSINESS_START.year)  # ~12%/yr acquisition growth
    return year_growth * seasonal_factor(dt)


def order_recency_weight(order_month_start, signup_ts) -> float:
    """
    Demand weight used for placing an individual customer's ORDERS across
    the eligible months after their signup date. Combines:
      - pure seasonality (festive spikes / post-festive dips)
      - an exponential recency decay (18-month half-life) so a customer's
        ordering activity naturally concentrates in the period soon after
        they join and fades the longer ago they signed up -- this is what
        creates realistic "At Risk" / "Hibernating" / "Lost" customers for
        the RFM segmentation instead of every customer ordering forever.
    """
    months_since_signup = (
        (order_month_start.year - signup_ts.year) * 12
        + (order_month_start.month - signup_ts.month)
    )
    if months_since_signup < 0:
        return 0.0
    decay = 0.5 ** (months_since_signup / 18.0)
    return seasonal_factor(order_month_start) * decay


def build_month_table(start: datetime, end: datetime) -> pd.DataFrame:
    months = pd.date_range(start, end, freq="MS")
    weights = np.array([signup_month_weight(m) for m in months])
    return pd.DataFrame({"month_start": months, "weight": weights})


MONTH_TABLE = build_month_table(BUSINESS_START, BUSINESS_END)


def random_date_in_month(month_start: pd.Timestamp) -> datetime:
    next_month = month_start + pd.offsets.MonthBegin(1)
    days_in_month = (next_month - month_start).days
    day_offset = np.random.randint(0, days_in_month)
    return (month_start + timedelta(days=int(day_offset))).to_pydatetime()


# ---------------------------------------------------------------------------
# 1. CUSTOMERS
# ---------------------------------------------------------------------------
def generate_customers(n: int) -> pd.DataFrame:
    print(f"Generating {n:,} customers...")
    customer_ids = [f"CUST{100000 + i}" for i in range(n)]

    genders = np.random.choice(GENDERS, size=n, p=GENDER_WEIGHTS)
    ages = np.random.randint(18, 70, size=n)

    city_idx = np.random.choice(len(CITIES), size=n, p=CITY_WEIGHTS)
    cities = [CITIES[i] for i in city_idx]
    states = [CITY_LOOKUP[c][0] for c in cities]
    regions = [CITY_LOOKUP[c][1] for c in cities]

    # signup dates spread across the business timeline, slightly weighted
    # toward more recent years as the customer base grows
    signup_month_idx = np.random.choice(
        len(MONTH_TABLE),
        size=n,
        p=MONTH_TABLE["weight"] / MONTH_TABLE["weight"].sum(),
    )
    signup_dates = []
    for idx in signup_month_idx:
        m = MONTH_TABLE.iloc[idx]["month_start"]
        if m > pd.Timestamp(SIGNUP_END):
            m = pd.Timestamp(SIGNUP_END).replace(day=1)
        signup_dates.append(random_date_in_month(m))

    first_names, last_names = [], []
    for g in genders:
        if g == "Male":
            first_names.append(fake.first_name_male())
        elif g == "Female":
            first_names.append(fake.first_name_female())
        else:
            first_names.append(fake.first_name())
        last_names.append(fake.last_name())

    segments = np.random.choice(CUSTOMER_SEGMENTS, size=n, p=CUSTOMER_SEGMENT_WEIGHTS)

    df = pd.DataFrame({
        "customer_id": customer_ids,
        "first_name": first_names,
        "last_name": last_names,
        "gender": genders,
        "age": ages,
        "city": cities,
        "state": states,
        "region": regions,
        "signup_date": [d.strftime("%Y-%m-%d") for d in signup_dates],
        "customer_segment": segments,
    })

    # attach a hidden purchase-propensity used later to drive order volume
    # (kept out of the public CSV -- it is only a generation aid)
    df.attrs["propensity"] = np.random.gamma(shape=1.6, scale=1.0, size=n)
    df.attrs["signup_datetime"] = signup_dates
    return df


# ---------------------------------------------------------------------------
# 2. PRODUCTS
# ---------------------------------------------------------------------------
def generate_products(n: int) -> pd.DataFrame:
    print(f"Generating {n:,} products...")
    product_ids = [f"PROD{10000 + i}" for i in range(n)]

    categories = np.random.choice(CATEGORIES, size=n)
    subcats, brands, cost_prices, selling_prices, launch_dates, suppliers = (
        [], [], [], [], [], []
    )

    suppliers_pool = [f"{fake.company()} Distributors" for _ in range(60)]

    for cat in categories:
        cfg = CATEGORY_CONFIG[cat]
        subcats.append(np.random.choice(cfg["subcategories"]))
        brands.append(np.random.choice(cfg["brands"]))

        low, high = cfg["price_range"]
        # log-uniform gives a realistic spread of low/mid/high priced items
        selling_price = round(float(np.exp(np.random.uniform(np.log(low), np.log(high)))), 2)
        margin = np.random.uniform(*cfg["margin_range"])
        cost_price = round(selling_price * (1 - margin), 2)

        selling_prices.append(selling_price)
        cost_prices.append(cost_price)
        suppliers.append(np.random.choice(suppliers_pool))

        launch_dt = BUSINESS_START - timedelta(days=int(np.random.uniform(0, 365)))
        if np.random.rand() < 0.4:
            # 40% of catalog launched *during* the business window (new arrivals)
            launch_month_idx = np.random.randint(0, len(MONTH_TABLE))
            launch_dt = random_date_in_month(MONTH_TABLE.iloc[launch_month_idx]["month_start"])
        launch_dates.append(launch_dt)

    product_names = []
    for cat, sub, brand in zip(categories, subcats, brands):
        product_names.append(f"{brand} {sub[:-1] if sub.endswith('s') else sub} {np.random.randint(100,999)}")

    df = pd.DataFrame({
        "product_id": product_ids,
        "product_name": product_names,
        "category": categories,
        "subcategory": subcats,
        "brand": brands,
        "cost_price": cost_prices,
        "selling_price": selling_prices,
        "supplier": suppliers,
        "launch_date": [d.strftime("%Y-%m-%d") for d in launch_dates],
    })
    return df


# ---------------------------------------------------------------------------
# 3. ORDERS
# ---------------------------------------------------------------------------
def generate_orders(customers: pd.DataFrame, target_orders: int) -> pd.DataFrame:
    print(f"Generating ~{target_orders:,} orders...")
    n_customers = len(customers)
    propensity = customers.attrs["propensity"]
    signup_dt = customers.attrs["signup_datetime"]

    scale = target_orders / propensity.sum()
    order_counts = np.random.poisson(propensity * scale)
    order_counts = np.maximum(order_counts, 0)

    customer_idx_per_order = np.repeat(np.arange(n_customers), order_counts)
    np.random.shuffle(customer_idx_per_order)
    n_orders = len(customer_idx_per_order)
    print(f"  -> exact order count: {n_orders:,}")

    order_ids = [f"ORD{1000000 + i}" for i in range(n_orders)]

    month_starts_ts = pd.to_datetime(MONTH_TABLE["month_start"].values)
    n_months = len(month_starts_ts)

    # Precompute the pure seasonal factor for every month once (recency decay
    # is customer-specific, computed on the fly below).
    seasonal = np.array([seasonal_factor(m.to_pydatetime()) for m in month_starts_ts])

    order_dates = []
    for cust_idx in customer_idx_per_order:
        su = pd.Timestamp(signup_dt[cust_idx])
        eligible_mask = month_starts_ts >= su.replace(day=1)
        eligible_idx = np.where(eligible_mask)[0]
        if len(eligible_idx) == 0:
            eligible_idx = np.array([n_months - 1])

        months_since = np.array([
            (month_starts_ts[i].year - su.year) * 12 + (month_starts_ts[i].month - su.month)
            for i in eligible_idx
        ])
        decay = 0.5 ** (months_since / 18.0)
        w = seasonal[eligible_idx] * decay
        w = w / w.sum()

        chosen_idx = np.random.choice(eligible_idx, p=w)
        m_start = month_starts_ts[chosen_idx]
        if m_start.month == su.month and m_start.year == su.year:
            # order must be on/after the signup day within signup month
            next_month = m_start + pd.offsets.MonthBegin(1)
            days_in_month = (next_month - m_start).days
            min_day = su.day - 1
            day_offset = np.random.randint(min_day, days_in_month) if min_day < days_in_month else min_day
            order_dates.append((m_start + timedelta(days=int(day_offset))).to_pydatetime())
        else:
            order_dates.append(random_date_in_month(m_start))

    order_dates = [min(d, BUSINESS_END) for d in order_dates]
    # NOTE: order_dates[i] corresponds 1:1 to customer_idx_per_order[i] --
    # do NOT sort or reshuffle either list independently after this point,
    # or the order_date <-> customer (and its signup_date) pairing breaks.

    statuses = np.random.choice(ORDER_STATUSES, size=n_orders, p=ORDER_STATUS_WEIGHTS)
    payments = np.random.choice(PAYMENT_METHODS, size=n_orders, p=PAYMENT_WEIGHTS)

    cust_cities = customers["city"].values
    cust_states = customers["state"].values
    cust_regions = customers["region"].values

    shipping_cities, shipping_states, shipping_regions = [], [], []
    shipping_dates, delivery_dates, estimated_delivery_dates = [], [], []

    for i, cust_idx in enumerate(customer_idx_per_order):
        # ~95% ship to the customer's own city; 5% ship to another address
        if np.random.rand() < 0.95:
            shipping_cities.append(cust_cities[cust_idx])
            shipping_states.append(cust_states[cust_idx])
            shipping_regions.append(cust_regions[cust_idx])
        else:
            alt_city = np.random.choice(CITIES)
            shipping_cities.append(alt_city)
            shipping_states.append(CITY_LOOKUP[alt_city][0])
            shipping_regions.append(CITY_LOOKUP[alt_city][1])

        order_dt = order_dates[i]
        est_days = np.random.randint(3, 8)
        estimated_delivery_dates.append(order_dt + timedelta(days=int(est_days)))

        status = statuses[i]
        # North-East region has slower logistics (documented anomaly)
        is_north_east = shipping_regions[-1] == "North-East"
        ship_delay = np.random.randint(0, 3)
        transit_days = np.random.randint(2, 9) + (3 if is_north_east else 0)

        if status in ("Delivered", "Returned"):
            ship_dt = order_dt + timedelta(days=int(ship_delay))
            deliver_dt = ship_dt + timedelta(days=int(transit_days))
            shipping_dates.append(ship_dt)
            delivery_dates.append(min(deliver_dt, BUSINESS_END + timedelta(days=10)))
        elif status == "Shipped":
            ship_dt = order_dt + timedelta(days=int(ship_delay))
            shipping_dates.append(ship_dt)
            delivery_dates.append(pd.NaT)
        else:  # Processing, Pending, Cancelled
            shipping_dates.append(pd.NaT)
            delivery_dates.append(pd.NaT)

    df = pd.DataFrame({
        "order_id": order_ids,
        "customer_id": customers["customer_id"].values[customer_idx_per_order],
        "order_date": [d.strftime("%Y-%m-%d") for d in order_dates],
        "order_status": statuses,
        "payment_method": payments,
        "shipping_city": shipping_cities,
        "shipping_state": shipping_states,
        "shipping_region": shipping_regions,
        "shipping_date": [d.strftime("%Y-%m-%d") if pd.notna(d) else "" for d in shipping_dates],
        "delivery_date": [d.strftime("%Y-%m-%d") if pd.notna(d) else "" for d in delivery_dates],
        "estimated_delivery_date": [d.strftime("%Y-%m-%d") for d in estimated_delivery_dates],
    })
    return df


# ---------------------------------------------------------------------------
# 4. ORDER ITEMS
# ---------------------------------------------------------------------------
def generate_order_items(orders: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    print("Generating order items...")
    n_orders = len(orders)
    items_per_order = np.random.choice([1, 2, 3, 4, 5], size=n_orders,
                                        p=[0.38, 0.30, 0.17, 0.10, 0.05])

    product_ids = products["product_id"].values
    product_categories = products["category"].values
    cost_prices = products["cost_price"].values
    selling_prices = products["selling_price"].values
    n_products = len(products)

    rows = []
    order_item_seq = 0
    order_ids = orders["order_id"].values
    order_dates = orders["order_date"].values

    for oi in range(n_orders):
        n_items = items_per_order[oi]
        chosen = np.random.choice(n_products, size=n_items, replace=False)
        for p_idx in chosen:
            order_item_seq += 1
            qty = np.random.choice([1, 1, 1, 2, 2, 3], 1)[0]
            unit_price = selling_prices[p_idx]

            # discount bands: 0%, 1-10%, 11-20%, 21-30%, 31%+
            band = np.random.choice(
                ["none", "low", "mid", "high", "very_high"],
                p=[0.35, 0.25, 0.20, 0.12, 0.08],
            )
            if band == "none":
                discount_pct = 0.0
            elif band == "low":
                discount_pct = round(np.random.uniform(1, 10), 1)
            elif band == "mid":
                discount_pct = round(np.random.uniform(11, 20), 1)
            elif band == "high":
                discount_pct = round(np.random.uniform(21, 30), 1)
            else:
                discount_pct = round(np.random.uniform(31, 50), 1)

            gross = round(unit_price * qty, 2)
            discount_amount = round(gross * discount_pct / 100, 2)
            revenue = round(gross - discount_amount, 2)
            cost = round(cost_prices[p_idx] * qty, 2)
            profit = round(revenue - cost, 2)
            profit_margin = round(profit / revenue, 4) if revenue > 0 else 0.0

            rows.append((
                f"OI{order_item_seq:07d}",
                order_ids[oi],
                product_ids[p_idx],
                int(qty),
                unit_price,
                discount_pct,
                discount_amount,
                revenue,
                cost,
                profit,
                profit_margin,
            ))

    df = pd.DataFrame(rows, columns=[
        "order_item_id", "order_id", "product_id", "quantity", "unit_price",
        "discount_percent", "discount_amount", "revenue", "cost", "profit",
        "profit_margin",
    ])
    return df


# ---------------------------------------------------------------------------
# 5. RETURNS
# ---------------------------------------------------------------------------
def generate_returns(orders: pd.DataFrame, order_items: pd.DataFrame,
                      products: pd.DataFrame) -> pd.DataFrame:
    print("Generating returns...")
    orders_idx = orders.set_index("order_id")
    product_cat = products.set_index("product_id")["category"]

    oi = order_items.merge(
        orders[["order_id", "order_status", "delivery_date", "customer_id"]],
        on="order_id", how="left",
    )
    oi["category"] = oi["product_id"].map(product_cat)

    return_rows = []
    return_seq = 0

    for row in oi.itertuples(index=False):
        if row.order_status == "Returned":
            eligible = True
            base_rate = 1.0  # whole order returned -> every line item returned
        elif row.order_status == "Delivered":
            eligible = True
            # Footwear has a deliberately high return rate anomaly
            base_rate = 0.18 if row.category == "Footwear" else 0.055
        else:
            eligible = False
            base_rate = 0.0

        if eligible and np.random.rand() < base_rate:
            return_seq += 1
            return_qty = row.quantity if (row.order_status == "Returned" or np.random.rand() < 0.7) \
                else max(1, row.quantity - 1)
            refund_amount = round(row.revenue * (return_qty / row.quantity), 2) if row.quantity else 0.0

            reason_weights = [0.20, 0.15, 0.10, 0.25, 0.15, 0.10, 0.05]
            if row.category == "Footwear":
                # size/fit dominates footwear returns
                reason_weights = [0.10, 0.10, 0.08, 0.55, 0.10, 0.05, 0.02]
            reason = np.random.choice(RETURN_REASONS, p=reason_weights)

            try:
                delivery_dt = pd.Timestamp(row.delivery_date)
                if pd.isna(delivery_dt):
                    continue
            except Exception:
                continue

            return_date = delivery_dt + timedelta(days=int(np.random.randint(1, 15)))

            return_rows.append((
                f"RET{100000 + return_seq}",
                row.order_id,
                row.product_id,
                row.customer_id,
                return_date.strftime("%Y-%m-%d"),
                reason,
                int(return_qty),
                refund_amount,
            ))

    df = pd.DataFrame(return_rows, columns=[
        "return_id", "order_id", "product_id", "customer_id", "return_date",
        "return_reason", "return_quantity", "refund_amount",
    ])
    return df


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def main():
    customers = generate_customers(N_CUSTOMERS)
    products = generate_products(N_PRODUCTS)
    orders = generate_orders(customers, TARGET_ORDERS)
    order_items = generate_order_items(orders, products)
    returns = generate_returns(orders, order_items, products)

    customers.to_csv(os.path.join(RAW_DIR, "customers.csv"), index=False)
    products.to_csv(os.path.join(RAW_DIR, "products.csv"), index=False)
    orders.to_csv(os.path.join(RAW_DIR, "orders.csv"), index=False)
    order_items.to_csv(os.path.join(RAW_DIR, "order_items.csv"), index=False)
    returns.to_csv(os.path.join(RAW_DIR, "returns.csv"), index=False)

    print("\n=== Generation Summary ===")
    print(f"customers:    {len(customers):,}")
    print(f"products:     {len(products):,}")
    print(f"orders:       {len(orders):,}")
    print(f"order_items:  {len(order_items):,}")
    print(f"returns:      {len(returns):,}  ({len(returns)/len(order_items):.2%} of line items)")
    print(f"\nFiles written to: {RAW_DIR}")


if __name__ == "__main__":
    main()
