# Power BI Data Model — Star Schema

This document specifies the star schema to build in Power BI Desktop from the
CSVs in `data/raw/` and `data/processed/`. It is written so the model can be
assembled directly in Power Query without guesswork.

> This project ships the prepared datasets, the full data model spec, and all
> DAX measures needed to build the dashboard. A `.pbix` file itself is not
> included in the repository (Power BI Desktop is Windows-only and was not
> available in the environment this project was built in) — follow this
> document and `DAX_Measures.md` to assemble it in Power BI Desktop in
> 30–45 minutes.

## Design principle

**Two fact tables, no fact-to-fact relationships.** All foreign keys each
fact table needs are denormalized onto it directly in Power Query, so both
facts connect independently to the same set of shared dimensions. This keeps
every relationship a clean 1-to-many (star, not snowflake or many-to-many).

---

## Fact tables

### 1. FactOrderItems — the primary sales fact (grain: one row per product per order)

Source: `order_items.csv` LEFT JOIN `orders.csv` on `order_id` (Power Query:
**Merge Queries**, pull in the columns below, then remove the join key
duplicate columns).

| Column | Source | Type | Notes |
|---|---|---|---|
| order_item_id | order_items | Text | Primary key |
| order_id | order_items | Text | |
| product_id | order_items | Text | FK -> DimProduct |
| customer_id | orders (merged) | Text | FK -> DimCustomer |
| order_date | orders (merged) | Date | FK -> DimDate (active relationship) |
| order_status | orders (merged) | Text | Filter out 'Cancelled' in revenue measures |
| payment_method | orders (merged) | Text | FK -> DimPayment |
| shipping_city | orders (merged) | Text | FK -> DimGeography |
| quantity | order_items | Int64 | |
| unit_price | order_items | Decimal | |
| discount_percent | order_items | Decimal | |
| discount_amount | order_items | Decimal | |
| revenue | order_items | Decimal | Line-item revenue after discount |
| cost | order_items | Decimal | |
| profit | order_items | Decimal | |
| profit_margin | order_items | Decimal | 0–1 (multiply by 100 for %) |

### 2. FactOrders — the operations/delivery fact (grain: one row per order)

Source: `orders.csv` directly, plus two calculated columns.

| Column | Source | Type | Notes |
|---|---|---|---|
| order_id | orders | Text | Primary key |
| customer_id | orders | Text | FK -> DimCustomer |
| order_date | orders | Date | FK -> DimDate (active) |
| order_status | orders | Text | |
| payment_method | orders | Text | FK -> DimPayment |
| shipping_city | orders | Text | FK -> DimGeography |
| shipping_date | orders | Date | FK -> DimDate (**inactive** — see below) |
| delivery_date | orders | Date | FK -> DimDate (**inactive**) |
| estimated_delivery_date | orders | Date | FK -> DimDate (**inactive**) |
| delivery_days *(calc)* | `DATEDIFF(shipping_date, delivery_date, DAY)` | Int64 | Blank if not yet delivered |
| is_late_delivery *(calc)* | `IF(delivery_date > estimated_delivery_date, 1, 0)` | Int64 | Blank if not yet delivered |

Use this table (not FactOrderItems) for order-count, delivery-performance,
and order-status KPIs so a 3-item order is never counted as 3 orders.

### 3. FactReturns (grain: one row per returned line item)

Source: `returns.csv` directly.

| Column | Source | Type | Notes |
|---|---|---|---|
| return_id | returns | Text | Primary key |
| order_id | returns | Text | |
| product_id | returns | Text | FK -> DimProduct |
| customer_id | returns | Text | FK -> DimCustomer |
| return_date | returns | Date | FK -> DimDate (active) |
| return_reason | returns | Text | |
| return_quantity | returns | Int64 | |
| refund_amount | returns | Decimal | |

---

## Dimension tables

### DimCustomer (grain: one row per customer)

Source: `customers.csv` LEFT JOIN `data/processed/customer_segments.csv` on
`customer_id` (brings in RFM scores, segment, and CLV fields as customer
attributes — a customer has exactly one current segment, so this is a clean
1:1 merge, not a new grain).

Key columns: `customer_id` (PK), `first_name`, `last_name`, `gender`, `age`,
`city`, `state`, `region`, `signup_date`, `customer_segment` (membership
tier: New/Regular/Premium/VIP), `rfm_segment`, `r_score`, `f_score`,
`m_score`, `recency_days`, `frequency`, `monetary`, `clv_historical_profit`,
`clv_estimated_12m_revenue`, `is_high_value_at_risk`.

