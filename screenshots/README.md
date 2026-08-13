# Screenshots

This project does not ship fabricated Power BI screenshots. Power BI Desktop
is Windows-only and was not available in the environment this project was
built in, so the `.pbix` dashboard could not be rendered here.

What IS included instead, so the dashboard is fully reproducible:

- `powerbi/Data_Model.md` — the exact star schema to build
- `powerbi/DAX_Measures.md` — every DAX measure, ready to paste in
- `powerbi/README.md` — a page-by-page build spec (KPIs, charts, filters,
  visual theme) for all 7 dashboard pages

After building the `.pbix` in Power BI Desktop following those documents,
export each page and drop the PNGs here using these filenames so the main
`README.md` picks them up automatically:

```
screenshots/executive_dashboard.png
screenshots/sales_dashboard.png
screenshots/customer_dashboard.png
screenshots/product_dashboard.png
screenshots/profitability_dashboard.png
```

In the meantime, the Python EDA charts in `reports/figures/` (generated
directly from the real dataset by `python/eda_analysis.py`) are genuine,
non-fabricated visual output you can reference immediately — see
`reports/business_insights.md` for the analysis built on top of them.
