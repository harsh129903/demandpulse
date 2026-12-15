# DemandPulse — Sales Forecasting & Executive BI Studio

[![Live App](https://img.shields.io/badge/Live_Demo-DemandPulse-10B981?style=for-the-badge&logo=streamlit)](https://demandpulse-harsh.streamlit.app/)

**Live Interactive App:** https://demandpulse-harsh.streamlit.app/

DemandPulse is an end-to-end retail sales analytics, multi-model demand forecasting, and business intelligence application built with Python, Pandas, DuckDB/PostgreSQL-compatible SQL, Statsmodels, Scikit-learn, FastAPI, Plotly, OpenPyXL, and Streamlit.

## Key Capabilities

- **Data Hygiene & Profiling (`src/sql_analytics.py`)**: Cleans raw multi-region sales records, removes duplicates, imputes missing fields, computes profit margins, and logs data quality metrics.
- **SQL CTEs & Window Functions (`src/sql_analytics.py`)**: Runs analytical queries using Common Table Expressions (CTEs) and window functions (`LAG` for month-over-month revenue growth, rolling 7-day and 30-day revenue trends, and `DENSE_RANK` regional/category share) with DuckDB and PostgreSQL dialect views.
- **Time-Series & Regression Forecasting (`src/forecaster.py`, `app.py`)**: Benchmarks Statsmodels Holt-Winters Exponential Smoothing against Scikit-learn Gradient Boosting on a chronological 30-day holdout split using MAE, RMSE, and MAPE, selecting the best model with 95% confidence bounds, holdout residual diagnostics, and demand-shock scenario sliders.
- **Read-Only AI Sales BI Copilot (`src/sales_copilot.py`)**: Translates plain-English commercial questions into read-only SQL queries (Gemini 2.5 Flash with deterministic fallback and DDL/DML security guardrails) alongside automatic result charting.
- **Executive Excel, Power BI Star-Schema & REST API (`src/bi_reporter.py`, `api.py`, `Dockerfile`)**: Generates AI executive briefings, a formatted multi-sheet Excel workbook (`DemandPulse_Executive_BI_Report.xlsx`), a Power BI star-schema export bundle (`fact_sales`, `dim_region`, `dim_segment`, `dim_calendar`, `DAX_Measures.txt`), and a FastAPI `/health` and `/forecast` service.

## Modeling Assumptions & Limitations

- **Seasonality & Lag Structure**: Holt-Winters models a 7-day weekly seasonal pattern with additive trend, while Gradient Boosting uses historical lag features (`lag_1`, `lag_7`, `lag_14`), rolling averages, and calendar flags.
- **Holdout Evaluation**: Models are validated on a strict 30-day out-of-sample tail window without random shuffling to prevent data leakage.
- **Operational Limitations**: Sudden unannounced price wars, stockouts, or macro shocks are not captured in historical logs and should be tested via the Scenario Demand Shock control.

## Project Structure

- `app.py`: Streamlit and Plotly commercial BI and forecasting dashboard
- `api.py`: FastAPI REST microservice (`/health`, `/forecast`)
- `Dockerfile`: Container build configuration
- `src/generate_data.py`: Synthetic retail sales dataset generator
- `src/sql_analytics.py`: Data cleaning and SQL CTE / window analytics engine
- `src/forecaster.py`: Holt-Winters and Gradient Boosting forecasting module
- `src/sales_copilot.py`: Natural-language BI query assistant and read-only SQL guardrail
- `src/bi_reporter.py`: KPI calculation, executive brief generator, Excel workbook, and Power BI star-schema export
- `tests/test_demandpulse.py`: Automated `pytest` test suite

