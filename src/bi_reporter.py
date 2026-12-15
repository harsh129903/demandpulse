from __future__ import annotations

import io
import os
import zipfile
from datetime import datetime, timezone
from typing import Any
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows


def compute_executive_kpis(
    clean_df: pd.DataFrame,
    forecast_result: dict[str, Any],
) -> dict[str, Any]:
    total_revenue = float(clean_df["revenue"].sum())
    total_profit = float(clean_df["profit"].sum())
    total_units = int(clean_df["units_sold"].sum())
    overall_margin_pct = round((total_profit / max(total_revenue, 1.0)) * 100.0, 2)

    promo_avg = float(clean_df.loc[clean_df["promo_flag"] == 1, "revenue"].mean() or 0.0)
    reg_avg = float(clean_df.loc[clean_df["promo_flag"] == 0, "revenue"].mean() or 1.0)
    promo_lift_pct = round(((promo_avg - reg_avg) / max(reg_avg, 1.0)) * 100.0, 2)

    top_region = (
        clean_df.groupby("region")["revenue"].sum().sort_values(ascending=False).index[0]
        if len(clean_df)
        else "N/A"
    )
    top_category = (
        clean_df.groupby("category")["revenue"].sum().sort_values(ascending=False).index[0]
        if len(clean_df)
        else "N/A"
    )

    fc_df = forecast_result["forecast_df"]
    projected_30d_revenue = round(float(fc_df["recommended_forecast"].sum()), 2)
    champion_model = forecast_result["champion_model"]
    champion_mape = forecast_result["metrics"][champion_model]["MAPE"]

    return {
        "total_revenue": round(total_revenue, 2),
        "total_profit": round(total_profit, 2),
        "total_units": total_units,
        "overall_margin_pct": overall_margin_pct,
        "promo_lift_pct": promo_lift_pct,
        "top_region": str(top_region),
        "top_category": str(top_category),
        "projected_30d_revenue": projected_30d_revenue,
        "champion_model": champion_model,
        "champion_mape": champion_mape,
    }


def generate_executive_brief(
    kpis: dict[str, Any],
    mom_df: pd.DataFrame,
    api_key: str | None = None,
) -> dict[str, str]:
    latest_mom = 0.0
    if len(mom_df) > 0 and pd.notna(mom_df.iloc[-1].get("mom_growth_pct")):
        latest_mom = float(mom_df.iloc[-1]["mom_growth_pct"])

    fallback_brief = (
        f"• Commercial Performance: Cumulative revenue reached ₹{kpis['total_revenue']:,.2f} across "
        f"{kpis['total_units']:,} units with a net margin of {kpis['overall_margin_pct']}% "
        f"(₹{kpis['total_profit']:,.2f} net profit).\n"
        f"• Segment & Campaign Drivers: {kpis['top_region']} led regional demand while {kpis['top_category']} "
        f"anchored category volume; promotional orders generated a {kpis['promo_lift_pct']:+.2f}% average revenue lift.\n"
        f"• Forecast & Inventory Action: {kpis['champion_model']} ({kpis['champion_mape']}% holdout MAPE) "
        f"projects ₹{kpis['projected_30d_revenue']:,.2f} over the next forecast horizon (latest MoM growth: {latest_mom:+.2f}%)."
    )

    key = (api_key or os.getenv("GEMINI_API_KEY", "")).strip()
    if not key:
        return {"mode": "deterministic_bi_brief", "brief": fallback_brief}

    try:
        from google import genai

        client = genai.Client(api_key=key)
        prompt = (
            "Write a concise 3-bullet executive retail BI brief in INR (₹) using these KPIs:\n"
            f"{kpis}\nLatest MoM growth %: {latest_mom}\n"
            "Keep each bullet sharp, commercial, and actionable."
        )
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        if resp and resp.text:
            return {"mode": "gemini_2.5_flash_brief", "brief": resp.text.strip()}
    except Exception:
        pass

    return {"mode": "deterministic_bi_brief", "brief": fallback_brief}


def _style_sheet(ws, title_text: str) -> None:
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    title_font = Font(color="0F172A", bold=True, size=13)

    ws.insert_rows(1)
    ws["A1"] = title_text
    ws["A1"].font = title_font
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center")

    for cell in ws[2]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            val = str(cell.value or "")
            if len(val) > max_len:
                max_len = len(val)
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 38)


