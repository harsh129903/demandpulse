from __future__ import annotations

import os
import re
from typing import Any
import duckdb
import pandas as pd

FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|CREATE|REPLACE|ATTACH|DETACH|COPY|EXPORT|IMPORT|PRAGMA|CALL)\b",
    re.IGNORECASE,
)


def validate_read_only_sql(sql: str) -> tuple[bool, str]:
    cleaned = sql.strip()
    if not cleaned:
        return False, "Empty SQL query."
    no_trailing_semi = cleaned.rstrip(";").strip()
    if ";" in no_trailing_semi:
        return False, "Multiple SQL statements are blocked."
    upper_sql = no_trailing_semi.upper()
    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        return False, "Only SELECT or WITH read-only queries are permitted."
    match = FORBIDDEN_SQL_PATTERN.search(no_trailing_semi)
    if match:
        return False, f"Blocked forbidden keyword: {match.group(1).upper()}"
    return True, "Valid read-only query"


def _rule_based_sales_sql(question: str) -> tuple[str, str]:
    q = question.lower()
    if "margin" in q or "profit" in q:
        return (
            """
            SELECT
                region,
                category,
                ROUND(SUM(revenue), 2) AS total_revenue,
                ROUND(SUM(profit), 2) AS total_profit,
                ROUND(SUM(profit) * 100.0 / NULLIF(SUM(revenue), 0), 2) AS net_margin_pct
            FROM sales
            GROUP BY region, category
            ORDER BY total_profit DESC
            LIMIT 12
            """.strip(),
            "Aggregated revenue, net profit, and margin percentage across region and category.",
        )
    if "promo" in q or "discount" in q or "campaign" in q:
        return (
            """
            SELECT
                category,
                CASE WHEN promo_flag = 1 THEN 'Promotional' ELSE 'Regular' END AS campaign_type,
                COUNT(*) AS order_count,
                ROUND(AVG(discount_pct) * 100, 2) AS avg_discount_pct,
                ROUND(AVG(revenue), 2) AS avg_order_revenue,
                ROUND(SUM(revenue), 2) AS total_revenue
            FROM sales
            GROUP BY category, campaign_type
            ORDER BY category, campaign_type
            """.strip(),
            "Compared promotional vs. regular order volume, discount depth, and revenue by category.",
        )
    if "channel" in q:
        return (
            """
            SELECT
                channel,
                SUM(units_sold) AS total_units,
                ROUND(SUM(revenue), 2) AS total_revenue,
                ROUND(SUM(profit), 2) AS total_profit,
                ROUND(SUM(profit) * 100.0 / NULLIF(SUM(revenue), 0), 2) AS margin_pct
            FROM sales
            GROUP BY channel
            ORDER BY total_revenue DESC
            """.strip(),
            "Ranked sales channels by revenue, unit volume, and net profit margin.",
        )
    if "month" in q or "trend" in q:
        return (
            """
            SELECT
                STRFTIME(date, '%Y-%m') AS sales_month,
                SUM(units_sold) AS total_units,
                ROUND(SUM(revenue), 2) AS monthly_revenue,
                ROUND(SUM(profit), 2) AS monthly_profit
            FROM sales
            GROUP BY 1
            ORDER BY 1 DESC
            LIMIT 12
            """.strip(),
            "Retrieved monthly revenue, profit, and unit trajectory for the latest 12 months.",
        )
    return (
        """
        SELECT
            region,
            SUM(units_sold) AS total_units,
            ROUND(SUM(revenue), 2) AS total_revenue,
            ROUND(SUM(profit), 2) AS total_profit,
            ROUND(SUM(profit) * 100.0 / NULLIF(SUM(revenue), 0), 2) AS margin_pct
        FROM sales
        GROUP BY region
        ORDER BY total_revenue DESC
        """.strip(),
        "Summarized total units, revenue, profit, and margin across all regions.",
    )


def answer_sales_question(
    question: str,
    df: pd.DataFrame,
    api_key: str | None = None,
) -> dict[str, Any]:
    mode = "deterministic_sql"
    sql_query, explanation = _rule_based_sales_sql(question)

    key = (api_key or os.getenv("GEMINI_API_KEY", "")).strip()
    if key:
        try:
            from google import genai

            client = genai.Client(api_key=key)
            prompt = (
                "Generate a single DuckDB read-only SQL query for table `sales` with columns: "
                "date (DATE), region (VARCHAR), category (VARCHAR), channel (VARCHAR), "
                "units_sold (INT), unit_price (DOUBLE), discount_pct (DOUBLE), promo_flag (INT), "
                "revenue (DOUBLE), profit (DOUBLE), margin_pct (DOUBLE).\n"
                f"Question: {question}\n"
                "Return ONLY raw SQL starting with SELECT or WITH, no markdown fences."
            )
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            if resp and resp.text:
                candidate = resp.text.strip().removeprefix("```sql").removeprefix("```").removesuffix("```").strip()
                ok, _ = validate_read_only_sql(candidate)
                if ok:
                    sql_query = candidate
                    mode = "gemini_2.5_flash_sql"
                    explanation = "Generated and validated read-only DuckDB SQL via Gemini 2.5 Flash."
        except Exception:
            pass

    allowed, reason = validate_read_only_sql(sql_query)
    if not allowed:
        raise ValueError(f"SQL Guardrail blocked query: {reason}")

    con = duckdb.connect(database=":memory:")
    con.register("sales", df)
    result_df = con.execute(sql_query).df()
    con.close()

    return {
        "mode": mode,
        "sql": sql_query,
        "explanation": explanation,
        "result_df": result_df,
    }
