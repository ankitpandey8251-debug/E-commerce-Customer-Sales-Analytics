"""
product_analysis.py
====================
Product and category performance analysis.

PRODUCT CLASSIFICATION LOGIC (documented)
------------------------------------------
Each product is scored on two axes -- total revenue and average profit
margin -- each split at the CATALOG MEDIAN (not category median, so the
classification reflects company-wide priority). This is a standard
BCG-style quadrant classification:

    Revenue >= median  AND  Margin >= median   -> "Star"
        Sells well AND is profitable -- protect and feature these.
    Revenue >= median  AND  Margin <  median   -> "High Revenue / Low Margin"
        Sells well but thin margins -- investigate discounting/cost, but
        don't discontinue (they drive volume).
    Revenue <  median  AND  Margin >= median   -> "High Margin / Low Volume"
        Profitable per unit but under-marketed/under-discovered -- good
        candidates for promotion to grow volume.
    Revenue <  median  AND  Margin <  median   -> "Underperformer"
        Neither sells well nor makes money -- candidates for delisting or
        repricing.

Products with fewer than MIN_UNITS_FOR_CLASSIFICATION units sold are
excluded from the quadrant classification (too little data to judge) but
are still included in the raw output with classification = "Insufficient Data".

CATEGORY GROWTH
----------------
Growth rate per category = change in revenue between the most recent full
calendar year in the data and the prior full calendar year. The final,
partial year is excluded from the growth calculation so a partial year
is never compared to a full year.

Run:
    python python/product_analysis.py
Output:
    data/processed/product_analysis.csv
    data/processed/category_analysis.csv
"""

import os
import numpy as np
import pandas as pd

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(PROJECT_ROOT, "data", "raw")
PROCESSED_DIR = os.path.join(PROJECT_ROOT, "data", "processed")
os.makedirs(PROCESSED_DIR, exist_ok=True)

MIN_UNITS_FOR_CLASSIFICATION = 20


def classify_product(revenue, margin, rev_median, margin_median, units):
    if units < MIN_UNITS_FOR_CLASSIFICATION:
        return "Insufficient Data"
    if revenue >= rev_median and margin >= margin_median:
        return "Star"
    if revenue >= rev_median and margin < margin_median:
        return "High Revenue / Low Margin"
    if revenue < rev_median and margin >= margin_median:
        return "High Margin / Low Volume"
    return "Underperformer"


