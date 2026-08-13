# DAX Measures

All measures below assume the star schema in `Data_Model.md`: `FactOrderItems`
(line-item grain), `FactOrders` (order grain), `FactReturns` (return grain),
and dimensions `DimCustomer`, `DimProduct`, `DimDate`, `DimGeography`,
`DimPayment`. Create a dedicated **_Measures** table in Power BI to hold all
of these (Modeling -> New Table -> `_Measures = {BLANK()}` then delete the
placeholder column) so they aren't scattered across fact tables.

Every revenue/profit measure excludes `Cancelled` orders, since a cancelled
order was never fulfilled — this is the same convention used throughout
`database/analysis_queries.sql` and the Python analysis.

---

## 1. Core Sales Measures

```DAX
Total Revenue =
CALCULATE (
    SUM ( FactOrderItems[revenue] ),
    FactOrderItems[order_status] <> "Cancelled"
)
```

```DAX
Total Cost =
CALCULATE (
    SUM ( FactOrderItems[cost] ),
    FactOrderItems[order_status] <> "Cancelled"
)
```

```DAX
Total Profit =
CALCULATE (
    SUM ( FactOrderItems[profit] ),
    FactOrderItems[order_status] <> "Cancelled"
)
```

```DAX
Profit Margin % =
DIVIDE ( [Total Profit], [Total Revenue], 0 )
```

```DAX
Total Units Sold =
CALCULATE (
    SUM ( FactOrderItems[quantity] ),
    FactOrderItems[order_status] <> "Cancelled"
)
```

```DAX
Total Orders =
CALCULATE (
    DISTINCTCOUNT ( FactOrders[order_id] ),
    FactOrders[order_status] <> "Cancelled"
)
```
> Uses `FactOrders`, not `FactOrderItems`, so a 3-line order is counted once.

```DAX
Total Customers =
DISTINCTCOUNT ( FactOrders[customer_id] )
```

```DAX
Average Order Value =
DIVIDE ( [Total Revenue], [Total Orders], 0 )
```

```DAX
Average Customer Revenue =
DIVIDE ( [Total Revenue], [Total Customers], 0 )
```

---

## 2. Returns Measures

```DAX
Total Returned Units =
SUM ( FactReturns[return_quantity] )
```

```DAX
Total Refund Amount =
SUM ( FactReturns[refund_amount] )
```

```DAX
Return Rate % =
DIVIDE ( [Total Returned Units], [Total Units Sold], 0 )
```

---

## 3. Customer Retention Measures

```DAX
Repeat Customer Count =
CALCULATE (
    DISTINCTCOUNT ( FactOrders[customer_id] ),
    FactOrders[order_status] <> "Cancelled",
    FILTER (
        VALUES ( FactOrders[customer_id] ),
        CALCULATE ( DISTINCTCOUNT ( FactOrders[order_id] ) ) >= 2
    )
)
```

```DAX
New Customer Count =
CALCULATE (
    DISTINCTCOUNT ( FactOrders[customer_id] ),
    DimCustomer[rfm_segment] = "New Customers"
)
```
> Simple slicer-friendly version. For a strict "first order occurred in the
> selected period" definition, use the month-level pattern below instead.

```DAX
Returning Customer Count =
[Total Customers] - [New Customer Count]
```

```DAX
Repeat Customer % =
DIVIDE ( [Repeat Customer Count], [Total Customers], 0 )
```

```DAX
Customer First Order Date =
CALCULATE (
    MIN ( FactOrders[order_date] ),
    ALLEXCEPT ( FactOrders, FactOrders[customer_id] ),
    FactOrders[order_status] <> "Cancelled"
)
```

```DAX
Is New Order (this month) =
VAR CustomerFirstOrder =
    CALCULATE (
        MIN ( FactOrders[order_date] ),
        ALLEXCEPT ( FactOrders, FactOrders[customer_id] ),
        FactOrders[order_status] <> "Cancelled"
    )
RETURN
    IF ( FactOrders[order_date] = CustomerFirstOrder, "New", "Repeat" )
```
> Add as a calculated column on `FactOrders` to power the "New vs Repeat
> Customer Orders by Month" chart (Page 3), mirroring
> `analysis_queries.sql` query 21 and `eda_analysis.py` chart 12.

