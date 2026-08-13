# Power BI Dashboard — Build Guide

This folder documents everything needed to assemble the Power BI dashboard
in Power BI Desktop: the data model (`Data_Model.md`), the DAX measures
(`DAX_Measures.md`), and the page-by-page layout spec below.

**Why no `.pbix` file is included:** Power BI Desktop is Windows-only and
was not available in the environment this project was built in. Every input
this project's dashboard needs — the cleaned datasets, the star schema
spec, and every DAX measure — is provided so the `.pbix` can be assembled
directly by following this document. Once built, export screenshots of each
page to `screenshots/` (see the note at the bottom of this file).

## Setup steps

1. Open Power BI Desktop -> **Get Data -> Text/CSV**, import all five files
   in `data/raw/` and the two files in `data/processed/`.
2. In Power Query Editor, apply the merges described in `Data_Model.md` to
   build `FactOrderItems`, `FactOrders`, `FactReturns`, `DimCustomer`,
   `DimProduct`, `DimGeography`, `DimPayment`.
3. Create `DimDate` with the `CALENDAR()` formula in `Data_Model.md`, mark
   it as the official Date table.
4. Build the relationships exactly as listed in `Data_Model.md` (star
   schema, single-direction cross-filter).
5. Create a `_Measures` table and paste in every DAX measure from
   `DAX_Measures.md`.
6. Apply the visual theme described below, then build each page per the
   spec.

## Visual theme ("premium corporate")

- **Background:** white / very light gray (`#FAFAFA`) page background, white
  card backgrounds with a 1px `#E5E5E5` border and subtle shadow — avoid the
  default flat Power BI gray.
- **Primary accent:** deep blue `#2A78D6` for all primary KPIs and single-
  series charts.
- **Secondary accent:** orange `#EB6834`, used only for exactly two-series
  comparisons (e.g., New vs Repeat) or to flag a negative/problem value.
- **Typography:** Segoe UI (default), bold semibold titles, sentence case
  (not ALL CAPS) for chart titles.
- **KPI cards:** big number + small label beneath, NOT the default Power BI
  card style — use a "Card (new)" visual or a rectangle + text box card for
  a cleaner corporate look.
- **Charts:** no 3D, no pie charts with more than 4 slices, no dual-axis
  charts. Bar charts sorted descending by default. Gridlines light gray,
  data labels only on the top N items, never on every point.
- **Consistent color:** a category's color (e.g., "Electronics") should be
  the same across every page — set this once via a color-by-field rule so
  filtering never repaints the survivors a different color.

---

## Page 1 — Executive Overview

**KPI card row (top):** Total Revenue, Total Profit, Profit Margin %,
Total Orders, Total Customers, Average Order Value, Repeat Customer %,
Return Rate %.

**Charts:**
- Revenue trend (line, by month) — `Total Revenue` by `DimDate[YearMonth]`
- Profit trend (line, by month) — `Total Profit` by `DimDate[YearMonth]`
- Revenue by category (horizontal bar, sorted desc) — `Total Revenue` by
  `DimProduct[category]`
- Revenue by region (horizontal bar or map) — `Total Revenue` by
  `DimGeography[region]`
- Top 5 products (horizontal bar) — `Total Revenue` by `DimProduct[product_name]`,
  Top N filter = 5
- Customer segment distribution (horizontal bar) — customer count by
  `DimCustomer[rfm_segment]`

**Executive insight text box** (static text box, update with the real
numbers from `reports/eda_summary.json` once built):
> "Electronics and Mobiles & Accessories drive the largest share of revenue
> but carry below-average margins; Fashion and Beauty categories are the
> most profitable per rupee sold. The South region leads revenue while the
> North-East lags on both revenue and delivery speed. Footwear has a return
> rate roughly 4x the company average and is the single largest return-rate
> outlier in the catalog."

**Filters:** Date range slicer (top of page, applies to all visuals).

---

## Page 2 — Sales Performance

- Revenue trend (line, by month), Order trend (line, by month) — as small
  multiples or stacked vertically (never combined on one dual-axis chart)
- Units sold trend (line, by month)
- Average order value trend (line, by month)
- Category performance (table): category, revenue, profit, margin %,
  orders, AOV, return rate — from `data/processed/category_analysis.csv`
- Product performance (table, Top N filter): product, revenue, profit,
  margin %, units sold
- Region performance (bar): revenue and profit by region, side-by-side bars
- Monthly growth (bar or line): `Revenue Growth %` by month

