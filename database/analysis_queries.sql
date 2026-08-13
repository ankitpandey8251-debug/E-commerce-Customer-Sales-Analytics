-- =============================================================================
-- E-Commerce Customer & Sales Analytics
-- analysis_queries.sql
--
-- Professional SQL analysis queries against database/ecommerce.db (SQLite).
-- Each query is commented with the business question it answers.
-- Covers: SELECT/WHERE/GROUP BY/HAVING/CASE, JOIN/LEFT JOIN, CTEs,
-- subqueries, window functions (RANK, ROW_NUMBER, LAG/LEAD), running totals,
-- month-over-month growth, customer/product ranking, category & regional
-- performance, repeat-customer analysis, CLV, return rate, AOV.
--
-- NOTE: "valid revenue" throughout excludes Cancelled orders, since a
-- cancelled order was never fulfilled. This is called out wherever relevant.
-- =============================================================================


-- -----------------------------------------------------------------------------
-- 1. Q: What is total revenue, profit, orders, customers, AOV, and margin?
--    (Executive KPI query)
-- -----------------------------------------------------------------------------
SELECT
    COUNT(DISTINCT o.order_id)                                   AS total_orders,
    COUNT(DISTINCT o.customer_id)                                AS total_customers,
    ROUND(SUM(oi.revenue), 2)                                    AS total_revenue,
    ROUND(SUM(oi.profit), 2)                                     AS total_profit,
    ROUND(SUM(oi.profit) * 100.0 / NULLIF(SUM(oi.revenue), 0), 2) AS profit_margin_pct,
    ROUND(SUM(oi.revenue) * 1.0 / COUNT(DISTINCT o.order_id), 2)  AS avg_order_value
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.order_status != 'Cancelled';


-- -----------------------------------------------------------------------------
-- 2. Q: Which products generate the highest revenue? Which generate the
--    highest profit? (Top 10 products by revenue, with profit and margin)
-- -----------------------------------------------------------------------------
SELECT
    p.product_id,
    p.product_name,
    p.category,
    ROUND(SUM(oi.revenue), 2)  AS total_revenue,
    ROUND(SUM(oi.profit), 2)   AS total_profit,
    ROUND(SUM(oi.profit) * 100.0 / NULLIF(SUM(oi.revenue), 0), 2) AS margin_pct,
    SUM(oi.quantity)           AS units_sold
FROM order_items oi
JOIN orders o   ON o.order_id = oi.order_id
JOIN products p ON p.product_id = oi.product_id
WHERE o.order_status != 'Cancelled'
GROUP BY p.product_id, p.product_name, p.category
ORDER BY total_revenue DESC
LIMIT 10;


-- -----------------------------------------------------------------------------
-- 3. Q: Which products generate the highest PROFIT (may differ from revenue
--    leaders because of discounting / cost structure)?
-- -----------------------------------------------------------------------------
SELECT
    p.product_id,
    p.product_name,
    p.category,
    ROUND(SUM(oi.profit), 2)  AS total_profit,
    ROUND(SUM(oi.revenue), 2) AS total_revenue
FROM order_items oi
JOIN orders o   ON o.order_id = oi.order_id
JOIN products p ON p.product_id = oi.product_id
WHERE o.order_status != 'Cancelled'
GROUP BY p.product_id, p.product_name, p.category
ORDER BY total_profit DESC
LIMIT 10;


