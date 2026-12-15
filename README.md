# DemandPulse — Enterprise Sales Forecasting & Executive BI System

DemandPulse is an end-to-end commercial analytics, demand forecasting, and self-service BI application built with Python, DuckDB, Statsmodels, Scikit-learn, Plotly, OpenPyXL, and Streamlit.

## Key Capabilities

- **Data Hygiene & Profiling (`src/sql_analytics.py`)**: Deduplicates multi-region sales logs, imputes missing discount and channel fields, calculates net margins, and tracks data quality audit metrics.
- **DuckDB SQL CTEs & Window Analytics (`src/sql_analytics.py`)**: Executes in-memory analytical SQL queries covering month-over-month (`LAG`) revenue growth, cumulative revenue, 7-day and 30-day rolling revenue averages, regional `DENSE_RANK` revenue share, and promotional campaign lift.
- **Dual-Engine Demand Forecasting & Scenario Simulator (`src/forecaster.py`, `app.py`)**: Evaluates Statsmodels Holt-Winters Exponential Smoothing against Scikit-learn Gradient Boosting on a 30-day holdout window (MAE, RMSE, MAPE), selects the champion model for multi-week forecasting with 95% confidence bounds, and supports interactive demand-shock scenario planning and unit reorder estimation.
- **Read-Only AI Sales BI Copilot (`src/sales_copilot.py`)**: Translates plain-English commercial questions into validated read-only DuckDB SQL queries (Gemini 2.5 Flash with deterministic fallback and DDL/DML regex guardrails).
- **Executive BI Reporting (`src/bi_reporter.py`)**: Generates a styled four-tab Excel workbook (`Executive_KPIs`, `Monthly_MoM_Growth`, `Region_Category_Rank`, `Demand_Forecast_30D`) alongside an AI executive commercial briefing.

## Project Structure

- `app.py`: Interactive Streamlit and Plotly Executive BI dashboard
- `src/generate_data.py`: Synthetic multi-region, multi-channel sales dataset generator
- `src/sql_analytics.py`: Data cleaning and DuckDB CTE/window analytics
- `src/forecaster.py`: Holt-Winters and Gradient Boosting forecasting engine
- `src/sales_copilot.py`: Read-only natural-language DuckDB BI query assistant
- `src/bi_reporter.py`: KPI aggregation, executive briefing, and styled Excel workbook export
- `tests/test_demandpulse.py`: Automated verification test suite