**Filters:** Date range, Category, Region (slicers along the left rail).

---

## Page 3 — Customer Analytics

**KPI cards:** Total Customers, New Customer Count, Returning Customer
Count, Repeat Customer %, Average Customer Revenue.

**Charts:**
- RFM segment distribution (bar): customer count by `rfm_segment`
- Customer revenue distribution (histogram, via a binned calculated column
  on `DimCustomer[monetary]`)
- Customer acquisition trend (line): count of `Customer First Order Date`
  by month
- Customer frequency (bar): distribution of `DimCustomer[frequency]`
  bucketed (1, 2-3, 4-6, 7+)
- Customer monetary value (table): top 20 customers by `monetary`, with
  `rfm_segment` and `clv_historical_profit`

**Filters:** Region, Membership Tier, RFM Segment.

---

## Page 4 — Product Analytics

**Charts:**
- Top 10 products by revenue (bar)
- Bottom 10 products by revenue, min. 20 units sold (bar)
- Product classification distribution (bar): count by
  `product_classification` (Star / High Revenue-Low Margin / High Margin-
  Low Volume / Underperformer)
- Revenue vs. margin scatter (one dot per product, x = revenue, y = margin
  %, colored by `product_classification` using the fixed 4-category
  palette — this is the one chart on this page allowed a categorical legend
  since it needs to show the quadrant classification directly)
- Return rate by product (Top 15, bar)

**Filters:** Category, Subcategory, Brand.

---

## Page 5 — Profitability & Discount Analysis

**KPI cards:** Total Revenue, Total Cost, Total Profit, Profit Margin %,
Total Discount Amount.

**Charts:**
- Revenue, Cost, Profit by month (three single-series small multiples, not
  one combo chart)
- Discount band vs. average profit margin (bar, `0%`/`1-10%`/`11-20%`/
  `21-30%`/`31%+` on the x-axis) — the single most important chart on this
  page; color the negative-margin bar(s) with the orange "problem" accent
- Discount band vs. revenue (bar, same x-axis bands, for comparison directly
  below the margin chart so a viewer can see the volume/margin trade-off)
- Most profitable discount range: a callout text box referencing
  `reports/eda_summary.json -> discount_band_margins_pct`

**Filters:** Category, Date range.

---

## Page 6 — Returns & Operations

**KPI cards:** Return Rate %, Total Returned Units, Total Refund Amount,
Avg Delivery Days, Late Delivery %.

**Charts:**
- Return rate by category (bar, sorted desc)
- Returned units by month (line)
- Refund amount by return reason (bar, sorted desc)
- Products with highest returns (Top 10, bar, min. 20 units sold)
- Categories with highest returns (bar, sorted desc — same data as Page 1
  region insight, shown here at category grain)
- Delivery performance by region (bar): `Late Delivery %` by region — this
  is where the North-East's slower logistics becomes visible

**Filters:** Category, Region, Return Reason.

---

## Page 7 — Customer Segmentation (RFM-focused)

**KPI cards:** Champions count, Loyal Customers count, At Risk count, Lost
Customers count, New Customers count.

**Charts:**
- Revenue per segment (bar, sorted desc)
- Customers per segment (bar, sorted desc)
- Orders per segment (bar, sorted desc) — requires a `DISTINCTCOUNT` of
  `FactOrders[order_id]` sliced by `DimCustomer[rfm_segment]`
- Average order value per segment (bar)
- RFM scatter: Recency (x, reversed so "more recent" is right) vs. Frequency
  (y), bubble size = Monetary, colored by `rfm_segment` (max 8 segments
  shown at once — fold "No Purchase Yet" out of this specific chart since it
  has no R/F/M values by definition)
- High-value At-Risk callout (card): `[High-Value At-Risk Customers]`
  measure, styled as a "needs attention" callout using the status-red
  accent, not the primary blue

**Filters:** RFM Segment, Region, Membership Tier.

---

## Adding your screenshots

Once you've built the `.pbix` in Power BI Desktop, export each page as PNG
(File -> Export -> Export to PDF, then convert pages to PNG, or use
Page -> Right-click -> "Export image") and save them into `screenshots/` as:

```
screenshots/executive_dashboard.png
screenshots/sales_dashboard.png
screenshots/customer_dashboard.png
screenshots/product_dashboard.png
screenshots/profitability_dashboard.png
```

`screenshots/README.md` explains this in more detail and is the placeholder
until real screenshots are added.
