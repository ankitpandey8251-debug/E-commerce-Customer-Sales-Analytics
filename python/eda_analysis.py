"""
eda_analysis.py
================
Full exploratory data analysis for the E-Commerce Customer & Sales Analytics
dataset. Every chart produced here answers a specific business question
(see the section header comments) rather than being a generic plot.

Charts are written to reports/figures/ as PNGs.
Key summary numbers are written to reports/eda_summary.json so that
reports/business_insights.md can cite exact, reproducible figures.

Color usage follows a fixed, documented convention:
    - Ranking / magnitude bar charts: single sequential blue ramp
      (no rainbow-per-category coloring)
    - Exactly two-series comparisons: fixed categorical pair
      (blue = slot 1, orange = slot 2), always with a legend
    - Trend lines: blue

Run:
    python python/eda_analysis.py
"""

import os
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(PROJECT_ROOT, "data", "raw")
FIG_DIR = os.path.join(PROJECT_ROOT, "reports", "figures")
REPORTS_DIR = os.path.join(PROJECT_ROOT, "reports")
os.makedirs(FIG_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Style / palette (validated categorical + sequential palette)
# ---------------------------------------------------------------------------
BLUE = "#2a78d6"
ORANGE = "#eb6834"
GRID_GRAY = "#c3c2b7"
TEXT_DARK = "#0b0b0b"

sns.set_style("whitegrid", {"grid.color": "#e7e6e2", "axes.edgecolor": "#d8d7d2"})
plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelcolor": "#3a3a38",
    "text.color": TEXT_DARK,
})


def money_formatter(x, pos):
    if abs(x) >= 1e7:
        return f"₹{x/1e7:.1f}Cr"
    if abs(x) >= 1e5:
        return f"₹{x/1e5:.1f}L"
    if abs(x) >= 1e3:
        return f"₹{x/1e3:.0f}K"
    return f"₹{x:.0f}"


def savefig(fig, name):
    path = os.path.join(FIG_DIR, name)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  saved {name}")


def load_data():
    customers = pd.read_csv(os.path.join(RAW_DIR, "customers.csv"))
    products = pd.read_csv(os.path.join(RAW_DIR, "products.csv"))
    orders = pd.read_csv(os.path.join(RAW_DIR, "orders.csv"),
                         parse_dates=["order_date", "shipping_date", "delivery_date", "estimated_delivery_date"])
    order_items = pd.read_csv(os.path.join(RAW_DIR, "order_items.csv"))
    returns = pd.read_csv(os.path.join(RAW_DIR, "returns.csv"), parse_dates=["return_date"])
    return customers, products, orders, order_items, returns


