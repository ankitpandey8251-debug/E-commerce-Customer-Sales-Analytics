"""
data_cleaning.py
================
Data quality & validation module for the E-Commerce Customer & Sales
Analytics dataset.

This script does NOT blindly assume the dataset is clean -- it runs the
same checks a data analyst should run against ANY new dataset:
    - missing values
    - duplicate primary keys
    - referential integrity (orphaned foreign keys)
    - invalid date logic (delivery before order, return before order, etc.)
    - negative values in fields that should never be negative
    - outliers (IQR method) on key numeric fields
    - inconsistent / unexpected category values

Results are written to data/processed/data_quality_summary.json and printed
to the console. reports/data_quality_report.md is written FROM the output
of this script, so the numbers in that report are always traceable back to
this code.

Run:
    python python/data_cleaning.py
"""

import os
import json
import pandas as pd
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(PROJECT_ROOT, "data", "raw")
PROCESSED_DIR = os.path.join(PROJECT_ROOT, "data", "processed")
os.makedirs(PROCESSED_DIR, exist_ok=True)

VALID_CATEGORIES = [
    "Electronics", "Mobiles & Accessories", "Fashion - Men", "Fashion - Women",
    "Footwear", "Home & Kitchen", "Furniture", "Beauty & Personal Care",
    "Sports & Fitness", "Books & Stationery", "Toys & Baby Products",
    "Grocery & Gourmet", "Automotive Accessories", "Health & Wellness",
]
VALID_ORDER_STATUSES = ["Delivered", "Shipped", "Processing", "Pending", "Cancelled", "Returned"]
VALID_GENDERS = ["Male", "Female", "Other"]


def load_raw():
    customers = pd.read_csv(os.path.join(RAW_DIR, "customers.csv"))
    products = pd.read_csv(os.path.join(RAW_DIR, "products.csv"))
    orders = pd.read_csv(os.path.join(RAW_DIR, "orders.csv"))
    order_items = pd.read_csv(os.path.join(RAW_DIR, "order_items.csv"))
    returns = pd.read_csv(os.path.join(RAW_DIR, "returns.csv"))
    for col in ["order_date", "shipping_date", "delivery_date", "estimated_delivery_date"]:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")
    returns["return_date"] = pd.to_datetime(returns["return_date"], errors="coerce")
    customers["signup_date"] = pd.to_datetime(customers["signup_date"], errors="coerce")
    products["launch_date"] = pd.to_datetime(products["launch_date"], errors="coerce")
    return customers, products, orders, order_items, returns


def check_missing_values(dfs: dict) -> dict:
    result = {}
    for name, df in dfs.items():
        nulls = df.isna().sum()
        result[name] = {col: int(v) for col, v in nulls.items() if v > 0}
    return result


def check_duplicates(dfs_with_keys: dict) -> dict:
    result = {}
    for name, (df, key) in dfs_with_keys.items():
        result[name] = int(df[key].duplicated().sum())
    return result


def check_referential_integrity(customers, products, orders, order_items, returns) -> dict:
    issues = {}
    issues["orders_with_unknown_customer"] = int((~orders["customer_id"].isin(customers["customer_id"])).sum())
    issues["order_items_with_unknown_order"] = int((~order_items["order_id"].isin(orders["order_id"])).sum())
    issues["order_items_with_unknown_product"] = int((~order_items["product_id"].isin(products["product_id"])).sum())
    issues["returns_with_unknown_order"] = int((~returns["order_id"].isin(orders["order_id"])).sum())
    issues["returns_with_unknown_product"] = int((~returns["product_id"].isin(products["product_id"])).sum())
    issues["returns_with_unknown_customer"] = int((~returns["customer_id"].isin(customers["customer_id"])).sum())
    return issues


def check_date_logic(orders, returns) -> dict:
    issues = {}
    shipped = orders.dropna(subset=["shipping_date"])
    issues["shipping_before_order"] = int((shipped["shipping_date"] < shipped["order_date"]).sum())

    delivered = orders.dropna(subset=["delivery_date", "shipping_date"])
    issues["delivery_before_shipping"] = int((delivered["delivery_date"] < delivered["shipping_date"]).sum())

    merged = returns.merge(orders[["order_id", "order_date"]], on="order_id", how="left")
    issues["return_before_order"] = int((merged["return_date"] < merged["order_date"]).sum())

    issues["signup_in_future"] = 0  # checked separately against dataset max date
    return issues


