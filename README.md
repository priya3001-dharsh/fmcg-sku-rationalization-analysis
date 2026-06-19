# FMCG SKU Performance \& Category Rationalization Analysis

Identifying top-performing vs. slow-moving SKUs across an FMCG product portfolio using SQL and Python, applying the Pareto (80/20) principle to support data-driven category management decisions.

**Author:** Priyadharshini Thennarasu | Data Analyst | SQL · Python · Power BI

Company: Alagu Murugan Modern Rice Mill(FMCG Industry) with over 90-100 employees with a capability of producing 20 Metric ton rice/day. 
[LinkedIn](https://www.linkedin.com/in/priyadharshini-thennarasu-5408b3392/) · [Email](mailto:b.priya4925@gmail.com)



## Business problem

FMCG businesses typically carry far more SKUs than they need — many of them slow movers that tie up shelf space, inventory budget, and supply chain capacity without contributing meaningfully to revenue. This project answers a question every FMCG category manager faces that is Which SKUs are actually driving the business, and which ones are candidates for rationalization (discontinuation, repositioning, or promotional review)

This mirrors real-world category management work I've done in the FMCG sector — using data to separate signal (top performers) from noise (long-tail underperformers) and support stocking, promotion, and assortment decisions.



## Dataset

* **Source:** [FMCG Daily Sales Data (2022–2024)](https://www.kaggle.com/datasets/beatafaron/fmcg-daily-sales-data-to-2022-2024) (Kaggle, synthetic but realistic FMCG transaction data)
* **Size:** 190,757 rows
* **Coverage:** 30 SKUs across 5 categories (Milk, Yogurt, ReadyMeal, Juice, SnackBar), 14 brands, 3 regions, 3 sales channels
* **Period:** January 2022 – December 2024
* **Granularity:** Daily transaction-level records (region × channel × SKU)

|Column|Description|
|-|-|
|1.date|Transaction date|
|2.sku's|Unique product code|
|3.brand|Brand name|
|4.segment|Product sub-segment|
|5.category|Product category|
|6.channel|Retail, Discount, or E-commerce|
|7.region|Sales region|
|8.pack\_type|Single, Multipack, or Carton|
|9.price\_unit|Unit price for that record|
|10.promotion\_flag|1 if on promotion, 0 if not|
|11.delivery\_days|Delivery lead time|
|12.stock\_available|Stock on hand at time of record|
|13.delivered\_qty|Quantity delivered|
|14.units\_sold|Quantity sold|

&#x20;Revenue is derived as `price\_unit × units\_sold` (not a native column).



## Approach

1. **Load \& validate** — imported the CSV, checked for nulls/duplicates, confirmed date range and SKU/category counts (clean dataset, zero nulls)
2. **SKU-level aggregation** — calculated total revenue, units sold, active selling days, average price, and % of units sold on promotion per SKU (SQL)
3. **Pareto (80/20) analysis** — ranked SKUs by revenue, calculated cumulative contribution, and segmented into:

   * **Top performer (A):** SKUs making up the top 80% of revenue
   * **Mid performer (B):** Next 15% (80–95%)
   * **Slow mover (C):** Bottom 5% — rationalization candidates
4. **Category rollup** — compared total revenue, SKU count, and average revenue per SKU across the 5 categories
5. **Trend analysis** — tracked monthly revenue by category to surface seasonality
6. **Visualization** — built a Pareto chart, category comparison, monthly trend lines, and segment distribution



## Key findings

* **22 of 30 SKUs (73%) drive 80% of total revenue** — a textbook Pareto distribution, confirming a meaningful long tail exists in this portfolio.
* **3 SKUs (MI-002, MI-011, MI-008 — all Milk)** sit in the bottom 5% of revenue contribution and are the clearest rationalization candidates.
* **Yogurt is the strongest category by total revenue** (\~£8.2M), more than double Milk, the next-highest category, and shows a clear upward trend across the 3-year window.
* **Yogurt and SnackBar both show strong seasonality**, peaking mid-year each year — useful for promotional and stocking calendars.
* **Juice is a single-SKU category** generating consistent but comparatively low revenue — a candidate for portfolio expansion or consolidation review.



## Visuals

|Pareto Analysis|Category Revenue|
|-|-|
|\[Pareto chart](outputs/charts/pareto\_sku\_revenue.png)|\[Category revenue](outputs/charts/category\_revenue.png)|

|Monthly Trend|Segment Distribution|
|-|-|
|\[Monthly trend](outputs/charts/monthly\_category\_trend.png)|\[Segment distribution](outputs/charts/pareto\_segment\_distribution.png)|





## Repository structure


**fmcg-sku-rationalization-analysis**/
├── README.md
├── requirements.txt
├── data/
│   └── FMCG\_2022\_2024.csv
├── sql/
│   └── sku\_performance\_queries.sql      # **Standalone SQL**: SKU summary, Pareto, category rollup, trend, stock risk
├── notebooks/
│   └── sku\_analysis.py                  # **End-to-end Python script**: load --> SQL (via SQLite) --> Pareto --> charts
└── outputs/
    ├── sku\_performance\_summary.csv
    ├── pareto\_analysis.csv
    ├── category\_rollup.csv
    └── charts/
        ├── pareto\_sku\_revenue.png
        ├── category\_revenue.png
        ├── monthly\_category\_trend.png
        └── pareto\_segment\_distribution.png




## How to run


# 1. Clone the repo
git clone https://github.com/<your-username>/fmcg-sku-rationalization-analysis.git
cd fmcg-sku-rationalization-analysis

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the analysis
cd notebooks
python sku\_analysis.py
```

This will print the SKU performance summary, Pareto segmentation, and category rollup to the console, and save all chart PNGs to `outputs/charts/`.

The SQL queries in `sql/sku\_performance\_queries.sql` can also be run independently against any SQLite/BigQuery/PostgreSQL database loaded with the same schema.



## Tools used

&#x20;SQL | Python | pandas | matplotlib |seaborn | SQLite



## About me

I'm a Data Analyst with 3+ years of experience in SQL, Power BI, GA4, and data integrity/QA, with a background spanning FMCG, aquaculture, and food processing. I'm currently based in the UK and open to Data Analyst, Business Analyst, and Data Integrity roles.

[LinkedIn](https://www.linkedin.com/in/priyadharshini-thennarasu-5408b3392/) · [Email](mailto:b.priya4925@gmail.com)

