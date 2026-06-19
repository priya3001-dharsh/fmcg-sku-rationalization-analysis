"""
FMCG SKU Performance & Category Rationalization Analysis
Author: Priyadharshini Thennarasu

Loads FMCG_2022_2024.csv, runs SQL-based SKU/category analysis,
performs Pareto (80/20) segmentation, and generates chart outputs
for the GitHub portfolio repo.

Run with:
    python sku_analysis.py

Requirements: pandas, matplotlib, seaborn  (see requirements.txt)
"""

import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
DATA_PATH = Path("../data/FMCG_2022_2024.csv")
OUTPUT_DIR = Path("../outputs")
CHARTS_DIR = OUTPUT_DIR / "charts"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid", palette="Set2")
plt.rcParams["figure.dpi"] = 150


# ---------------------------------------------------------------------------
# 1. Load data and create an in-memory SQLite DB
#    (lets us reuse the exact same SQL queries from sql/sku_performance_queries.sql)
# ---------------------------------------------------------------------------
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["date"])
    df["revenue"] = df["price_unit"] * df["units_sold"]
    print(f"Loaded {len(df):,} rows | {df['sku'].nunique()} SKUs | "
          f"{df['category'].nunique()} categories | "
          f"{df['date'].min().date()} to {df['date'].max().date()}")
    return df


def to_sqlite(df: pd.DataFrame) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    df.to_sql("fmcg_sales", conn, index=False, if_exists="replace")
    return conn


# ---------------------------------------------------------------------------
# 2. SKU-level performance summary
# ---------------------------------------------------------------------------
def sku_performance_summary(conn: sqlite3.Connection) -> pd.DataFrame:
    query = """
        SELECT
            sku,
            brand,
            category,
            SUM(units_sold)                                  AS total_units_sold,
            ROUND(SUM(price_unit * units_sold), 2)            AS total_revenue,
            COUNT(DISTINCT date)                              AS days_with_sales,
            ROUND(SUM(price_unit * units_sold) * 1.0
                  / NULLIF(SUM(units_sold), 0), 2)            AS avg_selling_price,
            ROUND(SUM(CASE WHEN promotion_flag = 1
                      THEN units_sold ELSE 0 END) * 100.0
                  / NULLIF(SUM(units_sold), 0), 1)            AS pct_units_sold_on_promo
        FROM fmcg_sales
        GROUP BY sku, brand, category
        ORDER BY total_revenue DESC;
    """
    return pd.read_sql(query, conn)


# ---------------------------------------------------------------------------
# 3. Pareto (80/20) analysis
# ---------------------------------------------------------------------------
def pareto_analysis(sku_summary: pd.DataFrame) -> pd.DataFrame:
    df = sku_summary.sort_values("total_revenue", ascending=False).reset_index(drop=True)
    df["revenue_rank"] = df.index + 1
    df["cumulative_revenue"] = df["total_revenue"].cumsum()
    df["cumulative_pct_of_revenue"] = (
        df["cumulative_revenue"] / df["total_revenue"].sum() * 100
    ).round(2)

    def segment(pct):
        if pct <= 80:
            return "Top performer (A)"
        elif pct <= 95:
            return "Mid performer (B)"
        return "Slow mover (C)"

    df["pareto_segment"] = df["cumulative_pct_of_revenue"].apply(segment)
    return df


# ---------------------------------------------------------------------------
# 4. Category rollup
# ---------------------------------------------------------------------------
def category_rollup(conn: sqlite3.Connection) -> pd.DataFrame:
    query = """
        SELECT
            category,
            COUNT(DISTINCT sku)                       AS sku_count,
            SUM(units_sold)                           AS total_units_sold,
            ROUND(SUM(price_unit * units_sold), 2)     AS total_revenue,
            ROUND(SUM(price_unit * units_sold) * 1.0
                  / COUNT(DISTINCT sku), 2)             AS avg_revenue_per_sku
        FROM fmcg_sales
        GROUP BY category
        ORDER BY total_revenue DESC;
    """
    return pd.read_sql(query, conn)