def main():
    print("Loading data...")
    products = pd.read_csv(os.path.join(RAW_DIR, "products.csv"))
    orders = pd.read_csv(os.path.join(RAW_DIR, "orders.csv"), parse_dates=["order_date"])
    order_items = pd.read_csv(os.path.join(RAW_DIR, "order_items.csv"))
    returns = pd.read_csv(os.path.join(RAW_DIR, "returns.csv"))

    valid_orders = orders[orders["order_status"] != "Cancelled"]
    oi = order_items.merge(valid_orders[["order_id", "order_date"]], on="order_id", how="inner")
    oi = oi.merge(products[["product_id", "product_name", "category", "subcategory", "brand"]],
                  on="product_id", how="left")

    # ---- Product-level rollup ------------------------------------------
    prod_stats = oi.groupby(["product_id", "product_name", "category", "subcategory", "brand"]).agg(
        total_revenue=("revenue", "sum"),
        total_profit=("profit", "sum"),
        units_sold=("quantity", "sum"),
        orders=("order_id", "nunique"),
        avg_margin=("profit_margin", "mean"),
    ).reset_index()

    returns_by_product = returns.groupby("product_id").agg(
        units_returned=("return_quantity", "sum"),
        refund_amount=("refund_amount", "sum"),
    ).reset_index()

    prod_stats = prod_stats.merge(returns_by_product, on="product_id", how="left")
    prod_stats["units_returned"] = prod_stats["units_returned"].fillna(0)
    prod_stats["refund_amount"] = prod_stats["refund_amount"].fillna(0)
    prod_stats["return_rate_pct"] = (prod_stats["units_returned"] / prod_stats["units_sold"] * 100).round(2)
    prod_stats["avg_margin_pct"] = (prod_stats["avg_margin"] * 100).round(2)

    rev_median = prod_stats["total_revenue"].median()
    margin_median = prod_stats["avg_margin"].median()

    prod_stats["product_classification"] = prod_stats.apply(
        lambda row: classify_product(row["total_revenue"], row["avg_margin"], rev_median, margin_median, row["units_sold"]),
        axis=1,
    )

    prod_stats["revenue_rank"] = prod_stats["total_revenue"].rank(ascending=False, method="min").astype(int)
    prod_stats["profit_rank"] = prod_stats["total_profit"].rank(ascending=False, method="min").astype(int)

    prod_stats = prod_stats.sort_values("total_revenue", ascending=False)
    prod_stats = prod_stats.round(2)

    prod_out = os.path.join(PROCESSED_DIR, "product_analysis.csv")
    prod_stats.to_csv(prod_out, index=False)

    print("\n=== PRODUCT CLASSIFICATION SUMMARY ===")
    print(prod_stats["product_classification"].value_counts().to_string())

    print("\n=== TOP 10 PRODUCTS BY REVENUE ===")
    print(prod_stats.head(10)[["product_name", "category", "total_revenue", "total_profit", "avg_margin_pct"]].to_string(index=False))

    print("\n=== TOP 10 PRODUCTS BY RETURN RATE (min 20 units sold) ===")
    high_return = prod_stats[prod_stats["units_sold"] >= 20].sort_values("return_rate_pct", ascending=False).head(10)
    print(high_return[["product_name", "category", "units_sold", "return_rate_pct"]].to_string(index=False))

    # ---- Category-level rollup + YoY growth ------------------------------
    oi["year"] = oi["order_date"].dt.year
    max_year = oi["year"].max()
    is_partial_year = orders["order_date"].max().month < 12  # last year may be partial
    growth_years = (max_year - 1, max_year - 2) if is_partial_year else (max_year, max_year - 1)

    cat_stats = oi.groupby("category").agg(
        total_revenue=("revenue", "sum"),
        total_profit=("profit", "sum"),
        units_sold=("quantity", "sum"),
        orders=("order_id", "nunique"),
    ).reset_index()
    cat_stats["profit_margin_pct"] = (cat_stats["total_profit"] / cat_stats["total_revenue"] * 100).round(2)
    cat_stats["avg_order_value"] = (cat_stats["total_revenue"] / cat_stats["orders"]).round(2)

    cat_returns = returns.merge(products[["product_id", "category"]], on="product_id", how="left") \
                         .groupby("category")["return_quantity"].sum()
    cat_stats["units_returned"] = cat_stats["category"].map(cat_returns).fillna(0)
    cat_stats["return_rate_pct"] = (cat_stats["units_returned"] / cat_stats["units_sold"] * 100).round(2)

    yearly_cat = oi.groupby(["category", "year"])["revenue"].sum().unstack(fill_value=0)
    y_recent, y_prior = growth_years
    if y_recent in yearly_cat.columns and y_prior in yearly_cat.columns:
        growth = ((yearly_cat[y_recent] - yearly_cat[y_prior]) / yearly_cat[y_prior].replace(0, np.nan) * 100).round(2)
    else:
        growth = pd.Series(index=yearly_cat.index, dtype=float)
    cat_stats["yoy_growth_pct"] = cat_stats["category"].map(growth)
    cat_stats["growth_comparison_years"] = f"{y_recent} vs {y_prior}"

    cat_stats["revenue_rank"] = cat_stats["total_revenue"].rank(ascending=False, method="min").astype(int)
    cat_stats = cat_stats.sort_values("total_revenue", ascending=False).round(2)

    cat_out = os.path.join(PROCESSED_DIR, "category_analysis.csv")
    cat_stats.to_csv(cat_out, index=False)

    print(f"\n=== CATEGORY PERFORMANCE (YoY growth: {y_recent} vs {y_prior}) ===")
    print(cat_stats[["category", "total_revenue", "profit_margin_pct", "return_rate_pct", "yoy_growth_pct"]].to_string(index=False))

    print(f"\nProduct analysis written to: {prod_out}")
    print(f"Category analysis written to: {cat_out}")


if __name__ == "__main__":
    main()
