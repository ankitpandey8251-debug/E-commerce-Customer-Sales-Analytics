# Recommendations
### E-Commerce Customer & Sales Analytics

Every recommendation below is derived directly from a specific, cited
finding in `reports/business_insights.md` — none are generic best-practice
statements. Each includes the finding it responds to, the recommended
action, and how to measure whether it worked.

---

## 1. Prioritize the 746 high-value At-Risk / Cannot-Lose-Them customers for retention, ahead of lower-value inactive customers

**Finding:** 746 customers are flagged `is_high_value_at_risk` in
`data/processed/customer_segments.csv` — they sit in the top quartile of
historical spend (`monetary`) while their RFM segment is "At Risk" or
"Cannot Lose Them" (declining recency and/or frequency). The "Cannot Lose
Them" segment alone has already generated ₹13.53 Cr in historical revenue
across only 1,376 customers — an average of ~₹9.8 lakh per customer,
roughly 4x the overall average customer revenue.

**Recommendation:** Build a retention campaign (personalized win-back
offer, dedicated outreach, or a loyalty-tier upgrade) targeted specifically
at the 746 flagged customers, sequenced ahead of the much larger
"Hibernating" (1,848 customers) and "Lost Customers" (1,000 customers)
segments. A high-value At-Risk customer reactivated is worth an order of
magnitude more than a low-value Lost customer reactivated, and this segment
still has recent-enough activity (r_score 1-2, f_score >= 3) that a
win-back offer is more likely to land than for the fully Lost segment.

**How to measure success:** Re-run `customer_segmentation.py` after the
campaign period and track how many of the 746 flagged `customer_id`s moved
from At Risk/Cannot Lose Them into Champions/Loyal Customers, plus their
`clv_estimated_12m_revenue` before vs. after.

---

## 2. Cap or actively govern discounts above ~20% specifically on Electronics and Mobiles & Accessories

**Finding:** Average profit margin collapses as discount depth increases —
26.78% at 0% discount, 22.41% at 1-10%, 13.46% at 11-20%, just 1.65% at
21-30%, and **-24.03% (a loss) at 31%+** (`reports/eda_summary.json ->
discount_band_margins_pct`). Electronics is simultaneously the #1 revenue
category (₹34.24 Cr) and carries a below-average 7.50% margin, meaning it
is the category most exposed to this discount-driven margin erosion at
scale — a 1-point margin change here moves far more absolute profit than
the same change in a smaller category.

**Recommendation:** Introduce a discount governance rule requiring
approval (or an automated floor) for any Electronics or Mobiles &
Accessories line item discounted beyond 20%, rather than a blanket
company-wide discount cap. Categories with structurally higher margin
(Beauty & Personal Care at 36.65%, Fashion at ~29%) have more room to
absorb deep discounts and do not need the same governance.

**How to measure success:** Track `Profit Margin %` (see
`powerbi/DAX_Measures.md`) filtered to Electronics and Mobiles &
Accessories, segmented by discount band, month over month after the policy
takes effect — the 21-30% and 31%+ bands should show margin recovering
toward positive territory.

---

## 3. Address Footwear's 21.77% return rate at the root cause: sizing/fit, not product quality

**Finding:** Footwear's return rate (21.77%) is roughly 1.65x the company
average (13.18%), and the ten highest-return-rate individual products in
the entire 1,200-SKU catalog (27-31% return rate each) are almost
exclusively Footwear items. The dominant stated reason is "Size / Fit
Issue," not "Defective / Damaged Product" — this is a fit-communication
problem, not a supplier quality problem.

**Recommendation:** Add a size/fit guide and (if feasible) a size-exchange
flow specific to the Footwear category, and start tracking return reason
as a required field at the point of return initiation if it isn't already
mandatory (it is captured in `returns.return_reason` in this dataset — the
recommendation is to act on it, e.g., surfacing "runs small/large"
signals back onto the product page from aggregated return data).

**How to measure success:** Track `Return Rate %` filtered to Footwear
(see `database/analysis_queries.sql` query 19 or the Page 6 dashboard) and
the proportion of Footwear returns specifically tagged "Size / Fit Issue" —
both should decline if the intervention works, without a corresponding
increase in "Defective / Damaged Product" (which would suggest the
underlying issue is being mis-diagnosed).

---

## 4. Treat the North-East as a logistics-first market before investing further in customer acquisition there

**Finding:** North-East has both the lowest regional revenue (₹3.18 Cr, the
smallest of six regions by a wide margin) and by far the worst delivery
performance (89.72% of delivered orders arrive later than the estimated
delivery date, vs. 56-57% in every other region).

**Recommendation:** Before running any acquisition campaign specific to
the North-East, fix the estimated-delivery-date accuracy and/or the
underlying transit-time problem for that region (e.g., a dedicated
regional fulfillment partner or a longer, more honest estimated delivery
window shown at checkout). Growing a region's order volume while its
delivery reliability is this far behind the rest of the business is likely
to compound into a return-rate and satisfaction problem on top of the
existing revenue gap, rather than close it.

**How to measure success:** Track `Late Delivery %` and `Avg Delivery Days`
for North-East specifically (Page 6 of the dashboard) — target closing the
gap toward the 56-57% company baseline before evaluating any
acquisition-driven revenue lift.

---

## 5. Investigate company-wide delivery estimate accuracy, not just North-East

**Finding:** Even outside North-East, 56-57% of delivered orders arrive
after their estimated delivery date in every other region. A late-delivery
rate this consistent across otherwise-different regions suggests the
`estimated_delivery_date` promise itself is set too optimistically at
checkout, rather than each region independently under-performing.

**Recommendation:** Review how the estimated delivery date is calculated
company-wide (independent of the North-East-specific fix in
recommendation 4) — a more conservative, accurate estimate at checkout may
reduce "Late Delivery" as a return reason and improve customer satisfaction
even if actual transit times don't change.

**How to measure success:** Track `Late Delivery %` company-wide, and the
share of returns citing "Late Delivery" as the reason, before and after any
change to how the estimate is calculated.

---

## 6. Promote the "High Margin / Low Volume" product group instead of discounting the "High Revenue / Low Margin" group further

**Finding:** `data/processed/product_analysis.csv` classifies 358 products
as "High Margin / Low Volume" (profitable per unit, under-discovered) and a
separate 358 as "High Revenue / Low Margin" (sell well, thin margins,
concentrated in Electronics/Mobiles & Accessories). These are structurally
different problems that the same lever (discounting) will not fix — more
discounting on the already-thin-margin group only accelerates the erosion
described in Recommendation 2.

**Recommendation:** Shift marketing placement and promotional budget toward
the "High Margin / Low Volume" group (concentrated in Beauty & Personal
Care and Fashion, per the category margin data) to grow their volume, while
addressing the "High Revenue / Low Margin" group through cost/supplier
negotiation or pricing review rather than promotion.

**How to measure success:** Track `revenue_rank` movement for the "High
Margin / Low Volume" cohort in `product_analysis.csv` over successive
re-runs of the pipeline after promotional placement changes.
