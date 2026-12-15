from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any
import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from src.forecaster import run_demand_forecast
from src.sql_analytics import load_and_clean_sales, run_executive_sql_analytics


def compute_executive_kpis(df: pd.DataFrame, forecast_res: dict[str, Any]) -> dict[str, Any]:
    total_revenue = float(df["revenue"].sum())
    total_profit = float(df["profit"].sum())
    total_units = int(df["units_sold"].sum())
    overall_margin = round((total_profit / total_revenue) * 100.0, 2) if total_revenue else 0.0

    promo_rev = float(df.loc[df["promo_flag"] == 1, "revenue"].mean())
    reg_rev = float(df.loc[df["promo_flag"] == 0, "revenue"].mean())
    promo_lift_pct = round(((promo_rev - reg_rev) / reg_rev) * 100.0, 2) if reg_rev else 0.0

    top_region = (
        df.groupby("region")["revenue"].sum().sort_values(ascending=False).index[0]
    )
    top_category = (
        df.groupby("category")["revenue"].sum().sort_values(ascending=False).index[0]
    )

    forecast_df = forecast_res["forecast_df"]
    projected_30d_rev = float(forecast_df["recommended_forecast"].sum())
    champion = forecast_res["champion_model"]
    champion_mape = forecast_res["metrics"][champion]["MAPE"]

    return {
        "total_revenue": round(total_revenue, 2),
        "total_profit": round(total_profit, 2),
        "total_units": total_units,
        "overall_margin_pct": overall_margin,
        "promo_lift_pct": promo_lift_pct,
        "top_region": str(top_region),
        "top_category": str(top_category),
        "projected_30d_revenue": round(projected_30d_rev, 2),
        "champion_model": champion,
        "champion_mape": champion_mape,
    }


def generate_executive_brief(
    kpis: dict[str, Any],
    monthly_df: pd.DataFrame,
    api_key: str | None = None,
) -> dict[str, str]:
    latest_row = monthly_df.iloc[-1]
    latest_month = str(latest_row["sales_month"])
    latest_rev = float(latest_row["monthly_revenue"])
    latest_mom = latest_row["mom_growth_pct"]
    mom_text = f"{latest_mom:+.2f}%" if pd.notna(latest_mom) else "N/A"

    key = (api_key or os.getenv("GEMINI_API_KEY", "")).strip()
    if key:
        try:
            from google import genai

            client = genai.Client(api_key=key)
            prompt = (
                "Write a concise 4-bullet executive commercial briefing based strictly on these metrics:\n"
                f"- Total Revenue: INR {kpis['total_revenue']:,.2f}\n"
                f"- Total Profit: INR {kpis['total_profit']:,.2f} (Margin: {kpis['overall_margin_pct']}%)\n"
                f"- Latest Month ({latest_month}) Revenue: INR {latest_rev:,.2f} (MoM: {mom_text})\n"
                f"- Top Region: {kpis['top_region']} | Top Category: {kpis['top_category']}\n"
                f"- Promotional Order Lift: {kpis['promo_lift_pct']:+.2f}%\n"
                f"- 30-Day Forecast ({kpis['champion_model']}, MAPE {kpis['champion_mape']}%): "
                f"INR {kpis['projected_30d_revenue']:,.2f}\n"
                "Keep each bullet sharp, actionable, and free of filler."
            )
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            if response and response.text:
                return {"mode": "gemini_2.5_flash", "brief": response.text.strip()}
        except Exception:
            pass

    fallback_brief = (
        f"- **Core P&L Performance:** Cumulative revenue reached **₹{kpis['total_revenue']:,.2f}** with "
        f"**₹{kpis['total_profit']:,.2f}** net profit (**{kpis['overall_margin_pct']}%** margin) across "
        f"**{kpis['total_units']:,}** units sold.\n"
        f"- **Recent Momentum ({latest_month}):** Closed at **₹{latest_rev:,.2f}** monthly revenue "
        f"(**{mom_text}** MoM), led by **{kpis['top_region']}** region and **{kpis['top_category']}**.\n"
        f"- **Promotional Effectiveness:** Campaign orders generated a **{kpis['promo_lift_pct']:+.2f}%** "
        f"average order revenue lift over non-promotional baseline transactions.\n"
        f"- **30-Day Demand Outlook:** **{kpis['champion_model']}** ({kpis['champion_mape']}% holdout MAPE) "
        f"projects **₹{kpis['projected_30d_revenue']:,.2f}** in revenue over the next 30 days."
    )
    return {"mode": "deterministic_engine", "brief": fallback_brief}


def _write_styled_sheet(ws, df: pd.DataFrame) -> None:
    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)

    clean_df = df.copy()
    for col in clean_df.columns:
        if pd.api.types.is_datetime64_any_dtype(clean_df[col]):
            clean_df[col] = clean_df[col].dt.strftime("%Y-%m-%d")

    ws.append(list(clean_df.columns))
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in clean_df.itertuples(index=False):
        ws.append([None if pd.isna(v) else v for v in row])

    for col_cells in ws.columns:
        max_len = max(len(str(c.value or "")) for c in col_cells)
        ws.column_dimensions[col_cells[0].column_letter].width = min(max_len + 4, 34)


def export_executive_workbook(
    kpis: dict[str, Any],
    tables: dict[str, pd.DataFrame],
    forecast_df: pd.DataFrame,
    save_path: str | None = "outputs/DemandPulse_Executive_BI_Report.xlsx",
) -> bytes:
    wb = Workbook()
    ws_kpi = wb.active
    ws_kpi.title = "Executive_KPIs"

    kpi_df = pd.DataFrame(
        [{"Metric": k.replace("_", " ").title(), "Value": v} for k, v in kpis.items()]
    )
    _write_styled_sheet(ws_kpi, kpi_df)

    ws_mom = wb.create_sheet("Monthly_MoM_Growth")
    _write_styled_sheet(ws_mom, tables["monthly_mom_growth"])

    ws_rank = wb.create_sheet("Region_Category_Rank")
    _write_styled_sheet(ws_rank, tables["region_category_ranking"])

    ws_fc = wb.create_sheet("Demand_Forecast_30D")
    _write_styled_sheet(ws_fc, forecast_df)

    buf = BytesIO()
    wb.save(buf)
    raw_bytes = buf.getvalue()

    if save_path:
        out = Path(save_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(raw_bytes)

    return raw_bytes


def main() -> None:
    df, _ = load_and_clean_sales()
    analytics = run_executive_sql_analytics(df)
    forecast_res = run_demand_forecast(df)
    kpis = compute_executive_kpis(df, forecast_res)
    brief_out = generate_executive_brief(kpis, analytics["tables"]["monthly_mom_growth"])
    export_executive_workbook(kpis, analytics["tables"], forecast_res["forecast_df"])

    print("=== DemandPulse Executive BI Summary ===")
    print(brief_out["brief"])
    print("\nSaved styled Excel report -> outputs/DemandPulse_Executive_BI_Report.xlsx")


if __name__ == "__main__":
    main()
