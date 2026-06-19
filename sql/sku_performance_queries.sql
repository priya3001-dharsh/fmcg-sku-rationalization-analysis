/* =========================================================================
   FMCG SKU Performance & Category Rationalization Analysis
   Author: Priyadharshini Thennarasu
   Dataset: FMCG_2022_2024.csv (190,757 rows | 30 SKUs | 5 categories | 2022-2024)

   Purpose: Identify top-performing vs slow-moving SKUs using Pareto (80/20)
            analysis, and roll up performance by category, channel, and region.

   NOTE: Written in standard ANSI SQL. Tested against SQLite (works in
   DB Browser for SQLite / Python sqlite3) and is compatible with
   BigQuery / PostgreSQL with the minor syntax swaps noted inline.

   Table: fmcg_sales
   Columns (actual dataset schema):
     date              DATE        -- daily transaction date
     sku               TEXT        -- e.g. 'MI-006'
     brand             TEXT        -- e.g. 'MiBrand1'
     segment           TEXT        -- e.g. 'Milk-Seg3'
     category          TEXT        -- Milk, Yogurt, ReadyMeal, Juice, SnackBar
     channel           TEXT        -- Retail, Discount, E-commerce
     region            TEXT        -- PL-Central, PL-North, PL-South
     pack_type         TEXT        -- Multipack, Single, Carton
     price_unit        DECIMAL     -- price per unit for that transaction row
     promotion_flag    INTEGER     -- 1 = on promotion, 0 = not
     delivery_days     INTEGER     -- lead time for that delivery
     stock_available   INTEGER     -- stock on hand at time of record
     delivered_qty     INTEGER     -- quantity delivered
     units_sold        INTEGER     -- quantity actually sold

   Revenue is not a native column — it's calculated as:
     revenue = price_unit * units_sold
   ========================================================================= */


-- -------------------------------------------------------------------------
-- 0. Sanity check: row count & date range
-- -------------------------------------------------------------------------
SELECT
    COUNT(*)                  AS total_rows,
    MIN(date)                 AS earliest_date,
    MAX(date)                 AS latest_date,
    COUNT(DISTINCT sku)       AS unique_skus,
    COUNT(DISTINCT category)  AS unique_categories,
    COUNT(DISTINCT brand)     AS unique_brands
FROM fmcg_sales;


-- -------------------------------------------------------------------------
-- 1. SKU-level performance summary
--    Total revenue, units sold, and active selling days per SKU
-- -------------------------------------------------------------------------
SELECT
    sku,
    brand,
    category,
    SUM(units_sold)                                              AS total_units_sold,
    ROUND(SUM(price_unit * units_sold), 2)                       AS total_revenue,
    COUNT(DISTINCT date)                                         AS days_with_sales,
    ROUND(SUM(price_unit * units_sold) * 1.0
          / NULLIF(SUM(units_sold), 0), 2)                       AS avg_selling_price,
    ROUND(AVG(stock_available), 0)                                AS avg_stock_on_hand,
    ROUND(SUM(CASE WHEN promotion_flag = 1 THEN units_sold ELSE 0 END) * 100.0
          / NULLIF(SUM(units_sold), 0), 1)                       AS pct_units_sold_on_promo
FROM fmcg_sales
GROUP BY sku, brand, category
ORDER BY total_revenue DESC;


-- -------------------------------------------------------------------------
-- 2. Pareto (80/20) analysis — cumulative revenue contribution by SKU
--    Ranks SKUs by revenue and flags which ones make up the top 80%
-- -------------------------------------------------------------------------
WITH sku_revenue AS (
    SELECT
        sku,
        brand,
        category,
        SUM(price_unit * units_sold) AS total_revenue
    FROM fmcg_sales
    GROUP BY sku, brand, category
),
ranked AS (
    SELECT
        sku,
        brand,
        category,
        total_revenue,
        SUM(total_revenue) OVER (ORDER BY total_revenue DESC)   AS running_revenue,
        SUM(total_revenue) OVER ()                                AS grand_total_revenue,
        ROW_NUMBER() OVER (ORDER BY total_revenue DESC)          AS revenue_rank
    FROM sku_revenue
)
SELECT
    revenue_rank,
    sku,
    brand,
    category,
    ROUND(total_revenue, 2)                                       AS total_revenue,
    ROUND(running_revenue * 100.0 / grand_total_revenue, 2)       AS cumulative_pct_of_revenue,
    CASE
        WHEN running_revenue * 1.0 / grand_total_revenue <= 0.80 THEN 'Top performer (A)'
        WHEN running_revenue * 1.0 / grand_total_revenue <= 0.95 THEN 'Mid performer (B)'
        ELSE 'Slow mover (C)'
    END AS pareto_segment
