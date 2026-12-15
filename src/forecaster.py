from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from src.sql_analytics import load_and_clean_sales


def _calc_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(root_mean_squared_error(y_true, y_pred))
    safe_true = np.where(y_true == 0, 1e-6, y_true)
    mape = float(np.mean(np.abs((y_true - y_pred) / safe_true)) * 100.0)
    return {
        "MAE": round(mae, 2),
        "RMSE": round(rmse, 2),
        "MAPE": round(mape, 2),
    }


def _build_ml_features(series: pd.Series, start_idx: int = 0) -> pd.DataFrame:
    df = pd.DataFrame({"y": series.values}, index=series.index)
    df["t_idx"] = np.arange(start_idx, start_idx + len(df))
    df["dow"] = df.index.dayofweek
    df["dom"] = df.index.day
    df["month"] = df.index.month
    df["is_weekend"] = (df["dow"] >= 5).astype(int)
    df["is_festive"] = df["month"].isin([10, 11, 12]).astype(int)
    df["lag_1"] = df["y"].shift(1)
    df["lag_7"] = df["y"].shift(7)
    df["lag_14"] = df["y"].shift(14)
    df["roll_7"] = df["y"].shift(1).rolling(7).mean()
    df["roll_14"] = df["y"].shift(1).rolling(14).mean()
    return df


ML_COLS = [
    "t_idx",
    "dow",
    "dom",
    "month",
    "is_weekend",
    "is_festive",
    "lag_1",
    "lag_7",
    "lag_14",
    "roll_7",
    "roll_14",
]


def _recursive_gb_forecast(
    model: GradientBoostingRegressor,
    history: pd.Series,
    horizon: int,
) -> np.ndarray:
    values = list(history.values.astype(float))
    last_date = history.index[-1]
    base_len = len(values)
    preds: list[float] = []

    for step in range(1, horizon + 1):
        fut_date = last_date + pd.Timedelta(days=step)
        t_idx = base_len + step - 1
        dow = fut_date.dayofweek
        dom = fut_date.day
        month = fut_date.month
        is_weekend = int(dow >= 5)
        is_festive = int(month in (10, 11, 12))

        lag_1 = values[-1]
        lag_7 = values[-7] if len(values) >= 7 else lag_1
        lag_14 = values[-14] if len(values) >= 14 else lag_7
        roll_7 = float(np.mean(values[-7:]))
        roll_14 = float(np.mean(values[-14:]))

        row = np.array(
            [[t_idx, dow, dom, month, is_weekend, is_festive, lag_1, lag_7, lag_14, roll_7, roll_14]]
        )
        pred_val = max(0.0, float(model.predict(row)[0]))
        preds.append(pred_val)
        values.append(pred_val)

    return np.array(preds)


def run_demand_forecast(
    df: pd.DataFrame,
    region: str = "All",
    category: str = "All",
    horizon_days: int = 30,
    test_days: int = 30,
) -> dict[str, Any]:
    filtered = df.copy()
    if region != "All":
        filtered = filtered[filtered["region"] == region]
    if category != "All":
        filtered = filtered[filtered["category"] == category]

    daily = (
        filtered.groupby("date")["revenue"]
        .sum()
        .asfreq("D")
        .interpolate(method="linear")
        .bfill()
    )

    train_series = daily.iloc[:-test_days]
    test_series = daily.iloc[-test_days:]

    hw_val_model = ExponentialSmoothing(
        train_series,
        trend="add",
        seasonal="add",
        seasonal_periods=7,
    ).fit(optimized=True)
    hw_val_pred = np.maximum(0.0, hw_val_model.forecast(test_days).values)
    hw_metrics = _calc_metrics(test_series.values, hw_val_pred)

    train_feat = _build_ml_features(train_series).dropna()
    gb_val_model = GradientBoostingRegressor(
        n_estimators=220,
        learning_rate=0.05,
        max_depth=4,
        subsample=0.85,
        random_state=42,
    )
    gb_val_model.fit(train_feat[ML_COLS], train_feat["y"])
    gb_val_pred = _recursive_gb_forecast(gb_val_model, train_series, test_days)
    gb_metrics = _calc_metrics(test_series.values, gb_val_pred)

    hw_full_model = ExponentialSmoothing(
        daily,
        trend="add",
        seasonal="add",
        seasonal_periods=7,
    ).fit(optimized=True)
    hw_future = np.maximum(0.0, hw_full_model.forecast(horizon_days).values)
    resid_std = float(np.std(daily.values - hw_full_model.fittedvalues.values))

    full_feat = _build_ml_features(daily).dropna()
    gb_full_model = GradientBoostingRegressor(
        n_estimators=220,
        learning_rate=0.05,
        max_depth=4,
        subsample=0.85,
        random_state=42,
    )
    gb_full_model.fit(full_feat[ML_COLS], full_feat["y"])
    gb_future = _recursive_gb_forecast(gb_full_model, daily, horizon_days)

    champion = (
        "Gradient Boosting"
        if gb_metrics["MAPE"] <= hw_metrics["MAPE"]
        else "Holt-Winters"
    )
    primary_future = gb_future if champion == "Gradient Boosting" else hw_future

    future_dates = pd.date_range(
        start=daily.index[-1] + pd.Timedelta(days=1),
        periods=horizon_days,
        freq="D",
    )

    backtest_df = pd.DataFrame(
        {
            "date": test_series.index,
            "actual_revenue": np.round(test_series.values, 2),
            "holt_winters_pred": np.round(hw_val_pred, 2),
            "gradient_boosting_pred": np.round(gb_val_pred, 2),
        }
    )

    forecast_df = pd.DataFrame(
        {
            "date": future_dates,
            "holt_winters_forecast": np.round(hw_future, 2),
            "gradient_boosting_forecast": np.round(gb_future, 2),
            "recommended_forecast": np.round(primary_future, 2),
            "lower_bound_95": np.round(np.maximum(0.0, primary_future - 1.96 * resid_std), 2),
            "upper_bound_95": np.round(primary_future + 1.96 * resid_std, 2),
        }
    )

    return {
        "history_df": daily.reset_index().rename(columns={"revenue": "actual_revenue"}),
        "backtest_df": backtest_df,
        "forecast_df": forecast_df,
        "metrics": {
            "Holt-Winters": hw_metrics,
            "Gradient Boosting": gb_metrics,
        },
        "champion_model": champion,
    }


def main() -> None:
    clean_df, _ = load_and_clean_sales()
    res = run_demand_forecast(clean_df)

    print("=== DemandPulse Forecasting Validation (30-Day Holdout) ===")
    for model_name, m in res["metrics"].items():
        print(f"{model_name}: MAE=₹{m['MAE']:,.2f} | RMSE=₹{m['RMSE']:,.2f} | MAPE={m['MAPE']:.2f}%")
    print(f"Champion Model: {res['champion_model']}")

    print("\n--- Next 7 Days Forecast ---")
    print(res["forecast_df"].head(7).to_string(index=False))


if __name__ == "__main__":
    main()
