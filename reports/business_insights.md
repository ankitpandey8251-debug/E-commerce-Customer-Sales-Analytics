# Business Insights Report
### E-Commerce Customer & Sales Analytics

> **Data disclaimer:** This project uses a realistic synthetic e-commerce
> dataset created for portfolio and analytical demonstration purposes. All
> figures below are calculated directly from that generated dataset (see
> `reports/eda_summary.json`, `data/processed/*.csv`, and
> `database/analysis_queries.sql` for the exact source of every number). This
> report does not represent any real company's actual performance.

---

## Executive Summary

Across the full 2022–2026 (partial) dataset, the business generated
**₹86.35 Cr in revenue** and **₹9.63 Cr in profit** (an **11.16% overall
profit margin**) from **51,413 valid orders** (56,436 orders placed in
total, of which 8.90% were cancelled) and **13,157 transacting customers**
out of 16,000 registered. The average order value is **₹16,796**.

The business is growing consistently year over year and shows a strong,
repeating **October–November festive-season spike** every year (see
`reports/figures/01_monthly_revenue_trend.png`), but growth is heavily
concentrated in a small number of high-value customers and a small number
of Electronics-heavy products, profit is being eroded by aggressive
discounting past the 20–30% mark, and one category (Footwear) and one
region (North-East) each have a distinct, fixable operational problem.

## Key Findings

1. **Revenue is concentrated, not broad-based.** Champions and Loyal
   Customers — only 30.6% of transacting customers — generate **59.4% of
   total revenue** (₹33.95 Cr + ₹17.32 Cr of ₹86.35 Cr). The business is
   more dependent on a core group of repeat buyers than the raw 78.57%
   repeat-customer rate suggests.
2. **The highest-revenue products are not the highest-profit products.**
   The #1 product by revenue, *Pixio Phone Case 770* (₹1.37 Cr), sits at
   only a 6.61% margin; two of the top-5 revenue products (*Nimbus Laptop
   549*, *Zenbyte Audio 455*) carry **negative average margin** (-1.86% and
   -2.16%) despite being top sellers.
3. **Discounting past ~20% actively destroys profit.** Average margin falls
   from 26.78% (no discount) to 1.65% at 21–30% discount and to **-24.03%**
   at 31%+ discount — see `reports/figures/11_discount_band_vs_margin.png`.
4. **Footwear has a return-rate problem, not a quality problem.** Its
   21.77% return rate (vs. a 13.18% company average) is dominated by
   "Size / Fit Issue" as the return reason, not defects — a sizing/fit
   problem, which is addressable through content and sizing tools rather
   than supplier quality control.
5. **The North-East region is underdeveloped on two fronts at once:** it
   has both the lowest revenue (₹3.18 Cr, the smallest of all six regions)
   and the worst delivery performance (89.72% of delivered orders arrived
   after the estimated delivery date, vs. 56–57% in every other region).
6. **746 customers are both high-value and at risk of churning** — they
   sit in the "At Risk" or "Cannot Lose Them" RFM segments while having
   generated top-quartile historical revenue. This is the single most
   valuable and time-sensitive retention opportunity in the dataset.

## Customer Insights

- **13,157 of 16,000 registered customers (82.2%) have transacted at least
  once**; 2,843 (17.8%) signed up but never completed a valid order.
- Of transacting customers, **78.57% are repeat customers** (2+ valid
  orders) — a healthy headline number, but the RFM segmentation shows this
  masks real variation in engagement: 1,848 customers are "Hibernating" and
  1,000 are already "Lost" (last purchase long ago, low historical
  frequency).
- The RFM segment revenue breakdown:

  | Segment | Customers | Revenue | Revenue Share |
  |---|---:|---:|---:|
  | Champions | 2,822 | ₹33.95 Cr | 39.32% |
  | Loyal Customers | 2,085 | ₹17.32 Cr | 20.06% |
  | Cannot Lose Them | 1,376 | ₹13.53 Cr | 15.67% |
  | Potential Loyalists | 1,400 | ₹5.73 Cr | 6.63% |
  | At Risk | 1,039 | ₹5.35 Cr | 6.19% |
  | Hibernating | 1,848 | ₹5.08 Cr | 5.88% |
  | Promising Customers | 994 | ₹2.61 Cr | 3.03% |
  | Lost Customers | 1,000 | ₹1.68 Cr | 1.94% |
  | New Customers | 593 | ₹1.10 Cr | 1.27% |
  | No Purchase Yet | 2,843 | ₹0 | 0.00% |

- **746 customers are flagged `is_high_value_at_risk`** (top-quartile
  historical spend, RFM segment = At Risk or Cannot Lose Them) — this group
  alone historically generated a meaningful share of the "Cannot Lose Them"
  segment's ₹13.53 Cr, at real risk of going fully dormant.
- Membership tiers (business-assigned, distinct from behavioral RFM
  segments): Regular 7,140, New 4,845, Premium 2,865, VIP 1,150 — note this
  is a *self-reported enrollment tier*, not a behavioral measure, which is
  exactly why the RFM segmentation is needed alongside it (a "New" tier
  customer can behaviorally be a Champion, and a "VIP" tier customer can be
  Hibernating).

