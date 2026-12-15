# DemandPulse - Sales Forecasting & Executive BI System

DemandPulse is an end-to-end commercial analytics and demand forecasting application built with Python, DuckDB, Statsmodels, Scikit-learn, Plotly, OpenPyXL, and Streamlit. It transforms multi-region, multi-channel retail sales data into automated SQL window analytics, holdout-validated demand forecasts, executive commercial briefings, and formatted multi-sheet Excel reports.

## Key Capabilities

- Data Hygiene & Profiling (`src/sql_analytics.py`): Deduplicates records, imputes missing discount and channel values, computes net margin percentages, and logs row-level data quality audits.
- DuckDB SQL CTEs & Window Analytics (`src/sql_analytics.py`): Executes in-memory analytical SQL queries covering month-over-month (`LAG`) revenue growth, cumulative revenue, 7-day and 30-day rolling revenue averages, regional `DENSE_RANK` revenue share, and promotional campaign lift.
- Dual-Engine Demand Forecasting (`src/forecaster.py`): Evaluates Statsmodels Holt-Winters Exponential Smoothing against Scikit-learn Gradient Boosting on a 30-day out-of-sample holdout window using MAE, RMSE, and MAPE, automatically selecting the lower-MAPE champion model for multi-week forecasting with 95% confidence bounds.
- Executive BI Reporting & Briefing (`src/bi_reporter.py`): Exports a styled four-tab Excel workbook (`Executive_KPIs`, `Monthly_MoM_Growth`, `Region_Category_Rank`, `Demand_Forecast_30D`) and generates an executive summary via Gemini 2.5 Flash with an automatic deterministic fallback.
- Interactive BI Dashboard (`app.py`): Provides region/category scoping, forecast horizon controls, interactive Plotly visualizations, SQL query inspection, and one-click CSV/Excel downloads.

## Project Structure

- `app.py`: Streamlit and Plotly Executive BI dashboard
- `requirements.txt`: Python dependencies
- `data/sales_data.csv`: Multi-region, multi-category daily sales dataset
- `outputs/DemandPulse_Executive_BI_Report.xlsx`: Multi-sheet formatted BI workbook
- `src/generate_data.py`: Synthetic multi-channel sales data generator
- `src/sql_analytics.py`: Data cleaning and DuckDB CTE/window queries
- `src/forecaster.py`: Holt-Winters and Gradient Boosting forecasting engine
- `src/bi_reporter.py`: KPI aggregation, AI briefing, and Excel export

## Quickstart

1. Install dependencies: `pip install -r requirements.txt`
2. Generate dataset: `python -m src.generate_data`
3. Build Excel BI report: `python -m src.bi_reporter`
4. Launch dashboard: `streamlit run app.py`