-- -----------------------------------------------------------------------------
-- 4. Q: Which categories are growing or declining? (Year-over-year revenue
--    change per category using a CTE + LAG window function)
-- -----------------------------------------------------------------------------
WITH category_yearly AS (
    SELECT
        p.category,
        CAST(strftime('%Y', o.order_date) AS INTEGER) AS order_year,
        SUM(oi.revenue) AS yearly_revenue
    FROM order_items oi
    JOIN orders o   ON o.order_id = oi.order_id
    JOIN products p ON p.product_id = oi.product_id
    WHERE o.order_status != 'Cancelled'
    GROUP BY p.category, order_year
)
SELECT
    category,
    order_year,
    ROUND(yearly_revenue, 2) AS yearly_revenue,
    ROUND(LAG(yearly_revenue) OVER (PARTITION BY category ORDER BY order_year), 2) AS prev_year_revenue,
    ROUND(
        (yearly_revenue - LAG(yearly_revenue) OVER (PARTITION BY category ORDER BY order_year))
        * 100.0 / NULLIF(LAG(yearly_revenue) OVER (PARTITION BY category ORDER BY order_year), 0),
        2
    ) AS yoy_growth_pct
FROM category_yearly
ORDER BY category, order_year;


-- -----------------------------------------------------------------------------
-- 5. Q: Which customers generate the most revenue? (Top 20 customers, ranked
--    with RANK() so ties share a position)
-- -----------------------------------------------------------------------------
SELECT
    customer_id,
    customer_revenue,
    RANK() OVER (ORDER BY customer_revenue DESC) AS revenue_rank
FROM (
    SELECT
        o.customer_id,
        ROUND(SUM(oi.revenue), 2) AS customer_revenue
    FROM order_items oi
    JOIN orders o ON o.order_id = oi.order_id
    WHERE o.order_status != 'Cancelled'
    GROUP BY o.customer_id
) t
ORDER BY revenue_rank
LIMIT 20;


