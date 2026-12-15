from src.bi_reporter import compute_executive_kpis, export_executive_workbook
from src.forecaster import run_demand_forecast
from src.sql_analytics import load_and_clean_sales, run_executive_sql_analytics


def test_demandpulse_sql_forecast_and_excel_export():
    df, report = load_and_clean_sales("data/sales_data.csv")
    assert report["remaining_nulls"] == 0
    assert len(df) > 10000

    analytics = run_executive_sql_analytics(df)
    assert "monthly_mom_growth" in analytics["tables"]
    assert "region_category_ranking" in analytics["tables"]

    forecast_res = run_demand_forecast(df, horizon_days=14, test_days=30)
    assert len(forecast_res["forecast_df"]) == 14
    assert forecast_res["champion_model"] in {"Holt-Winters", "Gradient Boosting"}

    kpis = compute_executive_kpis(df, forecast_res)
    wb_bytes = export_executive_workbook(kpis, analytics["tables"], forecast_res["forecast_df"], save_path=None)
    assert len(wb_bytes) > 2000
