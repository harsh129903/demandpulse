import time
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.bi_reporter import (
    compute_executive_kpis,
    export_executive_workbook,
    generate_executive_brief,
)
from src.forecaster import run_demand_forecast
from src.generate_data import generate_sales_dataset
from src.sql_analytics import load_and_clean_sales, run_executive_sql_analytics

st.set_page_config(
    page_title="DemandPulse | Enterprise Sales Forecasting & BI",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(180deg, #0B1220 0%, #111C30 100%);
        color: #E2E8F0;
    }
    .dp-banner {
        background: linear-gradient(125deg, #13233C 0%, #1A365D 55%, #0F3D4C 100%);
        border: 1px solid #2B4C7E;
        border-radius: 16px;
        padding: 20px 24px;
        margin-bottom: 16px;
        box-shadow: 0 12px 28px rgba(0, 0, 0, 0.28);
    }
    .dp-badge {
        display: inline-block;
        background: rgba(56, 189, 248, 0.16);
        color: #7DD3FC;
        border: 1px solid rgba(125, 211, 252, 0.35);
        padding: 3px 12px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
    }
    .dp-title {
        font-size: 26px;
        font-weight: 700;
        color: #F8FAFC;
        margin: 8px 0 4px 0;
    }
    .dp-sub {
        color: #CBD5E1;
        font-size: 13.5px;
    }
    .kpi-tile {
        background: #152238;
        border: 1px solid #263B5E;
        border-radius: 14px;
        padding: 15px 16px;
    }
    .kpi-tile:hover {
        border-color: #38BDF8;
    }
    .kpi-head {
        color: #94A3B8;
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.6px;
    }
    .kpi-main {
        color: #F8FAFC;
        font-size: 23px;
        font-weight: 700;
        margin-top: 4px;
    }
    .kpi-foot {
        color: #6EE7B7;
        font-size: 12px;
        margin-top: 4px;
    }
    .brief-box {
        background: #152238;
        border-left: 4px solid #38BDF8;
        border-top: 1px solid #263B5E;
        border-right: 1px solid #263B5E;
        border-bottom: 1px solid #263B5E;
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 16px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def get_base_data():
    try:
        return load_and_clean_sales("data/sales_data.csv")
    except FileNotFoundError:
        generate_sales_dataset("data/sales_data.csv")
        return load_and_clean_sales("data/sales_data.csv")


clean_df, quality_report = get_base_data()

with st.sidebar:
    st.markdown("### 📈 DemandPulse BI Studio")
    gemini_key = st.text_input(
        "Gemini API Key (Optional)",
        type="password",
        placeholder="Paste key or leave blank",
        help="Generates executive commentary via Gemini 2.5 Flash; falls back cleanly to deterministic BI summary.",
    )
    st.divider()
    sel_region = st.selectbox(
        "Region Scope",
        ["All"] + sorted(clean_df["region"].unique().tolist()),
    )
    sel_category = st.selectbox(
        "Category Scope",
        ["All"] + sorted(clean_df["category"].unique().tolist()),
    )
    horizon_days = st.slider("Forecast Horizon (Days)", 14, 60, 30, 1)
    refresh_btn = st.button("Recompute BI & Forecast", type="primary", use_container_width=True)

scoped_df = clean_df.copy()
if sel_region != "All":
    scoped_df = scoped_df[scoped_df["region"] == sel_region]
if sel_category != "All":
    scoped_df = scoped_df[scoped_df["category"] == sel_category]

t0 = time.perf_counter()
analytics = run_executive_sql_analytics(scoped_df)
forecast_res = run_demand_forecast(
    clean_df,
    region=sel_region,
    category=sel_category,
    horizon_days=horizon_days,
    test_days=30,
)
kpis = compute_executive_kpis(scoped_df, forecast_res)
brief_out = generate_executive_brief(
    kpis,
    analytics["tables"]["monthly_mom_growth"],
    api_key=gemini_key,
)
excel_bytes = export_executive_workbook(
    kpis,
    analytics["tables"],
    forecast_res["forecast_df"],
    save_path="outputs/DemandPulse_Executive_BI_Report.xlsx",
)
runtime_sec = round(time.perf_counter() - t0, 2)

with st.sidebar:
    st.divider()
    st.download_button(
        label="⬇️ Export Executive Excel (.xlsx)",
        data=excel_bytes,
        file_name="DemandPulse_Executive_BI_Report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
    st.caption(f"Scope: {sel_region} | {sel_category} | {len(scoped_df):,} records")

st.markdown(
    f"""
    <div class="dp-banner">
        <span class="dp-badge">● LIVE BI &amp; FORECAST ENGINE &nbsp;|&nbsp; {runtime_sec}s &nbsp;|&nbsp; CHAMPION: {kpis['champion_model'].upper()} ({kpis['champion_mape']}% MAPE)</span>
        <div class="dp-title">DemandPulse — Sales Forecasting &amp; Executive BI System</div>
        <div class="dp-sub">
            DuckDB CTEs &amp; Window Analytics • Dual-Engine Forecasting (Holt-Winters vs. Gradient Boosting) • Automated Excel &amp; AI Executive Briefing
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    st.markdown(
        f"""<div class="kpi-tile"><div class="kpi-head">Total Revenue</div><div class="kpi-main">₹{kpis['total_revenue']:,.0f}</div><div class="kpi-foot">{kpis['total_units']:,} total units sold</div></div>""",
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        f"""<div class="kpi-tile"><div class="kpi-head">Net Profit &amp; Margin</div><div class="kpi-main">₹{kpis['total_profit']:,.0f}</div><div class="kpi-foot">{kpis['overall_margin_pct']}% net margin</div></div>""",
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        f"""<div class="kpi-tile"><div class="kpi-head">Promo Order Lift</div><div class="kpi-main">{kpis['promo_lift_pct']:+.2f}%</div><div class="kpi-foot">Top: {kpis['top_region']} • {kpis['top_category']}</div></div>""",
        unsafe_allow_html=True,
    )
with k4:
    st.markdown(
        f"""<div class="kpi-tile"><div class="kpi-head">{horizon_days}-Day Forecast</div><div class="kpi-main">₹{kpis['projected_30d_revenue']:,.0f}</div><div class="kpi-foot">{kpis['champion_model']}</div></div>""",
        unsafe_allow_html=True,
    )
with k5:
    st.markdown(
        f"""<div class="kpi-tile"><div class="kpi-head">Holdout MAPE</div><div class="kpi-main">{kpis['champion_mape']:.2f}%</div><div class="kpi-foot">30-day out-of-sample test</div></div>""",
        unsafe_allow_html=True,
    )

st.write("")

tab1, tab2, tab3, tab4 = st.tabs(
    [
        "📊 Executive Overview & Brief",
        "🔮 Demand Forecasting Studio",
        "🧮 SQL CTE & Window Analytics",
        "🧹 Data Hygiene & Ledger",
    ]
)

with tab1:
    st.markdown(
        f"""<div class="brief-box"><strong>Executive Commercial Briefing</strong> &nbsp;<code>{brief_out['mode']}</code><br><br>{brief_out['brief'].replace(chr(10), '<br>')}</div>""",
        unsafe_allow_html=True,
    )

    c_left, c_right = st.columns([1.2, 1])
    mom_df = analytics["tables"]["monthly_mom_growth"]

    with c_left:
        fig_mom = go.Figure()
        fig_mom.add_trace(
            go.Bar(
                x=mom_df["sales_month"],
                y=mom_df["monthly_revenue"],
                name="Monthly Revenue (₹)",
                marker_color="#38BDF8",
            )
        )
        fig_mom.add_trace(
            go.Scatter(
                x=mom_df["sales_month"],
                y=mom_df["monthly_profit"],
                name="Monthly Profit (₹)",
                mode="lines+markers",
                line=dict(color="#34D399", width=2.5),
            )
        )
        fig_mom.update_layout(
            title="Monthly Revenue & Profit Trajectory",
            template="plotly_dark",
            paper_bgcolor="#152238",
            plot_bgcolor="#152238",
            height=360,
            margin=dict(l=10, r=10, t=42, b=10),
        )
        st.plotly_chart(fig_mom, use_container_width=True)

    with c_right:
        roll_df = analytics["tables"]["daily_rolling_trends"].tail(180)
        fig_roll = go.Figure()
        fig_roll.add_trace(
            go.Scatter(
                x=roll_df["sales_date"],
                y=roll_df["rolling_7d_revenue"],
                name="7-Day Rolling Avg",
                line=dict(color="#38BDF8", width=2),
            )
        )
        fig_roll.add_trace(
            go.Scatter(
                x=roll_df["sales_date"],
                y=roll_df["rolling_30d_revenue"],
                name="30-Day Rolling Avg",
                line=dict(color="#F59E0B", width=2.5),
            )
        )
        fig_roll.update_layout(
            title="Rolling 7D vs. 30D Revenue Trend (SQL Window)",
            template="plotly_dark",
            paper_bgcolor="#152238",
            plot_bgcolor="#152238",
            height=360,
            margin=dict(l=10, r=10, t=42, b=10),
        )
        st.plotly_chart(fig_roll, use_container_width=True)

with tab2:
    m_hw = forecast_res["metrics"]["Holt-Winters"]
    m_gb = forecast_res["metrics"]["Gradient Boosting"]

    mc1, mc2, mc3 = st.columns(3)
    mc1.metric(
        "Holt-Winters (Statsmodels)",
        f"{m_hw['MAPE']:.2f}% MAPE",
        f"MAE ₹{m_hw['MAE']:,.0f} | RMSE ₹{m_hw['RMSE']:,.0f}",
    )
    mc2.metric(
        "Gradient Boosting (Scikit-learn)",
        f"{m_gb['MAPE']:.2f}% MAPE",
        f"MAE ₹{m_gb['MAE']:,.0f} | RMSE ₹{m_gb['RMSE']:,.0f}",
    )
    mc3.metric(
        "Selected Champion Engine",
        forecast_res["champion_model"],
        f"Horizon: {horizon_days} Days",
    )

    hist_tail = forecast_res["history_df"].tail(90)
    fc_df = forecast_res["forecast_df"]

    fig_fc = go.Figure()
    fig_fc.add_trace(
        go.Scatter(
            x=hist_tail["date"],
            y=hist_tail["actual_revenue"],
            name="Actual Historical Revenue",
            line=dict(color="#94A3B8", width=2),
        )
    )
    fig_fc.add_trace(
        go.Scatter(
            x=fc_df["date"],
            y=fc_df["upper_bound_95"],
            mode="lines",
            line=dict(width=0),
            showlegend=False,
        )
    )
    fig_fc.add_trace(
        go.Scatter(
            x=fc_df["date"],
            y=fc_df["lower_bound_95"],
            mode="lines",
            fill="tonexty",
            fillcolor="rgba(56, 189, 248, 0.16)",
            line=dict(width=0),
            name="95% Confidence Interval",
        )
    )
    fig_fc.add_trace(
        go.Scatter(
            x=fc_df["date"],
            y=fc_df["recommended_forecast"],
            name=f"Champion Forecast ({forecast_res['champion_model']})",
            line=dict(color="#34D399", width=3),
        )
    )
    fig_fc.add_trace(
        go.Scatter(
            x=fc_df["date"],
            y=fc_df["holt_winters_forecast"],
            name="Holt-Winters",
            line=dict(color="#38BDF8", width=1.5, dash="dot"),
        )
    )
    fig_fc.add_trace(
        go.Scatter(
            x=fc_df["date"],
            y=fc_df["gradient_boosting_forecast"],
            name="Gradient Boosting",
            line=dict(color="#F59E0B", width=1.5, dash="dash"),
        )
    )
    fig_fc.update_layout(
        title=f"{horizon_days}-Day Revenue Forecast with 95% Confidence Band",
        template="plotly_dark",
        paper_bgcolor="#152238",
        plot_bgcolor="#152238",
        height=390,
        margin=dict(l=10, r=10, t=42, b=10),
    )
    st.plotly_chart(fig_fc, use_container_width=True)

    b_left, b_right = st.columns([1.15, 1])
    with b_left:
        bt_df = forecast_res["backtest_df"]
        fig_bt = go.Figure()
        fig_bt.add_trace(go.Scatter(x=bt_df["date"], y=bt_df["actual_revenue"], name="Actual", line=dict(color="#F8FAFC", width=2.2)))
        fig_bt.add_trace(go.Scatter(x=bt_df["date"], y=bt_df["holt_winters_pred"], name="Holt-Winters", line=dict(color="#38BDF8", dash="dot")))
        fig_bt.add_trace(go.Scatter(x=bt_df["date"], y=bt_df["gradient_boosting_pred"], name="Gradient Boosting", line=dict(color="#34D399", dash="dash")))
        fig_bt.update_layout(
            title="30-Day Holdout Backtest Accuracy",
            template="plotly_dark",
            paper_bgcolor="#152238",
            plot_bgcolor="#152238",
            height=330,
            margin=dict(l=10, r=10, t=42, b=10),
        )
        st.plotly_chart(fig_bt, use_container_width=True)

    with b_right:
        st.markdown("##### Forecast Schedule")
        st.dataframe(fc_df, use_container_width=True, hide_index=True, height=280)
        st.download_button(
            "⬇️ Download Forecast CSV",
            data=fc_df.to_csv(index=False).encode("utf-8"),
            file_name="demandpulse_forecast.csv",
            mime="text/csv",
        )

with tab3:
    rank_df = analytics["tables"]["region_category_ranking"]
    promo_df = analytics["tables"]["channel_promo_lift"]

    s_l, s_r = st.columns([1.2, 1])
    with s_l:
        fig_rank = px.bar(
            rank_df,
            x="region",
            y="total_revenue",
            color="category",
            barmode="group",
            title="Revenue Contribution by Region & Category (DENSE_RANK)",
            labels={"total_revenue": "Total Revenue (₹)", "region": "Region"},
        )
        fig_rank.update_layout(
            template="plotly_dark",
            paper_bgcolor="#152238",
            plot_bgcolor="#152238",
            height=350,
            margin=dict(l=10, r=10, t=42, b=10),
        )
        st.plotly_chart(fig_rank, use_container_width=True)

    with s_r:
        fig_promo = px.bar(
            promo_df,
            x="channel",
            y="avg_order_revenue",
            color="campaign_type",
            barmode="group",
            title="Promotional vs. Regular Average Order Revenue by Channel",
            labels={"avg_order_revenue": "Avg Order Revenue (₹)", "channel": "Channel"},
            color_discrete_map={"Promotional": "#34D399", "Regular": "#64748B"},
        )
        fig_promo.update_layout(
            template="plotly_dark",
            paper_bgcolor="#152238",
            plot_bgcolor="#152238",
            height=350,
            margin=dict(l=10, r=10, t=42, b=10),
        )
        st.plotly_chart(fig_promo, use_container_width=True)

    st.markdown("##### Regional & Category Ranking Table (`DENSE_RANK` + Share %)")
    st.dataframe(rank_df, use_container_width=True, hide_index=True)

    with st.expander("Inspect DuckDB SQL Queries (CTEs & Window Functions)"):
        q_choice = st.selectbox("Select SQL Query", list(analytics["queries"].keys()))
        st.code(analytics["queries"][q_choice], language="sql")

with tab4:
    st.markdown("##### Automated Data Profiling & Hygiene Summary")
    q_items = pd.DataFrame(
        [{"Audit Metric": k.replace("_", " ").title(), "Value": str(v)} for k, v in quality_report.items()]
    )
    st.dataframe(q_items, use_container_width=True, hide_index=True)

    st.markdown("##### Cleaned Sales Ledger Preview (Latest 100 Rows)")
    st.dataframe(scoped_df.tail(100), use_container_width=True, hide_index=True)