FROM ranked
ORDER BY revenue_rank;


-- -------------------------------------------------------------------------
-- 3. Slow-mover identification
--    SKUs selling well below the average unit volume (bottom quartile)
-- -------------------------------------------------------------------------
SELECT
    sku,
    brand,
    category,
    SUM(units_sold)                          AS total_units_sold,
    ROUND(SUM(price_unit * units_sold), 2)   AS total_revenue,
    COUNT(DISTINCT date)                     AS days_with_sales
FROM fmcg_sales
GROUP BY sku, brand, category
HAVING SUM(units_sold) < (
    SELECT AVG(unit_total) * 0.5
    FROM (
        SELECT sku, SUM(units_sold) AS unit_total
        FROM fmcg_sales
        GROUP BY sku
    ) sub
)
ORDER BY total_units_sold ASC;


-- -------------------------------------------------------------------------
-- 4. Category-level rollup
--    Compare revenue, volume, and SKU count across categories
-- -------------------------------------------------------------------------
SELECT
    category,
    COUNT(DISTINCT sku)                                    AS sku_count,
    SUM(units_sold)                                        AS total_units_sold,
    ROUND(SUM(price_unit * units_sold), 2)                 AS total_revenue,
    ROUND(SUM(price_unit * units_sold) * 1.0
          / COUNT(DISTINCT sku), 2)                         AS avg_revenue_per_sku
FROM fmcg_sales
GROUP BY category
ORDER BY total_revenue DESC;


-- -------------------------------------------------------------------------
-- 5. Monthly trend per category (for seasonality / declining-trend checks)
--    SQLite syntax: strftime('%Y-%m', date)
--    BigQuery equivalent: FORMAT_DATE('%Y-%m', date)
--    PostgreSQL equivalent: TO_CHAR(date, 'YYYY-MM')
-- -------------------------------------------------------------------------
SELECT
    strftime('%Y-%m', date) AS sales_month,
    category,
    SUM(units_sold)                          AS total_units_sold,
    ROUND(SUM(price_unit * units_sold), 2)   AS total_revenue
FROM fmcg_sales
GROUP BY sales_month, category
ORDER BY sales_month, total_revenue DESC;


-- -------------------------------------------------------------------------
-- 6. Top 10 and Bottom 10 SKUs by revenue (quick-reference lists)
-- -------------------------------------------------------------------------
-- Top 10
SELECT sku, brand, category, ROUND(SUM(price_unit * units_sold), 2) AS total_revenue
FROM fmcg_sales
GROUP BY sku, brand, category
ORDER BY total_revenue DESC
LIMIT 10;

-- Bottom 10
SELECT sku, brand, category, ROUND(SUM(price_unit * units_sold), 2) AS total_revenue
FROM fmcg_sales
GROUP BY sku, brand, category
ORDER BY total_revenue ASC
LIMIT 10;


-- -------------------------------------------------------------------------
-- 7. Channel & promotion effectiveness by category
--    Useful extra cut: does promotion lift sales meaningfully per category?
-- -------------------------------------------------------------------------
SELECT
    category,
    channel,
    promotion_flag,
    COUNT(*)                                  AS row_count,
    SUM(units_sold)                           AS total_units_sold,
    ROUND(AVG(units_sold), 2)                 AS avg_units_per_record,
    ROUND(SUM(price_unit * units_sold), 2)    AS total_revenue
FROM fmcg_sales
GROUP BY category, channel, promotion_flag
ORDER BY category, channel, promotion_flag;


-- -------------------------------------------------------------------------
-- 8. Stock risk check — SKUs with high stock but low sell-through
--    (potential overstock / slow-mover candidates from an inventory lens)
-- -------------------------------------------------------------------------
SELECT
    sku,
    brand,
    category,
    ROUND(AVG(stock_available), 0)  AS avg_stock_on_hand,
    SUM(units_sold)                 AS total_units_sold,
    ROUND(SUM(units_sold) * 1.0 / NULLIF(AVG(stock_available), 0), 2) AS sell_through_ratio
FROM fmcg_sales
GROUP BY sku, brand, category
ORDER BY sell_through_ratio ASC;