Add a calculated **Age Band** column (`18-25`, `26-35`, `36-45`, `46-55`,
`56+`) for cleaner slicers.

### DimProduct (grain: one row per product)

Source: `products.csv` LEFT JOIN `data/processed/product_analysis.csv` on
`product_id` (brings in `product_classification`, `return_rate_pct`,
`revenue_rank`, `profit_rank` as product attributes).

Key columns: `product_id` (PK), `product_name`, `category`, `subcategory`,
`brand`, `cost_price`, `selling_price`, `supplier`, `launch_date`,
`product_classification`.

### DimDate (grain: one row per calendar day)

Generate with DAX (`CALENDAR()`), spanning the full range covered by every
date column across both fact tables (2022-01-01 through the latest
`estimated_delivery_date`, generally a few days after the last order date):

```
DimDate =
ADDCOLUMNS (
    CALENDAR ( DATE(2022,1,1), DATE(2026,8,15) ),
    "Year", YEAR ( [Date] ),
    "MonthNumber", MONTH ( [Date] ),
    "MonthName", FORMAT ( [Date], "MMMM" ),
    "MonthShort", FORMAT ( [Date], "MMM" ),
    "Quarter", "Q" & FORMAT ( [Date], "Q" ),
    "YearMonth", FORMAT ( [Date], "YYYY-MM" ),
    "DayOfWeek", FORMAT ( [Date], "dddd" ),
    "IsWeekend", IF ( WEEKDAY ( [Date], 2 ) > 5, TRUE, FALSE )
)
```

Mark this table as the official **Date Table** (Table tools -> Mark as Date
Table -> pick `Date` column).

### DimGeography (grain: one row per city)

Source: distinct `shipping_city` / `shipping_state` / `shipping_region`
combinations from `orders.csv` (Power Query: Reference the Orders query,
keep only those 3 columns, Remove Duplicates).

Key columns: `city` (PK), `state`, `region`.

### DimPayment (grain: one row per payment method)

Source: distinct `payment_method` values from `orders.csv` (6 values: UPI,
Credit Card, Debit Card, Net Banking, Cash on Delivery, Wallet).

---

## Relationship diagram (textual)

```
DimDate[Date]  ─1───*  FactOrderItems[order_date]        (active)
DimDate[Date]  ─1───*  FactOrders[order_date]              (active)
DimDate[Date]  ─1───*  FactOrders[shipping_date]           (inactive)
DimDate[Date]  ─1───*  FactOrders[delivery_date]           (inactive)
DimDate[Date]  ─1───*  FactOrders[estimated_delivery_date] (inactive)
DimDate[Date]  ─1───*  FactReturns[return_date]            (active)

DimCustomer[customer_id]  ─1───*  FactOrderItems[customer_id]
DimCustomer[customer_id]  ─1───*  FactOrders[customer_id]
DimCustomer[customer_id]  ─1───*  FactReturns[customer_id]

DimProduct[product_id]    ─1───*  FactOrderItems[product_id]
DimProduct[product_id]    ─1───*  FactReturns[product_id]

DimGeography[city]        ─1───*  FactOrderItems[shipping_city]
DimGeography[city]        ─1───*  FactOrders[shipping_city]

DimPayment[payment_method]─1───*  FactOrderItems[payment_method]
DimPayment[payment_method]─1───*  FactOrders[payment_method]
```

All relationships are single-direction (dimension -> fact), cross-filter
direction **Single**, which is the recommended default for a star schema and
avoids ambiguous many-to-many filter paths.

For the three inactive `DimDate` relationships on `FactOrders`, use
`USERELATIONSHIP()` inside specific delivery-performance measures (see
`DAX_Measures.md`) rather than making them active, since only one active
relationship per date column is allowed and `order_date` is the one nearly
every visual should filter by default.

## Why two fact tables instead of one

A single combined fact at line-item grain cannot correctly answer
order-level questions (order count, average order value, delivery
performance, cancellation rate) without either double-counting multi-item
orders or requiring `DISTINCTCOUNT()` gymnastics in every measure. Splitting
into `FactOrderItems` (product/revenue grain) and `FactOrders` (order/status
grain) — both independently related to the same dimensions — keeps every
measure simple and correct by construction, and is a standard, recommended
Kimball "fact constellation" pattern, not a messy many-to-many model.