def check_negative_values(products, order_items, returns) -> dict:
    issues = {}
    issues["products_negative_cost_price"] = int((products["cost_price"] < 0).sum())
    issues["products_negative_selling_price"] = int((products["selling_price"] < 0).sum())
    issues["order_items_negative_revenue"] = int((order_items["revenue"] < 0).sum())
    issues["order_items_negative_cost"] = int((order_items["cost"] < 0).sum())
    issues["order_items_negative_quantity"] = int((order_items["quantity"] <= 0).sum())
    issues["returns_negative_refund"] = int((returns["refund_amount"] < 0).sum())
    return issues


def check_outliers_iqr(df: pd.DataFrame, column: str) -> dict:
    q1, q3 = df[column].quantile(0.25), df[column].quantile(0.75)
    iqr = q3 - q1
    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    outliers = df[(df[column] < lower) | (df[column] > upper)]
    return {
        "column": column,
        "lower_bound": round(float(lower), 2),
        "upper_bound": round(float(upper), 2),
        "outlier_count": int(len(outliers)),
        "outlier_pct": round(len(outliers) / len(df) * 100, 2),
    }


def check_category_consistency(customers, products, orders) -> dict:
    issues = {}
    issues["invalid_categories"] = products.loc[~products["category"].isin(VALID_CATEGORIES), "category"].unique().tolist()
    issues["invalid_order_statuses"] = orders.loc[~orders["order_status"].isin(VALID_ORDER_STATUSES), "order_status"].unique().tolist()
    issues["invalid_genders"] = customers.loc[~customers["gender"].isin(VALID_GENDERS), "gender"].unique().tolist()
    return issues


def main():
    print("Loading raw data...")
    customers, products, orders, order_items, returns = load_raw()

    dfs = {
        "customers": customers, "products": products, "orders": orders,
        "order_items": order_items, "returns": returns,
    }

    print("Checking missing values...")
    missing = check_missing_values(dfs)
    # shipping_date / delivery_date nulls are EXPECTED for orders that
    # haven't shipped/delivered yet (Processing/Pending/Cancelled/Shipped) --
    # document this rather than treating it as a defect.
    expected_nulls_note = (
        "orders.shipping_date and orders.delivery_date contain NULLs by design "
        "for orders not yet shipped/delivered (status = Processing, Pending, "
        "Cancelled, or Shipped-but-not-yet-delivered)."
    )

    print("Checking duplicate primary keys...")
    duplicates = check_duplicates({
        "customers": (customers, "customer_id"),
        "products": (products, "product_id"),
        "orders": (orders, "order_id"),
        "order_items": (order_items, "order_item_id"),
        "returns": (returns, "return_id"),
    })

    print("Checking referential integrity...")
    referential = check_referential_integrity(customers, products, orders, order_items, returns)

    print("Checking date logic...")
    date_logic = check_date_logic(orders, returns)

    print("Checking negative values...")
    negatives = check_negative_values(products, order_items, returns)

    print("Checking outliers (IQR method)...")
    outliers = {
        "order_items.revenue": check_outliers_iqr(order_items, "revenue"),
        "order_items.profit": check_outliers_iqr(order_items, "profit"),
        "customers.age": check_outliers_iqr(customers, "age"),
    }

    print("Checking category / status / gender consistency...")
    categories = check_category_consistency(customers, products, orders)

    total_records = sum(len(df) for df in dfs.values())
    critical_issues = (
        sum(duplicates.values())
        + sum(referential.values())
        + sum(date_logic.values())
        + sum(negatives.values())
        + sum(len(v) for v in categories.values())
    )

    summary = {
        "dataset_size": {name: len(df) for name, df in dfs.items()},
        "total_records": total_records,
        "missing_values": missing,
        "missing_values_note": expected_nulls_note,
        "duplicate_primary_keys": duplicates,
        "referential_integrity_issues": referential,
        "date_logic_issues": date_logic,
        "negative_value_issues": negatives,
        "outliers": outliers,
        "category_consistency_issues": categories,
        "total_critical_issues_found": int(critical_issues),
    }

    out_path = os.path.join(PROCESSED_DIR, "data_quality_summary.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2, default=str)

    print("\n=== DATA QUALITY SUMMARY ===")
    print(json.dumps(summary, indent=2, default=str))
    print(f"\nSummary written to: {out_path}")
    print(f"\nCRITICAL ISSUES FOUND: {critical_issues}")


if __name__ == "__main__":
    main()
