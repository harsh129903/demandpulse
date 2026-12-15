from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field

from src.forecaster import run_demand_forecast
from src.generate_data import generate_sales_dataset
from src.sql_analytics import load_and_clean_sales

app = FastAPI(
    title="DemandPulse Forecasting & BI API",
    description="REST microservice for multi-region retail demand forecasting (Holt-Winters vs. Gradient Boosting).",
    version="2.0.0",
)


class ForecastRequest(BaseModel):
    region: str = Field(default="All")
    category: str = Field(default="All")
    horizon_days: int = Field(default=30, ge=7, le=90)
    demand_shock_pct: float = Field(default=0.0, ge=-50.0, le=100.0)


@app.get("/health")
def health():
    return {"status": "ok", "service": "DemandPulse Forecaster"}


@app.post("/forecast")
def generate_forecast(req: ForecastRequest):
    try:
        clean_df, _ = load_and_clean_sales("data/sales_data.csv")
    except FileNotFoundError:
        generate_sales_dataset("data/sales_data.csv")
        clean_df, _ = load_and_clean_sales("data/sales_data.csv")

    res = run_demand_forecast(
        clean_df,
        region=req.region,
        category=req.category,
        horizon_days=req.horizon_days,
        test_days=30,
    )
    mult = 1.0 + (req.demand_shock_pct / 100.0)
    fc = res["forecast_df"].copy()
    fc["recommended_forecast"] = (fc["recommended_forecast"] * mult).round(2)

    return {
        "region": req.region,
        "category": req.category,
        "champion_model": res["champion_model"],
        "metrics": res["metrics"],
        "projected_total_revenue": round(float(fc["recommended_forecast"].sum()), 2),
        "schedule": fc[["date", "recommended_forecast", "lower_bound_95", "upper_bound_95"]].to_dict(orient="records"),
    }
