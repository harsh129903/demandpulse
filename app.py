import time
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.bi_reporter import (
    build_powerbi_star_schema_zip,
    compute_executive_kpis,
    export_executive_workbook,
    generate_executive_brief,
)
from src.forecaster import run_demand_forecast
from src.generate_data import generate_sales_dataset
from src.sales_copilot import answer_sales_question, validate_read_only_sql
from src.sql_analytics import load_and_clean_sales, run_executive_sql_analytics

st.set_page_config(
    page_title="DemandPulse | Commercial Forecasting & BI Studio",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    #MainMenu, footer {visibility: hidden;}
    header[data-testid="stHeader"] {
        background: rgba(4, 7, 17, 0.65);
        backdrop-filter: blur(14px);
    }

    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: #050814; }
    ::-webkit-scrollbar-thumb { background: rgba(56, 189, 248, 0.28); border-radius: 99px; }

    .stApp {
        background:
            radial-gradient(1000px 460px at 8% -8%, rgba(14, 165, 233, 0.18), transparent 60%),
            radial-gradient(850px 420px at 94% -4%, rgba(16, 185, 129, 0.13), transparent 55%),
            radial-gradient(600px 300px at 50% 100%, rgba(99, 102, 241, 0.08), transparent 60%),
            #040814;
        color: #E2E8F0;
    }

    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #060B19 0%, #091126 100%);
        border-right: 1px solid rgba(148, 163, 184, 0.10);
    }

    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #0284C7 0%, #0EA5E9 50%, #10B981 100%);
        color: #FFFFFF;
        border: none;
        border-radius: 10px;
        font-weight: 600;
        box-shadow: 0 8px 20px -6px rgba(14, 165, 233, 0.55);
        transition: all 0.2s ease;
    }
    div.stButton > button[kind="primary"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 12px 24px -6px rgba(16, 185, 129, 0.65);
    }

    div.stDownloadButton > button {
        background: rgba(15, 23, 42, 0.85);
        color: #E2E8F0;
        border: 1px solid rgba(56, 189, 248, 0.30);
        border-radius: 10px;
        font-weight: 500;
        transition: all 0.2s ease;
    }
    div.stDownloadButton > button:hover {
        border-color: #38BDF8;
        background: rgba(14, 165, 233, 0.14);
        color: #FFFFFF;
    }

    .dp-hero {
        position: relative;
        background: linear-gradient(135deg, rgba(13, 21, 40, 0.90) 0%, rgba(15, 31, 61, 0.86) 55%, rgba(10, 38, 54, 0.90) 100%);
        backdrop-filter: blur(20px);
        border: 1px solid rgba(56, 189, 248, 0.26);
        border-radius: 20px;
        padding: 24px 28px;
        margin-bottom: 20px;
        box-shadow:
            0 24px 48px -16px rgba(0, 0, 0, 0.82),
            inset 0 1px 0 rgba(255, 255, 255, 0.12);
    }

    .dp-top-bar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        margin-bottom: 12px;
    }

    @keyframes pulseDot {
        0% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.7); }
        70% { box-shadow: 0 0 0 7px rgba(52, 211, 153, 0); }
        100% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0); }
    }

    .live-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #34D399;
        display: inline-block;
        animation: pulseDot 2s infinite;
    }

    .chip-live {
        display: inline-flex;
        align-items: center;
        gap: 9px;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(52, 211, 153, 0.36);
        color: #6EE7B7;
        padding: 5px 14px;
        border-radius: 999px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11.5px;
        font-weight: 600;
    }

    .chip-scope {
        font-family: 'JetBrains Mono', monospace;
        font-size: 11.5px;
        color: #BAE6FD;
        background: rgba(2, 132, 199, 0.14);
        border: 1px solid rgba(56, 189, 248, 0.28);
        padding: 5px 14px;
        border-radius: 999px;
    }

    .dp-h1 {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 30px;
        font-weight: 800;
        letter-spacing: -0.6px;
        background: linear-gradient(95deg, #FFFFFF 0%, #BAE6FD 52%, #6EE7B7 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0 0 6px 0;
    }

    .dp-sub {
        color: #94A3B8;
        font-size: 13.5px;
    }

    .bento-kpi {
        background: linear-gradient(180deg, rgba(15, 24, 46, 0.92) 0%, rgba(9, 15, 31, 0.96) 100%);
        border: 1px solid rgba(148, 163, 184, 0.13);
        border-radius: 18px;
        padding: 18px 20px;
        box-shadow: 0 14px 30px -14px rgba(0, 0, 0, 0.75), inset 0 1px 0 rgba(255, 255, 255, 0.08);
        transition: transform 0.22s ease, border-color 0.22s ease;
    }

    .bento-kpi:hover {
        transform: translateY(-3px);
        border-color: rgba(56, 189, 248, 0.48);
    }

    .bento-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 8px;
    }

    .bento-lbl {
        color: #94A3B8;
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.85px;
    }

    .bento-tag {
        font-family: 'JetBrains Mono', monospace;
        font-size: 10.5px;
        padding: 2px 8px;
        border-radius: 6px;
        font-weight: 600;
    }

    .tag-cyan { background: rgba(56,189,248,0.14); color: #38BDF8; }
    .tag-emerald { background: rgba(16,185,129,0.15); color: #34D399; }
    .tag-amber { background: rgba(245,158,11,0.15); color: #FBBF24; }
    .tag-violet { background: rgba(167,139,250,0.15); color: #C4B5FD; }
    .tag-rose { background: rgba(244,63,94,0.15); color: #FB7185; }

    .bento-val {
        font-family: 'JetBrains Mono', monospace;
        color: #F8FAFC;
        font-size: 24px;
        font-weight: 700;
        letter-spacing: -0.5px;
        margin-bottom: 8px;
    }

    .bento-bar-bg {
        width: 100%;
        height: 4px;
        background: rgba(148, 163, 184, 0.14);
        border-radius: 99px;
        overflow: hidden;
        margin-bottom: 8px;
    }

    .bento-bar-fill {
        height: 100%;
        border-radius: 99px;
    }

    .bento-foot {
        color: #94A3B8;
        font-size: 12px;
    }

    .brief-glass {
        background: rgba(12, 19, 38, 0.82);
        border-left: 4px solid #38BDF8;
        border-top: 1px solid rgba(148, 163, 184, 0.14);
        border-right: 1px solid rgba(148, 163, 184, 0.14);
        border-bottom: 1px solid rgba(148, 163, 184, 0.14);
        border-radius: 16px;
        padding: 18px 22px;
        margin-bottom: 18px;
        box-shadow: 0 12px 26px -14px rgba(0, 0, 0, 0.7);
    }

    .glass-panel {
        background: rgba(12, 19, 38, 0.78);
        border: 1px solid rgba(148, 163, 184, 0.13);
        border-radius: 18px;
        padding: 18px 20px;
        box-shadow: 0 14px 30px -16px rgba(0, 0, 0, 0.75);
    }

    div[data-baseweb="tab-list"] {
        background: rgba(10, 16, 32, 0.85);
        border: 1px solid rgba(148, 163, 184, 0.14);
        border-radius: 14px;
        padding: 6px;
        gap: 6px;
    }

    button[data-baseweb="tab"] {
        border-radius: 10px !important;
        padding: 9px 16px !important;
        font-weight: 600 !important;
        font-size: 13px !important;
        color: #94A3B8 !important;
    }

    button[data-baseweb="tab"][aria-selected="true"] {
        background: linear-gradient(135deg, rgba(14, 165, 233, 0.22), rgba(16, 185, 129, 0.18)) !important;
        color: #F8FAFC !important;
        border: 1px solid rgba(56, 189, 248, 0.35) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def style_plotly(fig: go.Figure, title: str, height: int = 345) -> go.Figure:
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(family="Plus Jakarta Sans, sans-serif", size=15, color="#F1F5F9"),
            x=0.015,
        ),
        template="plotly_dark",
        paper_bgcolor="rgba(12, 19, 38, 0.78)",
        plot_bgcolor="rgba(0, 0, 0, 0)",
        font=dict(family="Inter, sans-serif", color="#CBD5E1", size=12),
        height=height,
        margin=dict(l=14, r=14, t=48, b=14),
        xaxis=dict(gridcolor="rgba(148, 163, 184, 0.09)", zeroline=False),
        yaxis=dict(gridcolor="rgba(148, 163, 184, 0.09)", zeroline=False),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=11.5)),
    )
    return fig


def adapt_sql_dialect(sql_text: str, dialect: str) -> str:
    if dialect == "PostgreSQL":
        pg_sql = sql_text.replace("STRFTIME('%Y-%m', date)", "TO_CHAR(date::DATE, 'YYYY-MM')")
        pg_sql = pg_sql.replace("CAST(date AS DATE)", "date::DATE")
        return f"-- PostgreSQL 16 Compatible Dialect\n{pg_sql}"
    return f"-- DuckDB In-Memory Analytical Dialect\n{sql_text}"


@st.cache_data(show_spinner=False)
def get_base_data():
    try:
        return load_and_clean_sales("data/sales_data.csv")
    except FileNotFoundError:
        generate_sales_dataset("data/sales_data.csv")
        return load_and_clean_sales("data/sales_data.csv")


default_clean_df, default_quality_report = get_base_data()

with st.sidebar:
    st.markdown("## 📈 DemandPulse")
    st.caption("Commercial Forecasting & BI Studio")
    gemini_key = st.text_input(
        "Gemini API Key (Optional)",
        type="password",
        placeholder="Paste key or leave blank",
        help="Enables Gemini 2.5 Flash for BI briefings & NL-to-SQL; falls back cleanly to deterministic engines.",
    )
    st.divider()
    active_df = st.session_state.get("custom_sales_df", default_clean_df)
    active_quality = st.session_state.get("custom_quality_report", default_quality_report)

    sel_region = st.selectbox("Region Scope", ["All"] + sorted(active_df["region"].unique().tolist()))
    sel_category = st.selectbox("Category Scope", ["All"] + sorted(active_df["category"].unique().tolist()))
    horizon_days = st.slider("Forecast Horizon (Days)", 14, 60, 30, 1)
    demand_shock_pct = st.slider("Scenario Demand Shock (%)", -15, 30, 0, 5)
    st.button("Recompute BI & Forecast", type="primary", use_container_width=True)

scoped_df = active_df.copy()
if sel_region != "All":
    scoped_df = scoped_df[scoped_df["region"] == sel_region]
if sel_category != "All":
    scoped_df = scoped_df[scoped_df["category"] == sel_category]

t0 = time.perf_counter()
analytics = run_executive_sql_analytics(scoped_df)
forecast_res = run_demand_forecast(
    active_df,
    region=sel_region,
    category=sel_category,
    horizon_days=horizon_days,
    test_days=30,
)
kpis = compute_executive_kpis(scoped_df, forecast_res)

shock_mult = 1.0 + (demand_shock_pct / 100.0)
sim_forecast_df = forecast_res["forecast_df"].copy()
for col in ["holt_winters_forecast", "gradient_boosting_forecast", "recommended_forecast", "lower_bound_95", "upper_bound_95"]:
    sim_forecast_df[col] = (sim_forecast_df[col] * shock_mult).round(2)

sim_revenue = float(sim_forecast_df["recommended_forecast"].sum())
avg_price = float(scoped_df["unit_price"].mean()) if len(scoped_df) and scoped_df["unit_price"].mean() > 0 else 1000.0
est_reorder_units = int(round(sim_revenue / avg_price))

brief_out = generate_executive_brief(
    kpis,
    analytics["tables"]["monthly_mom_growth"],
    api_key=gemini_key,
)
excel_bytes = export_executive_workbook(
    kpis,
    analytics["tables"],
    sim_forecast_df,
    save_path="outputs/DemandPulse_Executive_BI_Report.xlsx",
)
pbi_zip_bytes = build_powerbi_star_schema_zip(scoped_df, sim_forecast_df, kpis)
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
    st.download_button(
        label="⬇️ Export Power BI Star-Schema (.zip)",
        data=pbi_zip_bytes,
        file_name="DemandPulse_PowerBI_StarSchema.zip",
        mime="application/zip",
        use_container_width=True,
    )
    st.markdown(
        f"""
        <div style="background: rgba(12,19,38,0.82); border: 1px solid rgba(148,163,184,0.15); border-radius: 12px; padding: 12px; margin-top: 10px; font-size: 11.5px; color: #94A3B8;">
            <div style="color: #F8FAFC; font-weight: 700; margin-bottom: 4px;">BI &amp; API Artifacts</div>
            <div>Scope: <code>{sel_region} / {sel_category}</code></div>
            <div>Records: <code>{len(scoped_df):,}</code></div>
            <div>REST API: <code>uvicorn api:app</code></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    f"""
    <div class="dp-hero">
        <div class="dp-top-bar">
            <span class="chip-live"><span class="live-dot"></span> BI &amp; FORECAST ACTIVE • {runtime_sec}s • CHAMPION: {kpis['champion_model'].upper()} ({kpis['champion_mape']}% MAPE)</span>
            <span class="chip-scope">SCENARIO: {demand_shock_pct:+d}% &nbsp;•&nbsp; DUCKDB / POSTGRESQL SQL ENGINE</span>
        </div>
        <div class="dp-h1">DemandPulse — Sales Forecasting &amp; Executive BI Studio</div>
        <div class="dp-sub">
            DuckDB &amp; PostgreSQL Window Analytics • Dual-Engine Forecasting (Holt-Winters vs. Gradient Boosting) • Residual Diagnostics • AI SQL Copilot • Power BI &amp; Excel Exports
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

margin_bar = min(100, max(10, int(round(kpis["overall_margin_pct"] * 2.5))))
acc_bar = min(100, max(15, int(round(100 - kpis["champion_mape"]))))

k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    st.markdown(
        f"""
        <div class="bento-kpi">
            <div class="bento-top"><span class="bento-lbl">Gross Revenue</span><span class="bento-tag tag-cyan">VERIFIED</span></div>
            <div class="bento-val">₹{kpis['total_revenue']:,.0f}</div>
            <div class="bento-bar-bg"><div class="bento-bar-fill" style="width:94%; background:linear-gradient(90deg,#0284C7,#38BDF8);"></div></div>
            <div class="bento-foot">{kpis['total_units']:,} total units sold</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        f"""
        <div class="bento-kpi">
            <div class="bento-top"><span class="bento-lbl">Net Profit</span><span class="bento-tag tag-emerald">{kpis['overall_margin_pct']}% MARGIN</span></div>
            <div class="bento-val">₹{kpis['total_profit']:,.0f}</div>
            <div class="bento-bar-bg"><div class="bento-bar-fill" style="width:{margin_bar}%; background:linear-gradient(90deg,#059669,#34D399);"></div></div>
            <div class="bento-foot">Top: {kpis['top_region']} • {kpis['top_category']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        f"""
        <div class="bento-kpi">
            <div class="bento-top"><span class="bento-lbl">Promo Order Lift</span><span class="bento-tag tag-amber">CAMPAIGN</span></div>
            <div class="bento-val">{kpis['promo_lift_pct']:+.2f}%</div>
            <div class="bento-bar-bg"><div class="bento-bar-fill" style="width:76%; background:linear-gradient(90deg,#D97706,#FBBF24);"></div></div>
            <div class="bento-foot">Promotional vs. regular orders</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k4:
    st.markdown(
        f"""
        <div class="bento-kpi">
            <div class="bento-top"><span class="bento-lbl">{horizon_days}D Scenario Rev</span><span class="bento-tag tag-violet">{demand_shock_pct:+d}% SHOCK</span></div>
            <div class="bento-val">₹{sim_revenue:,.0f}</div>
            <div class="bento-bar-bg"><div class="bento-bar-fill" style="width:86%; background:linear-gradient(90deg,#7C3AED,#A78BFA);"></div></div>
            <div class="bento-foot">Est. {est_reorder_units:,} units reorder</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k5:
    st.markdown(
        f"""
        <div class="bento-kpi">
            <div class="bento-top"><span class="bento-lbl">Holdout MAPE</span><span class="bento-tag tag-rose">30D TEST</span></div>
            <div class="bento-val">{kpis['champion_mape']:.2f}%</div>
            <div class="bento-bar-bg"><div class="bento-bar-fill" style="width:{acc_bar}%; background:linear-gradient(90deg,#E11D48,#FB7185);"></div></div>
            <div class="bento-foot">{kpis['champion_model']} champion</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.write("")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        "📊 Executive Overview & Brief",
        "🔮 Forecasting, Residuals & Assumptions",
        "🧮 SQL CTE, Heatmap & Window Analytics",
        "💬 AI Sales BI Copilot",
        "🧹 Data Hygiene, Upload & Power BI",
    ]
)

with tab1:
    st.markdown(
        f"""<div class="brief-glass"><strong>Executive Commercial Briefing</strong> &nbsp;<code>{brief_out['mode']}</code><br><br>{brief_out['brief'].replace(chr(10), '<br>')}</div>""",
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
        st.plotly_chart(style_plotly(fig_mom, "Monthly Revenue & Net Profit Trajectory", 355), use_container_width=True)

    with c_right:
        sb_df = (
            scoped_df.groupby(["region", "category", "channel"], as_index=False)["revenue"]
            .sum()
        )
        fig_sb = px.sunburst(
            sb_df,
            path=["region", "category", "channel"],
            values="revenue",
            color="revenue",
            color_continuous_scale=["#0284C7", "#10B981", "#38BDF8"],
        )
        st.plotly_chart(style_plotly(fig_sb, "Hierarchical Revenue Share (Region → Category → Channel)", 355), use_container_width=True)

    r_l, r_r = st.columns([1.15, 1])
    with r_l:
        roll_df = analytics["tables"]["daily_rolling_trends"].tail(180).copy()
        mean_r = roll_df["rolling_30d_revenue"].mean()
        std_r = roll_df["rolling_30d_revenue"].std() or 1.0
        roll_df["surge_flag"] = np.where(
            roll_df["rolling_30d_revenue"] > mean_r + 1.1 * std_r,
            "High Surge",
            "Normal",
        )
        fig_roll = go.Figure()
        fig_roll.add_trace(
            go.Scatter(
                x=roll_df["sales_date"],
                y=roll_df["rolling_7d_revenue"],
                name="7-Day Rolling Avg",
                line=dict(color="#38BDF8", width=2, shape="spline"),
            )
        )
        fig_roll.add_trace(
            go.Scatter(
                x=roll_df["sales_date"],
                y=roll_df["rolling_30d_revenue"],
                name="30-Day Rolling Avg",
                line=dict(color="#F59E0B", width=2.5, shape="spline"),
            )
        )
        surges = roll_df[roll_df["surge_flag"] == "High Surge"]
        if len(surges) > 0:
            fig_roll.add_trace(
                go.Scatter(
                    x=surges["sales_date"],
                    y=surges["rolling_30d_revenue"],
                    mode="markers",
                    name="Demand Surge",
                    marker=dict(color="#34D399", size=7),
                )
            )
        st.plotly_chart(style_plotly(fig_roll, "Rolling 7D vs. 30D Revenue & Surge Detection", 315), use_container_width=True)

    with r_r:
        mom_valid = mom_df.dropna(subset=["mom_growth_pct"])
        if len(mom_valid) > 0:
            fig_g = px.bar(
                mom_valid,
                x="sales_month",
                y="mom_growth_pct",
                color="mom_growth_pct",
                color_continuous_scale=["#FB7185", "#38BDF8", "#34D399"],
                labels={"sales_month": "Month", "mom_growth_pct": "MoM Growth (%)"},
            )
            st.plotly_chart(style_plotly(fig_g, "Month-over-Month (MoM) Growth % (SQL LAG Window)", 315), use_container_width=True)

with tab2:
    m_hw = forecast_res["metrics"]["Holt-Winters"]
    m_gb = forecast_res["metrics"]["Gradient Boosting"]

    mc1, mc2, mc3 = st.columns(3)
    mc1.metric("Holt-Winters (Statsmodels)", f"{m_hw['MAPE']:.2f}% MAPE", f"MAE ₹{m_hw['MAE']:,.0f} | RMSE ₹{m_hw['RMSE']:,.0f}")
    mc2.metric("Gradient Boosting (Scikit-learn)", f"{m_gb['MAPE']:.2f}% MAPE", f"MAE ₹{m_gb['MAE']:,.0f} | RMSE ₹{m_gb['RMSE']:,.0f}")
    mc3.metric("Selected Champion Engine", forecast_res["champion_model"], f"Scenario Adj: {demand_shock_pct:+d}%")

    hist_tail = forecast_res["history_df"].tail(90)
    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(x=hist_tail["date"], y=hist_tail["actual_revenue"], name="Actual Historical Revenue", line=dict(color="#94A3B8", width=2)))
    fig_fc.add_trace(go.Scatter(x=sim_forecast_df["date"], y=sim_forecast_df["upper_bound_95"], mode="lines", line=dict(width=0), showlegend=False))
    fig_fc.add_trace(go.Scatter(x=sim_forecast_df["date"], y=sim_forecast_df["lower_bound_95"], mode="lines", fill="tonexty", fillcolor="rgba(56, 189, 248, 0.16)", line=dict(width=0), name="95% Confidence Interval"))
    fig_fc.add_trace(go.Scatter(x=sim_forecast_df["date"], y=sim_forecast_df["recommended_forecast"], name=f"Scenario Forecast ({forecast_res['champion_model']}, {demand_shock_pct:+d}%)", line=dict(color="#34D399", width=3)))
    fig_fc.add_trace(go.Scatter(x=sim_forecast_df["date"], y=sim_forecast_df["holt_winters_forecast"], name="Holt-Winters", line=dict(color="#38BDF8", width=1.5, dash="dot")))
    fig_fc.add_trace(go.Scatter(x=sim_forecast_df["date"], y=sim_forecast_df["gradient_boosting_forecast"], name="Gradient Boosting", line=dict(color="#F59E0B", width=1.5, dash="dash")))
    st.plotly_chart(style_plotly(fig_fc, f"{horizon_days}-Day Revenue Forecast ({demand_shock_pct:+d}% Scenario) with 95% Interval", 380), use_container_width=True)

    b_left, b_mid, b_right = st.columns([1.1, 0.9, 1.1])
    bt_df = forecast_res["backtest_df"].copy()
    champ_col = "holt_winters_pred" if forecast_res["champion_model"] == "Holt-Winters" else "gradient_boosting_pred"
    bt_df["residual"] = bt_df["actual_revenue"] - bt_df[champ_col]

    with b_left:
        fig_bt = go.Figure()
        fig_bt.add_trace(go.Scatter(x=bt_df["date"], y=bt_df["actual_revenue"], name="Actual", line=dict(color="#F8FAFC", width=2.2)))
        fig_bt.add_trace(go.Scatter(x=bt_df["date"], y=bt_df["holt_winters_pred"], name="Holt-Winters", line=dict(color="#38BDF8", dash="dot")))
        fig_bt.add_trace(go.Scatter(x=bt_df["date"], y=bt_df["gradient_boosting_pred"], name="Gradient Boosting", line=dict(color="#34D399", dash="dash")))
        st.plotly_chart(style_plotly(fig_bt, "30-Day Holdout Backtest", 335), use_container_width=True)

    with b_mid:
        fig_res = px.histogram(
            bt_df,
            x="residual",
            nbins=14,
            color_discrete_sequence=["#38BDF8"],
            labels={"residual": "Residual Error (Actual - Pred ₹)"},
        )
        fig_res.add_vline(x=0, line_dash="dash", line_color="#34D399")
        st.plotly_chart(style_plotly(fig_res, "Holdout Residual Error Distribution", 335), use_container_width=True)

    with b_right:
        st.markdown('<div class="glass-panel">', unsafe_allow_html=True)
        st.markdown("##### Explicit Modeling Assumptions & Limitations")
        assumptions_df = pd.DataFrame(
            [
                {"Dimension": "Seasonality Cycle", "Specification": "7-day weekly seasonality (`seasonal_periods=7`) with additive trend in Holt-Winters."},
                {"Dimension": "Autoregressive Features", "Specification": "Gradient Boosting uses `lag_1`, `lag_7`, `lag_14`, `rolling_7d`, `rolling_14d`, weekend, and festive flags."},
                {"Dimension": "Holdout Protocol", "Specification": "Strict temporal split (final 30 days held out; zero random shuffling) evaluated via MAE, RMSE, and MAPE."},
                {"Dimension": "Operational Limitation", "Specification": "Unannounced competitor price wars or stockouts require Scenario Demand Shock slider overrides."},
            ]
        )
        st.dataframe(assumptions_df, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Download Scenario Forecast CSV",
            data=sim_forecast_df.to_csv(index=False).encode("utf-8"),
            file_name="demandpulse_scenario_forecast.csv",
            mime="text/csv",
            use_container_width=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

with tab3:
    rank_df = analytics["tables"]["region_category_ranking"]
    promo_df = analytics["tables"]["channel_promo_lift"]

    s_l, s_r = st.columns([1.2, 1])
    with s_l:
        piv_rev = rank_df.pivot(index="region", columns="category", values="total_revenue").fillna(0)
        fig_hm = px.imshow(
            piv_rev,
            text_auto=".2s",
            color_continuous_scale=["#0B1224", "#0284C7", "#38BDF8"],
            labels={"color": "Revenue (₹)"},
        )
        st.plotly_chart(style_plotly(fig_hm, "Revenue Matrix Heatmap: Region vs. Category (₹)", 345), use_container_width=True)

    with s_r:
        fig_promo = px.bar(
            promo_df,
            x="channel",
            y="avg_order_revenue",
            color="campaign_type",
            barmode="group",
            labels={"avg_order_revenue": "Avg Order Revenue (₹)", "channel": "Channel"},
            color_discrete_map={"Promotional": "#34D399", "Regular": "#64748B"},
        )
        st.plotly_chart(style_plotly(fig_promo, "Promotional vs. Regular Average Order Revenue", 345), use_container_width=True)

    st.markdown("##### Regional & Category Ranking Table (`DENSE_RANK` + Global Share %)")
    st.dataframe(rank_df, use_container_width=True, hide_index=True)

    with st.expander("Inspect ANSI / DuckDB / PostgreSQL Analytical Queries (CTEs & Window Functions)"):
        d_col1, d_col2 = st.columns([1, 2])
        with d_col1:
            sql_dialect = st.radio("Target SQL Engine Dialect", ["DuckDB", "PostgreSQL"], horizontal=True)
        with d_col2:
            q_choice = st.selectbox("Select Analytical Query", list(analytics["queries"].keys()))
        st.code(adapt_sql_dialect(analytics["queries"][q_choice], sql_dialect), language="sql")

with tab4:
    st.markdown("##### Natural-Language Read-Only SQL Sales BI Copilot (DuckDB / PostgreSQL)")
    copilot_dialect = st.radio("Display SQL Dialect", ["DuckDB", "PostgreSQL"], horizontal=True, key="copilot_dialect_radio")

    b1, b2, b3 = st.columns(3)
    if b1.button("Top Margin Segments", use_container_width=True):
        st.session_state["dp_q"] = "Which region and category combinations have the highest profit and net margin?"
    if b2.button("Promo Campaign Lift", use_container_width=True):
        st.session_state["dp_q"] = "Compare promotional vs regular campaign revenue and discount depth by category."
    if b3.button("Channel Revenue Split", use_container_width=True):
        st.session_state["dp_q"] = "Rank sales channels by total revenue, units sold, and profit margin."

    sales_q = st.text_input(
        "Ask a commercial question over the sales ledger",
        value=st.session_state.get("dp_q", "Which region and category combinations have the highest profit and net margin?"),
    )
    if st.button("Execute BI Copilot", type="primary"):
        t_q = time.perf_counter()
        ans = answer_sales_question(sales_q, scoped_df, api_key=gemini_key)
        ms = round((time.perf_counter() - t_q) * 1000, 1)
        st.success(f"**Engine:** `{ans['mode']}` | **Latency:** `{ms} ms` — {ans['explanation']}")
        st.code(adapt_sql_dialect(ans["sql"], copilot_dialect), language="sql")

        res_df = ans["result_df"]
        st.dataframe(res_df, use_container_width=True, hide_index=True)

        num_cols = res_df.select_dtypes(include="number").columns.tolist()
        cat_cols = [c for c in res_df.columns if c not in num_cols]
        if len(cat_cols) >= 1 and len(num_cols) >= 1 and 2 <= len(res_df) <= 20:
            auto_fig = px.bar(
                res_df,
                x=cat_cols[0],
                y=num_cols[0],
                color=num_cols[0],
                color_continuous_scale=["#0284C7", "#34D399"],
            )
            st.plotly_chart(style_plotly(auto_fig, f"Copilot Auto-Chart: {num_cols[0]} by {cat_cols[0]}", 290), use_container_width=True)

    st.divider()
    st.markdown("##### Read-Only SQL Security Guardrail Sandbox")
    g1, g2 = st.columns(2)
    if g1.button("Test Safe SELECT", use_container_width=True):
        st.session_state["dp_guard"] = "SELECT region, ROUND(SUM(revenue), 2) AS total_rev FROM sales GROUP BY region"
    if g2.button("Test Blocked DROP / DELETE", use_container_width=True):
        st.session_state["dp_guard"] = "DROP TABLE sales"

    guard_sql = st.text_area(
        "SQL Query to Validate",
        value=st.session_state.get("dp_guard", "SELECT region, ROUND(SUM(revenue), 2) AS total_rev FROM sales GROUP BY region"),
        height=80,
    )
    if st.button("Validate Query Safety"):
        ok, msg = validate_read_only_sql(guard_sql)
        if ok:
            st.success(f"Safe Read-Only Query: `{msg}`")
        else:
            st.error(f"Blocked Unsafe Query: {msg}")

with tab5:
    c_q1, c_q2 = st.columns([1.1, 1])
    with c_q1:
        st.markdown('<div class="glass-panel">', unsafe_allow_html=True)
        st.markdown("##### Automated Data Profiling & Hygiene Summary")
        q_items = pd.DataFrame(
            [{"Audit Metric": k.replace("_", " ").title(), "Value": str(v)} for k, v in active_quality.items()]
        )
        st.dataframe(q_items, use_container_width=True, hide_index=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with c_q2:
        st.markdown('<div class="glass-panel">', unsafe_allow_html=True)
        st.markdown("##### Power BI Star-Schema & Custom Dataset Ingestion")
        st.write("Export normalized Power BI dimensional tables + `DAX_Measures.txt`, or upload a custom retail sales CSV.")
        st.download_button(
            "⬇️ Download Power BI Star-Schema Bundle (.zip)",
            data=pbi_zip_bytes,
            file_name="DemandPulse_PowerBI_StarSchema.zip",
            mime="application/zip",
            use_container_width=True,
        )

        sample_tpl = default_clean_df[["order_id", "date", "region", "category", "channel", "units_sold", "unit_price", "discount_pct", "promo_flag", "revenue", "cost", "profit"]].head(25)
        st.download_button(
            "⬇️ Download Sample Sales CSV Template",
            data=sample_tpl.to_csv(index=False).encode("utf-8"),
            file_name="demandpulse_sample_sales.csv",
            mime="text/csv",
            use_container_width=True,
        )

        up_sales = st.file_uploader("Upload Custom Retail Sales CSV", type=["csv"])
        if up_sales is not None:
            tmp_path = "data/uploaded_sales_temp.csv"
            with open(tmp_path, "wb") as f:
                f.write(up_sales.getvalue())
            try:
                u_df, u_rep = load_and_clean_sales(tmp_path)
                st.session_state["custom_sales_df"] = u_df
                st.session_state["custom_quality_report"] = u_rep
                st.success(f"Loaded {len(u_df):,} cleaned sales rows! Recomputing BI & forecasts...")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not parse uploaded CSV: {exc}")

        if "custom_sales_df" in st.session_state:
            if st.button("Reset to Default Dataset", use_container_width=True):
                del st.session_state["custom_sales_df"]
                del st.session_state["custom_quality_report"]
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("##### Cleaned Sales Ledger Preview (Latest 100 Rows)")
    st.dataframe(scoped_df.tail(100), use_container_width=True, hide_index=True)