---

## 4. Growth / Time-Intelligence Measures

> Requires `DimDate` marked as the official Date Table (see Data_Model.md).

```DAX
Previous Month Revenue =
CALCULATE ( [Total Revenue], DATEADD ( DimDate[Date], -1, MONTH ) )
```

```DAX
Previous Year Revenue =
CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( DimDate[Date] ) )
```

```DAX
Revenue Growth % =
DIVIDE ( [Total Revenue] - [Previous Month Revenue], [Previous Month Revenue], 0 )
```

```DAX
Profit Growth % =
DIVIDE ( [Total Profit] - [Previous Year Profit], [Previous Year Profit], 0 )
```

```DAX
Previous Year Profit =
CALCULATE ( [Total Profit], SAMEPERIODLASTYEAR ( DimDate[Date] ) )
```

```DAX
Running Total Revenue =
CALCULATE (
    [Total Revenue],
    FILTER (
        ALLSELECTED ( DimDate[Date] ),
        DimDate[Date] <= MAX ( DimDate[Date] )
    )
)
```

---

## 5. Delivery / Operations Measures

These use `USERELATIONSHIP` to activate one of `FactOrders`'s inactive date
relationships for the duration of the calculation (see Data_Model.md for why
only one date relationship per fact can be active at a time).

```DAX
Avg Delivery Days =
CALCULATE (
    AVERAGE ( FactOrders[delivery_days] ),
    FactOrders[order_status] IN { "Delivered", "Returned" }
)
```

```DAX
Late Delivery % =
DIVIDE (
    CALCULATE ( SUM ( FactOrders[is_late_delivery] ), FactOrders[order_status] IN { "Delivered", "Returned" } ),
    CALCULATE ( COUNTROWS ( FactOrders ), FactOrders[order_status] IN { "Delivered", "Returned" } ),
    0
)
```

```DAX
Cancellation Rate % =
DIVIDE (
    CALCULATE ( DISTINCTCOUNT ( FactOrders[order_id] ), FactOrders[order_status] = "Cancelled" ),
    DISTINCTCOUNT ( FactOrders[order_id] ),
    0
)
```

---

## 6. Discount Measures

```DAX
Total Discount Amount =
CALCULATE (
    SUM ( FactOrderItems[discount_amount] ),
    FactOrderItems[order_status] <> "Cancelled"
)
```

```DAX
Avg Discount % =
CALCULATE (
    AVERAGE ( FactOrderItems[discount_percent] ),
    FactOrderItems[order_status] <> "Cancelled"
)
```

```DAX
Avg Profit Margin (Discounted Items) =
CALCULATE (
    AVERAGE ( FactOrderItems[profit_margin] ),
    FactOrderItems[discount_percent] > 0,
    FactOrderItems[order_status] <> "Cancelled"
)
```

---

## 7. RFM / Segment Measures

```DAX
Champions Revenue =
CALCULATE ( [Total Revenue], DimCustomer[rfm_segment] = "Champions" )
```

```DAX
High-Value At-Risk Customers =
CALCULATE (
    DISTINCTCOUNT ( DimCustomer[customer_id] ),
    DimCustomer[is_high_value_at_risk] = TRUE
)
```

```DAX
Avg CLV (Historical Profit) =
AVERAGE ( DimCustomer[clv_historical_profit] )
```

> `rfm_segment`, `is_high_value_at_risk`, and `clv_historical_profit` all
> come from `data/processed/customer_segments.csv`, merged onto `DimCustomer`
> per Data_Model.md — no additional DAX is needed to compute RFM itself,
> since it is computed once in Python (`customer_segmentation.py`) and
> imported as customer attributes. This keeps the segmentation logic in one
> auditable place rather than duplicated in DAX.

---

## Quick reference: which measure answers which KPI card

| Dashboard KPI | Measure |
|---|---|
| Total Revenue | `[Total Revenue]` |
| Total Profit | `[Total Profit]` |
| Profit Margin % | `[Profit Margin %]` |
| Total Orders | `[Total Orders]` |
| Total Customers | `[Total Customers]` |
| Average Order Value | `[Average Order Value]` |
| Repeat Customer % | `[Repeat Customer %]` |
| Return Rate % | `[Return Rate %]` |
