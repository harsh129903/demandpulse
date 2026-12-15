# DemandPulse — Enterprise Sales Forecasting & Executive BI Studio

DemandPulse is an end-to-end commercial analytics, multi-model demand forecasting, and self-service BI platform built with Python, Pandas, DuckDB/PostgreSQL-compatible SQL, Statsmodels, Scikit-learn, FastAPI, Plotly, OpenPyXL, and Streamlit.

## Key Capabilities

- **Data Hygiene & Profiling (`src/sql_analytics.py`)**: Deduplicates multi-region sales logs, imputes missing discount and channel values, computes net margins, and logs data quality audit metrics.
- **SQL CTEs & Window Analytics (`src/sql_analytics.py`)**: Executes ANSI-compliant analytical SQL queries covering month-over-month (`LAG`) revenue growth, cumulative revenue, 7-day and 30-day rolling revenue averages, regional `DENSE_RANK` share, and promotional campaign lift.
- **Dual-Engine Demand Forecasting & Scenario Lab (`src/forecaster.py`, `app.py`)**: Evaluates Statsmodels Holt-Winters Exponential Smoothing against Scikit-learn Gradient Boosting on a strict 30-day out-of-sample holdout window (MAE, RMSE, MAPE), selects the champion forecaster with 95% confidence bounds, and supports interactive demand-shock scenario planning.
- **Read-Only AI Sales BI Copilot (`src/sales_copilot.py`)**: Translates plain-English commercial questions into validated read-only SQL queries (Gemini 2.5 Flash with deterministic fallback and DDL/DML regex guardrails) with automatic chart generation.
- **Executive Excel & Power BI Star-Schema Exports (`src/bi_reporter.py`)**: Generates a styled four-tab Excel workbook (`Executive_KPIs`, `Monthly_MoM_Growth`, `Region_Category_Rank`, `Demand_Forecast`) alongside a downloadable Power BI star-schema bundle (`fact_sales`, `dim_region`, `dim_segment`, `dim_calendar`, `DAX_Measures.txt`) and AI executive commercial briefings.
- **REST Forecasting Microservice (`api.py`, `Dockerfile`)**: Exposes FastAPI `/health` and `/forecast` endpoints for programmatic demand projections.

## Modeling Assumptions & Limitations

- **Seasonality & Lag Structure**: Holt-Winters assumes a 7-day weekly seasonal cycle (`seasonal_periods=7`) with additive trend, while Gradient Boosting relies on autoregressive lags (`lag_1`, `lag_7`, `lag_14`), rolling averages, and calendar indicators.
- **Temporal Validation**: Model selection uses a strict chronological 30-day holdout split without random shuffling to avoid data leakage.
- **Operational Limitations**: Sudden unannounced competitor promotions, supply-chain stockouts, or macroeconomic shocks are not observed in historical sales logs and should be modeled via the interactive Scenario Demand Shock control.

## Project Structure

- `app.py`: Interactive Streamlit and Plotly Executive BI studio
- `api.py`: FastAPI REST inference service for programmatic demand forecasting
- `Dockerfile`: Container specification for deployment
- `src/generate_data.py`: Synthetic multi-region, multi-channel sales dataset generator
- `src/sql_analytics.py`: Data cleaning and DuckDB/PostgreSQL CTE & window analytics
- `src/forecaster.py`: Holt-Winters and Gradient Boosting forecasting engine
- `src/sales_copilot.py`: Read-only natural-language SQL BI query assistant
- `src/bi_reporter.py`: KPI aggregation, executive briefing, Excel workbook, and Power BI star-schema export
- `tests/test_demandpulse.py`: Automated `pytest` verification suite