-- -----------------------------------------------------------------------------
-- 6. Q: What percentage of customers are repeat customers? (Customers with
--    2+ non-cancelled orders vs. one-time buyers)
-- -----------------------------------------------------------------------------
WITH customer_orders AS (
    SELECT customer_id, COUNT(DISTINCT order_id) AS order_count
    FROM orders
    WHERE order_status != 'Cancelled'
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS customers_with_orders,
    SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    SUM(CASE WHEN order_count = 1 THEN 1 ELSE 0 END) AS one_time_customers,
    ROUND(SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS repeat_customer_pct
FROM customer_orders;


-- -----------------------------------------------------------------------------
-- 7. Q: Which customer segments (business-assigned tier) are most valuable?
-- -----------------------------------------------------------------------------
SELECT
    c.customer_segment,
    COUNT(DISTINCT c.customer_id)                 AS customers,
    ROUND(SUM(oi.revenue), 2)                     AS total_revenue,
    ROUND(SUM(oi.revenue) / COUNT(DISTINCT c.customer_id), 2) AS avg_revenue_per_customer
FROM customers c
LEFT JOIN orders o      ON o.customer_id = c.customer_id AND o.order_status != 'Cancelled'
LEFT JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY c.customer_segment
ORDER BY total_revenue DESC;


-- -----------------------------------------------------------------------------
-- 8. Q: Which customers are at risk of becoming inactive? (No completed
--    order in the last 180 days but have purchased before -- a simple,
--    documented recency-based flag; see customer_segmentation.py for the
--    full RFM-based treatment)
-- -----------------------------------------------------------------------------
WITH last_order AS (
    SELECT customer_id, MAX(order_date) AS last_order_date, COUNT(*) AS order_count
    FROM orders
    WHERE order_status != 'Cancelled'
    GROUP BY customer_id
)
SELECT
    customer_id,
    last_order_date,
    order_count,
    CAST(julianday((SELECT MAX(order_date) FROM orders)) - julianday(last_order_date) AS INTEGER) AS days_since_last_order
FROM last_order
WHERE order_count >= 2
  AND julianday((SELECT MAX(order_date) FROM orders)) - julianday(last_order_date) > 180
ORDER BY days_since_last_order DESC
LIMIT 20;


-- -----------------------------------------------------------------------------
-- 9. Q: Which regions generate the most revenue? (Regional performance with
--    profit margin and return-rate context)
-- -----------------------------------------------------------------------------
SELECT
    o.shipping_region,
    COUNT(DISTINCT o.order_id)              AS orders,
    ROUND(SUM(oi.revenue), 2)               AS total_revenue,
    ROUND(SUM(oi.profit), 2)                AS total_profit,
    ROUND(SUM(oi.revenue) * 1.0 / COUNT(DISTINCT o.order_id), 2) AS avg_order_value
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.order_status != 'Cancelled'
GROUP BY o.shipping_region
ORDER BY total_revenue DESC;


-- -----------------------------------------------------------------------------
-- 10. Q: What is the average order value overall and by payment method?
-- -----------------------------------------------------------------------------
SELECT
    o.payment_method,
    COUNT(DISTINCT o.order_id) AS orders,
    ROUND(SUM(oi.revenue) * 1.0 / COUNT(DISTINCT o.order_id), 2) AS avg_order_value
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.order_status != 'Cancelled'
GROUP BY o.payment_method
ORDER BY avg_order_value DESC;


-- -----------------------------------------------------------------------------
-- 11. Q: Which products have the highest return rate? (return rate = returned
--    quantity / sold quantity, HAVING filters out low-volume noise)
-- -----------------------------------------------------------------------------
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(oi.quantity)                                  AS units_sold,
    COALESCE(SUM(r.return_quantity), 0)               AS units_returned,
    ROUND(COALESCE(SUM(r.return_quantity), 0) * 100.0 / SUM(oi.quantity), 2) AS return_rate_pct
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
LEFT JOIN returns r ON r.order_id = oi.order_id AND r.product_id = oi.product_id
GROUP BY p.product_id, p.product_name, p.category
HAVING SUM(oi.quantity) >= 30
ORDER BY return_rate_pct DESC
LIMIT 15;


-- -----------------------------------------------------------------------------
-- 12. Q: How do discounts affect profitability? (Discount bands vs revenue,
--    profit, and margin -- CASE expression builds the bands)
-- -----------------------------------------------------------------------------
SELECT
    CASE
        WHEN discount_percent = 0 THEN '0%'
        WHEN discount_percent BETWEEN 0.01 AND 10 THEN '1-10%'
        WHEN discount_percent BETWEEN 10.01 AND 20 THEN '11-20%'
        WHEN discount_percent BETWEEN 20.01 AND 30 THEN '21-30%'
        ELSE '31%+'
    END AS discount_band,
    COUNT(*)                    AS line_items,
    ROUND(SUM(revenue), 2)      AS total_revenue,
    ROUND(SUM(profit), 2)       AS total_profit,
    ROUND(AVG(profit_margin) * 100, 2) AS avg_profit_margin_pct
FROM order_items
GROUP BY discount_band
ORDER BY MIN(discount_percent);


-- -----------------------------------------------------------------------------
-- 13. Q: Which months have the highest sales? (Monthly revenue trend)
-- -----------------------------------------------------------------------------
SELECT
    strftime('%Y-%m', o.order_date) AS order_month,
    ROUND(SUM(oi.revenue), 2)       AS total_revenue,
    COUNT(DISTINCT o.order_id)      AS orders
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.order_status != 'Cancelled'
GROUP BY order_month
ORDER BY order_month;


-- -----------------------------------------------------------------------------
-- 14. Q: What is the running total of revenue over time, and the
--    month-over-month growth rate? (Window functions: SUM() OVER, LAG())
-- -----------------------------------------------------------------------------
WITH monthly AS (
    SELECT
        strftime('%Y-%m', o.order_date) AS order_month,
        SUM(oi.revenue) AS monthly_revenue
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.order_status != 'Cancelled'
    GROUP BY order_month
)
SELECT
    order_month,
    ROUND(monthly_revenue, 2) AS monthly_revenue,
    ROUND(SUM(monthly_revenue) OVER (ORDER BY order_month), 2) AS running_total_revenue,
    ROUND(
        (monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY order_month)) * 100.0
        / NULLIF(LAG(monthly_revenue) OVER (ORDER BY order_month), 0),
        2
    ) AS mom_growth_pct
FROM monthly
ORDER BY order_month;


-- -----------------------------------------------------------------------------
-- 15. Q: Which payment methods are most commonly used?
-- -----------------------------------------------------------------------------
SELECT
    payment_method,
    COUNT(*) AS order_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 2) AS pct_of_orders