def main():
    print("Loading data...")
    customers, products, orders, order_items, returns = load_data()

    valid_orders = orders[orders["order_status"] != "Cancelled"].copy()
    oi_valid = order_items.merge(valid_orders[["order_id", "order_date", "shipping_region", "customer_id"]],
                                  on="order_id", how="inner")
    oi_valid = oi_valid.merge(products[["product_id", "category", "product_name"]], on="product_id", how="left")

    summary = {}

    # -------------------------------------------------------------------
    # 1. Monthly revenue trend -- Q: Which months have the highest sales?
    # -------------------------------------------------------------------
    print("Chart 1/12: Monthly revenue trend")
    monthly = oi_valid.assign(month=oi_valid["order_date"].dt.to_period("M").dt.to_timestamp()) \
                       .groupby("month")["revenue"].sum().reset_index()
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(monthly["month"], monthly["revenue"], color=BLUE, linewidth=2.2, marker="o", markersize=3)
    ax.set_title("Monthly Revenue Trend (2022 - 2026)")
    ax.set_xlabel("Month")
    ax.set_ylabel("Revenue")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(money_formatter))
    savefig(fig, "01_monthly_revenue_trend.png")
    peak_month = monthly.loc[monthly["revenue"].idxmax()]
    summary["peak_revenue_month"] = str(peak_month["month"].date())
    summary["peak_revenue_month_value"] = round(float(peak_month["revenue"]), 2)

    # -------------------------------------------------------------------
    # 2. Monthly orders trend
    # -------------------------------------------------------------------
    print("Chart 2/12: Monthly orders trend")
    monthly_orders = valid_orders.assign(month=valid_orders["order_date"].dt.to_period("M").dt.to_timestamp()) \
                                 .groupby("month")["order_id"].nunique().reset_index()
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(monthly_orders["month"], monthly_orders["order_id"], color=BLUE, linewidth=2.2, marker="o", markersize=3)
    ax.set_title("Monthly Order Volume (2022 - 2026)")
    ax.set_xlabel("Month")
    ax.set_ylabel("Number of Orders")
    savefig(fig, "02_monthly_orders_trend.png")

    # -------------------------------------------------------------------
    # 3. Revenue by category -- Q: Which categories generate the most revenue?
    # -------------------------------------------------------------------
    print("Chart 3/12: Revenue by category")
    cat_rev = oi_valid.groupby("category")["revenue"].sum().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(cat_rev.index, cat_rev.values, color=BLUE)
    ax.set_title("Total Revenue by Category")
    ax.set_xlabel("Revenue")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(money_formatter))
    savefig(fig, "03_revenue_by_category.png")
    summary["top_category_by_revenue"] = cat_rev.idxmax()

    # -------------------------------------------------------------------
    # 4. Profit by category
    # -------------------------------------------------------------------
    print("Chart 4/12: Profit by category")
    cat_profit = oi_valid.groupby("category")["profit"].sum().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(cat_profit.index, cat_profit.values, color=BLUE)
    ax.set_title("Total Profit by Category")
    ax.set_xlabel("Profit")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(money_formatter))
    savefig(fig, "04_profit_by_category.png")
    summary["top_category_by_profit"] = cat_profit.idxmax()

    # -------------------------------------------------------------------
    # 5 & 6. Top 10 / Bottom 10 products by revenue
    # -------------------------------------------------------------------
    print("Chart 5/12: Top 10 products")
    prod_rev = oi_valid.groupby("product_name")["revenue"].sum().sort_values(ascending=False)
    top10 = prod_rev.head(10).sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(top10.index, top10.values, color=BLUE)
    ax.set_title("Top 10 Products by Revenue")
    ax.set_xlabel("Revenue")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(money_formatter))
    savefig(fig, "05_top10_products_revenue.png")

    print("Chart 6/12: Bottom 10 products")
    prod_rev_min_volume = oi_valid.groupby("product_name").agg(revenue=("revenue", "sum"), units=("quantity", "sum"))
    prod_rev_min_volume = prod_rev_min_volume[prod_rev_min_volume["units"] >= 5]  # exclude near-zero-volume noise
    bottom10 = prod_rev_min_volume["revenue"].sort_values(ascending=True).head(10).sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(bottom10.index[::-1], bottom10.values[::-1], color=ORANGE)
    ax.set_title("Bottom 10 Products by Revenue (min. 5 units sold)")
    ax.set_xlabel("Revenue")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(money_formatter))
    savefig(fig, "06_bottom10_products_revenue.png")

    # -------------------------------------------------------------------
    # 7. Regional sales -- Q: Which regions generate the most revenue?
    # -------------------------------------------------------------------
    print("Chart 7/12: Revenue by region")
    region_rev = oi_valid.groupby("shipping_region")["revenue"].sum().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(region_rev.index, region_rev.values, color=BLUE)
    ax.set_title("Total Revenue by Region")
    ax.set_xlabel("Revenue")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(money_formatter))
    savefig(fig, "07_revenue_by_region.png")
    summary["strongest_region"] = region_rev.idxmax()
    summary["weakest_region"] = region_rev.idxmin()

    # -------------------------------------------------------------------
    # 8. Customer distribution by segment (business-assigned tier)
    # -------------------------------------------------------------------
    print("Chart 8/12: Customer segment distribution")
    seg_counts = customers["customer_segment"].value_counts().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.barh(seg_counts.index, seg_counts.values, color=BLUE)
    ax.set_title("Customer Distribution by Membership Segment")
    ax.set_xlabel("Number of Customers")
    savefig(fig, "08_customer_segment_distribution.png")

    # -------------------------------------------------------------------
    # 9. Order value distribution -- Q: What is the average order value?
    # -------------------------------------------------------------------
    print("Chart 9/12: Order value distribution")
    order_value = oi_valid.groupby("order_id")["revenue"].sum()
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(order_value.clip(upper=order_value.quantile(0.99)), bins=50, color=BLUE, edgecolor="white")
    ax.axvline(order_value.mean(), color=ORANGE, linewidth=2, linestyle="--", label=f"Mean = {money_formatter(order_value.mean(), None)}")
    ax.set_title("Distribution of Order Value (99th percentile capped for readability)")
    ax.set_xlabel("Order Value")
    ax.set_ylabel("Number of Orders")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(money_formatter))
    ax.legend(frameon=False)
    savefig(fig, "09_order_value_distribution.png")
    summary["average_order_value"] = round(float(order_value.mean()), 2)
    summary["median_order_value"] = round(float(order_value.median()), 2)

    # -------------------------------------------------------------------
    # 10. Return rate by category -- Q: highest return-rate products/categories
    # -------------------------------------------------------------------
    print("Chart 10/12: Return rate by category")
    units_sold = oi_valid.groupby("category")["quantity"].sum()
    ret_with_cat = returns.merge(products[["product_id", "category"]], on="product_id", how="left")
    units_returned = ret_with_cat.groupby("category")["return_quantity"].sum()
    return_rate = (units_returned / units_sold * 100).fillna(0).sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(10, 7))
    colors = [ORANGE if cat == return_rate.idxmax() else BLUE for cat in return_rate.index]
    ax.barh(return_rate.index, return_rate.values, color=colors)
    ax.set_title("Return Rate (%) by Category")
    ax.set_xlabel("Return Rate (%)")
    savefig(fig, "10_return_rate_by_category.png")
    summary["highest_return_rate_category"] = return_rate.idxmax()
    summary["highest_return_rate_pct"] = round(float(return_rate.max()), 2)
    summary["overall_return_rate_pct"] = round(float(returns["return_quantity"].sum() / order_items["quantity"].sum() * 100), 2)

    # -------------------------------------------------------------------
    # 11. Discount vs profit margin -- Q: how do discounts affect profitability?
    # -------------------------------------------------------------------
    print("Chart 11/12: Discount band vs profit margin")
    bands = pd.cut(order_items["discount_percent"], [-0.1, 0, 10, 20, 30, 100],
                   labels=["0%", "1-10%", "11-20%", "21-30%", "31%+"])
    band_margin = order_items.assign(band=bands).groupby("band", observed=True)["profit_margin"].mean() * 100
    fig, ax = plt.subplots(figsize=(9, 5))
    colors = [BLUE if v >= 0 else ORANGE for v in band_margin.values]
    ax.bar(band_margin.index.astype(str), band_margin.values, color=colors)
    ax.axhline(0, color="#8a8a86", linewidth=1)
    ax.set_title("Average Profit Margin (%) by Discount Band")
    ax.set_xlabel("Discount Band")
    ax.set_ylabel("Average Profit Margin (%)")
    savefig(fig, "11_discount_band_vs_margin.png")
    summary["discount_band_margins_pct"] = {str(k): round(float(v), 2) for k, v in band_margin.items()}

    # -------------------------------------------------------------------
    # 12. New vs repeat customers by month
    # -------------------------------------------------------------------
    print("Chart 12/12: New vs repeat customers by month")
    first_order = valid_orders.groupby("customer_id")["order_date"].min().rename("first_order_date")
    vo = valid_orders.merge(first_order, on="customer_id", how="left")
    vo["customer_type"] = np.where(vo["order_date"] == vo["first_order_date"], "New", "Repeat")
    vo["month"] = vo["order_date"].dt.to_period("M").dt.to_timestamp()
    monthly_type = vo.groupby(["month", "customer_type"])["order_id"].nunique().unstack(fill_value=0)
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(monthly_type.index, monthly_type["New"], color=BLUE, linewidth=2, label="New customer orders")
    ax.plot(monthly_type.index, monthly_type["Repeat"], color=ORANGE, linewidth=2, label="Repeat customer orders")
    ax.set_title("New vs. Repeat Customer Orders by Month")
    ax.set_xlabel("Month")
    ax.set_ylabel("Number of Orders")
    ax.legend(frameon=False)
    savefig(fig, "12_new_vs_repeat_customers.png")

    total_customers_with_orders = valid_orders["customer_id"].nunique()
    order_counts = valid_orders.groupby("customer_id")["order_id"].nunique()
    repeat_customers = (order_counts >= 2).sum()
    summary["total_customers_with_orders"] = int(total_customers_with_orders)
    summary["repeat_customers"] = int(repeat_customers)
    summary["repeat_customer_rate_pct"] = round(float(repeat_customers / total_customers_with_orders * 100), 2)

    # -------------------------------------------------------------------
    # Overall KPI summary
    # -------------------------------------------------------------------
    summary["total_revenue"] = round(float(oi_valid["revenue"].sum()), 2)
    summary["total_profit"] = round(float(oi_valid["profit"].sum()), 2)
    summary["overall_profit_margin_pct"] = round(float(oi_valid["profit"].sum() / oi_valid["revenue"].sum() * 100), 2)
    summary["total_orders_valid"] = int(valid_orders["order_id"].nunique())
    summary["total_orders_all_statuses"] = int(orders["order_id"].nunique())
    summary["total_customers"] = int(customers["customer_id"].nunique())
    summary["total_products"] = int(products["product_id"].nunique())
    summary["cancellation_rate_pct"] = round(float((orders["order_status"] == "Cancelled").sum() / len(orders) * 100), 2)

    out_path = os.path.join(REPORTS_DIR, "eda_summary.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2, default=str)

    print("\n=== EDA SUMMARY ===")
    print(json.dumps(summary, indent=2, default=str))
    print(f"\nCharts written to: {FIG_DIR}")
    print(f"Summary written to: {out_path}")


if __name__ == "__main__":
    main()