## Product Insights

- **Electronics is both the #1 revenue category (₹34.24 Cr) and the #1
  profit category** in absolute terms, but its margin (7.50%) is
  well below the category average — its profit leadership comes from sheer
  volume, not efficiency.
- **Beauty & Personal Care (36.65%), Fashion - Men (29.43%), and Fashion -
  Women (29.26%)** have the highest profit margins in the catalog, but
  contribute a comparatively small share of total revenue (₹1.04 Cr, ₹1.64
  Cr, ₹2.05 Cr respectively) — these are the strongest "High Margin / Low
  Volume" candidates for promotion (see the product classification in
  `data/processed/product_analysis.csv`).
- Product classification breakdown (all 1,200 products, min. 20 units sold
  required for classification): **Star 242, High Revenue/Low Margin 358,
  High Margin/Low Volume 358, Underperformer 242.** The 358
  "High Revenue / Low Margin" products (concentrated in Electronics and
  Mobiles & Accessories) are the priority group for cost/discount review.
- The 10 highest-return-rate individual products (27–31% return rate, all
  with 100+ units sold) are almost entirely **Footwear** (casual shoes,
  formal shoes, sandals), confirming the category-level pattern is not
  driven by one outlier SKU.

## Profitability Insights

- Overall profit margin is **11.16%** — respectable, but concentrated in a
  narrow set of categories (see Product Insights).
- The clearest lever in the entire dataset is discounting discipline:
  margin by discount band moves from **26.78% (0% discount) -> 22.41%
  (1-10%) -> 13.46% (11-20%) -> 1.65% (21-30%) -> -24.03% (31%+)**. The
  31%+ discount band is, on average, **sold at a loss**.
- Because Electronics and Mobiles & Accessories carry both the highest
  revenue AND the heaviest average discounting (a natural pattern in
  competitive electronics retail), the categories driving the most revenue
  growth are also the ones most exposed to this margin erosion — discount
  governance should be targeted there first, not applied as a blanket
  policy.

## Regional Insights

| Region | Revenue | Profit | Orders | AOV | Late Delivery % |
|---|---:|---:|---:|---:|---:|
| South | ₹26.01 Cr | ₹2.94 Cr | 15,208 | ₹17,104 | 56.42% |
| North | ₹19.86 Cr | ₹2.19 Cr | 11,880 | ₹16,717 | 56.69% |
| West | ₹17.11 Cr | ₹1.92 Cr | 10,543 | ₹16,231 | 57.17% |
| East | ₹11.75 Cr | ₹1.33 Cr | 6,943 | ₹16,929 | 57.01% |
| Central | ₹8.44 Cr | ₹0.91 Cr | 5,029 | ₹16,774 | 56.24% |
| North-East | ₹3.18 Cr | ₹0.35 Cr | 1,810 | ₹17,559 | **89.72%** |

- **South is the strongest region** on every dimension (revenue, profit,
  order count) and has a customer base nearly 3x the size of North-East.
- **Late delivery is a company-wide issue** (56-57% of delivered orders
  arrive after the estimated delivery date in every region except
  North-East), suggesting the *estimated delivery date* shown to customers
  is systematically too optimistic — a promise-setting problem, not just a
  logistics problem.
- **North-East is a distinct, compounding problem**: smallest customer
  base, lowest revenue, AND the worst delivery performance (89.72% late).
  Slow, unreliable delivery in a region that is already small on volume
  makes it disproportionately hard to grow there without fixing logistics
  first.

## Return Insights

- Overall return rate is **13.18%** of units sold — inflated in part by the
  9% of orders with `order_status = 'Returned'` (a full-order return), on
  top of Delivered-order line-item returns.
- **Footwear (21.77%) is the standout category-level return-rate outlier**,
  roughly 1.65x the company average, driven overwhelmingly by "Size / Fit
  Issue" as the stated reason rather than product defects.
- At the individual-product level, the ten highest-return-rate SKUs (27-31%
  return rate) are dominated by Footwear subcategories (Casual Shoes,
  Formal Shoes, Sandals), confirming this is a category-wide sizing/fit
  problem rather than a handful of bad SKUs.
- "Size / Fit Issue" and "Late Delivery" being reported as return reasons at
  all (rather than only "Defective/Damaged") reinforces that a meaningful
  share of returns in this dataset are **preventable through better
  information (size guides) and better delivery-time accuracy**, not
  manufacturing quality control.

---

## Recommendations

A full, prioritized set of actionable recommendations is in
`reports/recommendations.md`. In summary, the four highest-leverage actions
suggested by this analysis are: (1) launch a targeted retention campaign for
the 746 high-value At-Risk / Cannot-Lose-Them customers before addressing
lower-value inactive customers; (2) cap or actively govern discounts above
20-25% on Electronics and Mobiles & Accessories specifically, where the
volume/margin trade-off is worst; (3) add a size/fit guide and size-specific
return-reason tracking to the Footwear category to address its return-rate
outlier at the root cause; and (4) treat North-East as a logistics-first
market — fix delivery reliability before investing further in customer
acquisition there.