FROM orders
GROUP BY payment_method
ORDER BY order_count DESC;


-- -----------------------------------------------------------------------------
-- 16. Q: Which products should management promote? (High margin AND high
--    revenue rank -- a subquery identifies the revenue leaders, then we
--    filter to the ones that are also above-average margin)
-- -----------------------------------------------------------------------------
SELECT *
FROM (
    SELECT
        p.product_id,
        p.product_name,
        p.category,
        ROUND(SUM(oi.revenue), 2) AS total_revenue,
        ROUND(AVG(oi.profit_margin) * 100, 2) AS avg_margin_pct
    FROM order_items oi
    JOIN orders o   ON o.order_id = oi.order_id
    JOIN products p ON p.product_id = oi.product_id
    WHERE o.order_status != 'Cancelled'
    GROUP BY p.product_id, p.product_name, p.category
) ranked
WHERE avg_margin_pct > (SELECT AVG(profit_margin) * 100 FROM order_items)
ORDER BY total_revenue DESC
LIMIT 15;


-- -----------------------------------------------------------------------------
-- 17. Q: Customer Lifetime Value building blocks -- revenue, profit, order
--    count, first/last order, tenure (days), and derived AOV per customer.
--    ROW_NUMBER() is used to rank each customer's orders chronologically,
--    which downstream Python code uses for frequency/recency calculations.
-- -----------------------------------------------------------------------------
SELECT
    o.customer_id,
    ROUND(SUM(oi.revenue), 2)                    AS total_revenue,
    ROUND(SUM(oi.profit), 2)                     AS total_profit,
    COUNT(DISTINCT o.order_id)                   AS total_orders,
    MIN(o.order_date)                            AS first_order_date,
    MAX(o.order_date)                            AS last_order_date,
    CAST(julianday(MAX(o.order_date)) - julianday(MIN(o.order_date)) AS INTEGER) AS customer_lifespan_days,
    ROUND(SUM(oi.revenue) * 1.0 / COUNT(DISTINCT o.order_id), 2) AS avg_order_value
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.order_status != 'Cancelled'
GROUP BY o.customer_id
ORDER BY total_revenue DESC
LIMIT 20;


-- -----------------------------------------------------------------------------
-- 18. Q: Rank each customer's individual orders chronologically and compute
--    the gap (in days) since their PREVIOUS order (window function LAG,
--    useful for purchase-cadence / churn analysis).
-- -----------------------------------------------------------------------------
SELECT
    customer_id,
    order_id,
    order_date,
    ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date) AS order_sequence,
    LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date) AS previous_order_date,
    CAST(julianday(order_date) - julianday(LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date)) AS INTEGER) AS days_since_previous_order
FROM orders
WHERE order_status != 'Cancelled'
ORDER BY customer_id, order_sequence
LIMIT 50;


-- -----------------------------------------------------------------------------
-- 19. Q: What is the overall and per-category return rate?
-- -----------------------------------------------------------------------------
SELECT
    p.category,
    SUM(oi.quantity)                                    AS units_sold,
    COALESCE(SUM(r.return_quantity), 0)                 AS units_returned,
    ROUND(COALESCE(SUM(r.return_quantity), 0) * 100.0 / SUM(oi.quantity), 2) AS return_rate_pct,
    ROUND(COALESCE(SUM(r.refund_amount), 0), 2)         AS total_refund_amount
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
LEFT JOIN returns r ON r.order_id = oi.order_id AND r.product_id = oi.product_id
GROUP BY p.category
ORDER BY return_rate_pct DESC;