def export_executive_workbook(
    kpis: dict[str, Any],
    tables: dict[str, pd.DataFrame],
    forecast_df: pd.DataFrame,
    save_path: str | None = None,
) -> bytes:
    wb = Workbook()
    ws_kpi = wb.active
    ws_kpi.title = "Executive_KPIs"

    kpi_rows = pd.DataFrame(
        [
            {"Metric": k.replace("_", " ").title(), "Value": str(v)}
            for k, v in kpis.items()
        ]
    )
    for row in dataframe_to_rows(kpi_rows, index=False, header=True):
        ws_kpi.append(row)
    _style_sheet(ws_kpi, "DemandPulse — Executive Commercial KPIs")

    sheet_map = [
        ("Monthly_MoM_Growth", tables["monthly_mom_growth"], "Monthly Revenue & MoM Growth"),
        ("Region_Category_Rank", tables["region_category_ranking"], "Regional & Category Ranking"),
        ("Demand_Forecast", forecast_df, "Demand Forecast Schedule"),
    ]
    for title, df_part, banner in sheet_map:
        ws = wb.create_sheet(title=title)
        for row in dataframe_to_rows(df_part, index=False, header=True):
            ws.append(row)
        _style_sheet(ws, banner)

    buf = io.BytesIO()
    wb.save(buf)
    data = buf.getvalue()

    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        with open(save_path, "wb") as f:
            f.write(data)

    return data


def build_powerbi_star_schema_zip(
    clean_df: pd.DataFrame,
    forecast_df: pd.DataFrame,
    kpis: dict[str, Any],
) -> bytes:
    fact_df = clean_df.copy()
    fact_df["date_key"] = pd.to_datetime(fact_df["date"]).dt.strftime("%Y%m%d").astype(int)

    dim_region = (
        fact_df[["region"]]
        .drop_duplicates()
        .sort_values("region")
        .reset_index(drop=True)
    )
    dim_region["region_id"] = dim_region.index + 1

    dim_product = (
        fact_df[["category", "channel"]]
        .drop_duplicates()
        .sort_values(["category", "channel"])
        .reset_index(drop=True)
    )
    dim_product["segment_id"] = dim_product.index + 1

    dates = pd.to_datetime(fact_df["date"]).drop_duplicates().sort_values()
    dim_calendar = pd.DataFrame(
        {
            "date_key": dates.dt.strftime("%Y%m%d").astype(int),
            "date": dates.dt.strftime("%Y-%m-%d"),
            "year": dates.dt.year,
            "quarter": "Q" + dates.dt.quarter.astype(str),
            "month_num": dates.dt.month,
            "month_name": dates.dt.strftime("%b"),
            "day_of_week": dates.dt.strftime("%a"),
            "is_weekend": (dates.dt.dayofweek >= 5).astype(int),
        }
    )

    dax_spec = f"""// DemandPulse — Power BI DAX Semantic Model Measures
// Generated UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}
// Champion Model: {kpis['champion_model']} (Holdout MAPE: {kpis['champion_mape']}%)

Total Revenue = SUM(fact_sales[revenue])
Total Net Profit = SUM(fact_sales[profit])
Net Margin % = DIVIDE([Total Net Profit], [Total Revenue], 0)
Total Units Sold = SUM(fact_sales[units_sold])

Promo Revenue = CALCULATE([Total Revenue], fact_sales[promo_flag] = 1)
Regular Revenue = CALCULATE([Total Revenue], fact_sales[promo_flag] = 0)
Promo Order Lift % =
    VAR AvgPromo = CALCULATE(AVERAGE(fact_sales[revenue]), fact_sales[promo_flag] = 1)
    VAR AvgReg = CALCULATE(AVERAGE(fact_sales[revenue]), fact_sales[promo_flag] = 0)
    RETURN DIVIDE(AvgPromo - AvgReg, AvgReg, 0)

Revenue MoM % =
    VAR PrevMonthRev = CALCULATE([Total Revenue], DATEADD(dim_calendar[date], -1, MONTH))
    RETURN DIVIDE([Total Revenue] - PrevMonthRev, PrevMonthRev, 0)

Projected Horizon Revenue = SUM(forecast_schedule[recommended_forecast])
"""

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("fact_sales.csv", fact_df.to_csv(index=False))
        zf.writestr("dim_region.csv", dim_region.to_csv(index=False))
        zf.writestr("dim_segment.csv", dim_product.to_csv(index=False))
        zf.writestr("dim_calendar.csv", dim_calendar.to_csv(index=False))
        zf.writestr("forecast_schedule.csv", forecast_df.to_csv(index=False))
        zf.writestr("DAX_Measures.txt", dax_spec)

    return zip_buf.getvalue()