# ---------------------------------------------------------------------------
# 5. Monthly category trend
# ---------------------------------------------------------------------------
def monthly_category_trend(conn: sqlite3.Connection) -> pd.DataFrame:
    query = """
        SELECT
            strftime('%Y-%m', date) AS sales_month,
            category,
            SUM(units_sold)                          AS total_units_sold,
            ROUND(SUM(price_unit * units_sold), 2)    AS total_revenue
        FROM fmcg_sales
        GROUP BY sales_month, category
        ORDER BY sales_month, total_revenue DESC;
    """
    return pd.read_sql(query, conn)


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
def plot_pareto_chart(pareto_df: pd.DataFrame):
    fig, ax1 = plt.subplots(figsize=(11, 6))

    colors = pareto_df["pareto_segment"].map({
        "Top performer (A)": "#1D9E75",
        "Mid performer (B)": "#378ADD",
        "Slow mover (C)": "#D85A30",
    })

    ax1.bar(pareto_df["sku"], pareto_df["total_revenue"], color=colors)
    ax1.set_xlabel("SKU (ranked by revenue)")
    ax1.set_ylabel("Total revenue")
    ax1.tick_params(axis="x", rotation=90, labelsize=8)

    ax2 = ax1.twinx()
    ax2.plot(pareto_df["sku"], pareto_df["cumulative_pct_of_revenue"],
              color="#2C2C2A", marker="o", markersize=3, linewidth=2)
    ax2.axhline(80, color="gray", linestyle="--", linewidth=1)
    ax2.set_ylabel("Cumulative % of revenue")
    ax2.set_ylim(0, 105)

    plt.title("Pareto Analysis: SKU Revenue Contribution (80/20 Rule)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "pareto_sku_revenue.png", bbox_inches="tight")
    plt.close(fig)
    print("Saved chart: pareto_sku_revenue.png")


def plot_category_rollup(category_df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(9, 5.5))
    sns.barplot(data=category_df, x="category", y="total_revenue", ax=ax, palette="Set2")
    ax.set_title("Total Revenue by Category", fontsize=13, fontweight="bold")
    ax.set_xlabel("")
    ax.set_ylabel("Total revenue")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "category_revenue.png", bbox_inches="tight")
    plt.close(fig)
    print("Saved chart: category_revenue.png")


def plot_monthly_trend(trend_df: pd.DataFrame):
    pivot = trend_df.pivot(index="sales_month", columns="category", values="total_revenue").fillna(0)
    fig, ax = plt.subplots(figsize=(12, 6))
    pivot.plot(ax=ax, marker="o", markersize=3, linewidth=1.5)
    ax.set_title("Monthly Revenue Trend by Category", fontsize=13, fontweight="bold")
    ax.set_xlabel("Month")
    ax.set_ylabel("Total revenue")
    ax.tick_params(axis="x", rotation=90, labelsize=7)
    ax.legend(title="Category", bbox_to_anchor=(1.02, 1), loc="upper left")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "monthly_category_trend.png", bbox_inches="tight")
    plt.close(fig)
    print("Saved chart: monthly_category_trend.png")


def plot_segment_distribution(pareto_df: pd.DataFrame):
    counts = pareto_df["pareto_segment"].value_counts().reindex(
        ["Top performer (A)", "Mid performer (B)", "Slow mover (C)"]
    )
    fig, ax = plt.subplots(figsize=(7, 5.5))
    colors = ["#1D9E75", "#378ADD", "#D85A30"]
    ax.pie(counts, labels=counts.index, autopct="%1.0f%%", colors=colors,
            wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2), startangle=90)
    ax.set_title("SKU Count by Pareto Segment", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "pareto_segment_distribution.png", bbox_inches="tight")
    plt.close(fig)
    print("Saved chart: pareto_segment_distribution.png")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    df = load_data(DATA_PATH)
    conn = to_sqlite(df)

    print("\n--- SKU performance summary ---")
    sku_summary = sku_performance_summary(conn)
    print(sku_summary.head(10).to_string(index=False))

    print("\n--- Pareto (80/20) analysis ---")
    pareto_df = pareto_analysis(sku_summary)
    print(pareto_df[["revenue_rank", "sku", "category", "total_revenue",
                      "cumulative_pct_of_revenue", "pareto_segment"]].to_string(index=False))

    print("\n--- Category rollup ---")
    category_df = category_rollup(conn)
    print(category_df.to_string(index=False))

    print("\n--- Monthly category trend (last 6 rows) ---")
    trend_df = monthly_category_trend(conn)
    print(trend_df.tail(6).to_string(index=False))

    # Save processed outputs as CSV for reference / README screenshots
    sku_summary.to_csv(OUTPUT_DIR / "sku_performance_summary.csv", index=False)
    pareto_df.to_csv(OUTPUT_DIR / "pareto_analysis.csv", index=False)
    category_df.to_csv(OUTPUT_DIR / "category_rollup.csv", index=False)

    # Charts
    plot_pareto_chart(pareto_df)
    plot_category_rollup(category_df)
    plot_monthly_trend(trend_df)
    plot_segment_distribution(pareto_df)

    # Quick narrative summary
    top_a = pareto_df[pareto_df["pareto_segment"] == "Top performer (A)"]
    slow_c = pareto_df[pareto_df["pareto_segment"] == "Slow mover (C)"]
    print(f"\n{len(top_a)} of {len(pareto_df)} SKUs ({len(top_a)/len(pareto_df)*100:.0f}%) "
          f"drive 80% of total revenue.")
    print(f"{len(slow_c)} SKUs are slow movers, contributing only the bottom 5% of revenue.")
    print("\nDone. Charts saved to outputs/charts/, tables saved to outputs/.")

    conn.close()


if __name__ == "__main__":
    main()