-- -----------------------------------------------------------------------------
-- 20. Q: Category performance scorecard -- revenue, profit, margin, orders,
--    units, AOV, and return rate side by side, ranked by revenue.
-- -----------------------------------------------------------------------------
WITH cat_sales AS (
    SELECT
        p.category,
        COUNT(DISTINCT o.order_id)                    AS orders,
        SUM(oi.quantity)                              AS units_sold,
        SUM(oi.revenue)                               AS total_revenue,
        SUM(oi.profit)                                AS total_profit
    FROM order_items oi
    JOIN orders o   ON o.order_id = oi.order_id
    JOIN products p ON p.product_id = oi.product_id
    WHERE o.order_status != 'Cancelled'
    GROUP BY p.category
),
cat_returns AS (
    SELECT p.category, SUM(r.return_quantity) AS units_returned
    FROM returns r
    JOIN products p ON p.product_id = r.product_id
    GROUP BY p.category
)
SELECT
    cs.category,
    cs.orders,
    cs.units_sold,
    ROUND(cs.total_revenue, 2) AS total_revenue,
    ROUND(cs.total_profit, 2) AS total_profit,
    ROUND(cs.total_profit * 100.0 / NULLIF(cs.total_revenue, 0), 2) AS profit_margin_pct,
    ROUND(cs.total_revenue / cs.orders, 2) AS avg_order_value,
    ROUND(COALESCE(cr.units_returned, 0) * 100.0 / cs.units_sold, 2) AS return_rate_pct,
    RANK() OVER (ORDER BY cs.total_revenue DESC) AS revenue_rank
FROM cat_sales cs
LEFT JOIN cat_returns cr ON cr.category = cs.category
ORDER BY total_revenue DESC;


-- -----------------------------------------------------------------------------
-- 21. Q: New vs. repeat customers by month (acquisition + retention view).
--    A customer's FIRST order month is their acquisition month; any order
--    in a later month counts as a "repeat" order.
-- -----------------------------------------------------------------------------
WITH first_order AS (
    SELECT customer_id, MIN(order_date) AS first_order_date
    FROM orders
    WHERE order_status != 'Cancelled'
    GROUP BY customer_id
),
order_flagged AS (
    SELECT
        o.order_id,
        o.customer_id,
        strftime('%Y-%m', o.order_date) AS order_month,
        CASE WHEN o.order_date = fo.first_order_date THEN 'New' ELSE 'Repeat' END AS customer_type
    FROM orders o
    JOIN first_order fo ON fo.customer_id = o.customer_id
    WHERE o.order_status != 'Cancelled'
)
SELECT
    order_month,
    SUM(CASE WHEN customer_type = 'New' THEN 1 ELSE 0 END)    AS new_customer_orders,
    SUM(CASE WHEN customer_type = 'Repeat' THEN 1 ELSE 0 END) AS repeat_customer_orders
FROM order_flagged
GROUP BY order_month
ORDER BY order_month;


-- -----------------------------------------------------------------------------
-- 22. Q: Delivery performance -- what share of delivered orders arrived
--    later than the estimated delivery date, overall and by region?
-- -----------------------------------------------------------------------------
SELECT
    shipping_region,
    COUNT(*) AS delivered_orders,
    SUM(CASE WHEN delivery_date > estimated_delivery_date THEN 1 ELSE 0 END) AS late_deliveries,
    ROUND(SUM(CASE WHEN delivery_date > estimated_delivery_date THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS late_delivery_pct
FROM orders
WHERE order_status IN ('Delivered', 'Returned')
  AND delivery_date IS NOT NULL
GROUP BY shipping_region
ORDER BY late_delivery_pct DESC;


-- -----------------------------------------------------------------------------
-- 23. Q: Top return reasons overall (volume and refund exposure)
-- -----------------------------------------------------------------------------
SELECT
    return_reason,
    COUNT(*)                        AS return_count,
    SUM(return_quantity)            AS units_returned,
    ROUND(SUM(refund_amount), 2)    AS total_refund_amount
FROM returns
GROUP BY return_reason
ORDER BY total_refund_amount DESC;
