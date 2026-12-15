from __future__ import annotations

from pathlib import Path
from typing import Any
import duckdb
import pandas as pd


def load_and_clean_sales(csv_path: str = "data/sales_data.csv") -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load raw sales CSV, profile anomalies, and apply deterministic cleaning."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Sales dataset not found at: {path.resolve()}")

    raw_df = pd.read_csv(path)
    initial_rows = len(raw_df)
    duplicate_rows = int(raw_df.duplicated().sum())
    missing_cells = int(raw_df.isna().sum().sum())

    df = raw_df.drop_duplicates().copy()
    df["date"] = pd.to_datetime(df["date"])
    df["discount_pct"] = df["discount_pct"].fillna(df["discount_pct"].median()).round(2)
    mode_channel = df["channel"].mode().iloc[0] if not df["channel"].mode().empty else "Online"
    df["channel"] = df["channel"].fillna(mode_channel)

    # Recalculate margin percentage cleanly
    df["margin_pct"] = ((df["profit"] / df["revenue"].replace(0, pd.NA)) * 100).fillna(0.0).round(2)
    df = df.sort_values(["date", "region", "category"]).reset_index(drop=True)

    quality_report = {
        "initial_rows": initial_rows,
        "final_rows": len(df),
        "duplicates_removed": duplicate_rows,
        "missing_cells_fixed": missing_cells,
        "remaining_nulls": int(df.isna().sum().sum()),
        "date_min": df["date"].min().strftime("%Y-%m-%d"),
        "date_max": df["date"].max().strftime("%Y-%m-%d"),
    }
    return df, quality_report


SQL_QUERIES: dict[str, str] = {
    "monthly_mom_growth": """
        WITH monthly_agg AS (
            SELECT
                STRFTIME(date, '%Y-%m') AS sales_month,
                SUM(units_sold) AS total_units,
                ROUND(SUM(revenue), 2) AS monthly_revenue,
                ROUND(SUM(profit), 2) AS monthly_profit,
                ROUND(AVG(discount_pct) * 100, 2) AS avg_discount_pct
            FROM sales
            GROUP BY 1
        ),
        windowed_growth AS (
            SELECT
                sales_month,
                total_units,
                monthly_revenue,
                monthly_profit,
                avg_discount_pct,
                LAG(monthly_revenue) OVER (ORDER BY sales_month) AS prev_month_revenue,
                ROUND(
                    (monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY sales_month))
                    * 100.0 / NULLIF(LAG(monthly_revenue) OVER (ORDER BY sales_month), 0),
                    2
                ) AS mom_growth_pct,
                ROUND(
                    SUM(monthly_revenue) OVER (
                        ORDER BY sales_month
                        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                    ),
                    2
                ) AS cumulative_revenue
            FROM monthly_agg
        )
        SELECT * FROM windowed_growth ORDER BY sales_month;
    """,
    "daily_rolling_trends": """
        WITH daily_totals AS (
            SELECT
                CAST(date AS DATE) AS sales_date,
                SUM(units_sold) AS daily_units,
                ROUND(SUM(revenue), 2) AS daily_revenue,
                ROUND(SUM(profit), 2) AS daily_profit
            FROM sales
            GROUP BY 1
        )
        SELECT
            sales_date,
            daily_units,
            daily_revenue,
            daily_profit,
            ROUND(
                AVG(daily_revenue) OVER (
                    ORDER BY sales_date
                    ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
                ),
                2
            ) AS rolling_7d_revenue,
            ROUND(
                AVG(daily_revenue) OVER (
                    ORDER BY sales_date
                    ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
                ),
                2
            ) AS rolling_30d_revenue
        FROM daily_totals
        ORDER BY sales_date;
    """,
    "region_category_ranking": """
        WITH segment_perf AS (
            SELECT
                region,
                category,
                SUM(units_sold) AS total_units,
                ROUND(SUM(revenue), 2) AS total_revenue,
                ROUND(SUM(profit), 2) AS total_profit,
                ROUND(SUM(profit) * 100.0 / NULLIF(SUM(revenue), 0), 2) AS net_margin_pct
            FROM sales
            GROUP BY region, category
        )
        SELECT
            region,
            category,
            total_units,
            total_revenue,
            total_profit,
            net_margin_pct,
            DENSE_RANK() OVER (PARTITION BY region ORDER BY total_revenue DESC) AS region_rev_rank,
            ROUND(total_revenue * 100.0 / NULLIF(SUM(total_revenue) OVER (), 0), 2) AS global_rev_share_pct
        FROM segment_perf
        ORDER BY region, region_rev_rank;
    """,
    "channel_promo_lift": """
        WITH promo_split AS (
            SELECT
                channel,
                CASE WHEN promo_flag = 1 THEN 'Promotional' ELSE 'Regular' END AS campaign_type,
                COUNT(*) AS order_lines,
                ROUND(AVG(units_sold), 1) AS avg_units_per_order,
                ROUND(AVG(revenue), 2) AS avg_order_revenue,
                ROUND(SUM(revenue), 2) AS total_revenue,
                ROUND(SUM(profit) * 100.0 / NULLIF(SUM(revenue), 0), 2) AS margin_pct
            FROM sales
            GROUP BY channel, campaign_type
        )
        SELECT * FROM promo_split ORDER BY channel, campaign_type;
    """,
}


def run_executive_sql_analytics(df: pd.DataFrame) -> dict[str, Any]:
    """Execute CTE and window-function analytical queries using in-memory DuckDB."""
    con = duckdb.connect(database=":memory:")
    con.register("sales", df)

    results: dict[str, pd.DataFrame] = {}
    for name, query in SQL_QUERIES.items():
        results[name] = con.execute(query).df()

    con.close()
    return {
        "tables": results,
        "queries": SQL_QUERIES,
    }


def main() -> None:
    clean_df, report = load_and_clean_sales()
    analytics = run_executive_sql_analytics(clean_df)

    print("=== DemandPulse Data Quality Report ===")
    for k, v in report.items():
        print(f"{k}: {v}")

    print("\n--- Monthly Revenue & MoM Growth (Last 6 Months) ---")
    print(analytics["tables"]["monthly_mom_growth"].tail(6).to_string(index=False))

    print("\n--- Regional & Category Ranking (Top Rows) ---")
    print(analytics["tables"]["region_category_ranking"].head(8).to_string(index=False))


if __name__ == "__main__":
    main()
