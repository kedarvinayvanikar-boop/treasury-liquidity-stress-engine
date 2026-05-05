from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parent
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
RUN_ANALYSIS_SCRIPT = PROJECT_ROOT / "src" / "run_analysis.py"


st.set_page_config(
    page_title="Treasury Liquidity Stress Engine",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)


CUSTOM_CSS = """
<style>
    .stApp {
        background: #0B1020;
        color: #F8FAFC;
    }
    [data-testid="stSidebar"] {
        background: #111827;
        border-right: 1px solid rgba(255,255,255,0.08);
    }
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 2rem;
        max-width: 1400px;
    }
    .hero-card {
        background: linear-gradient(135deg, #111827 0%, #1E293B 52%, #312E81 100%);
        border: 1px solid rgba(255,255,255,0.10);
        border-radius: 22px;
        padding: 28px 30px;
        box-shadow: 0 24px 70px rgba(0,0,0,0.24);
        margin-bottom: 20px;
    }
    .hero-title {
        font-size: 2.25rem;
        line-height: 1.05;
        font-weight: 800;
        letter-spacing: -0.04em;
        margin-bottom: 8px;
        color: #FFFFFF;
    }
    .hero-subtitle {
        color: #CBD5E1;
        font-size: 1rem;
        max-width: 900px;
    }
    .section-title {
        font-size: 1.05rem;
        font-weight: 800;
        color: #E5E7EB;
        margin: 0 0 0.5rem 0;
        letter-spacing: -0.01em;
    }
    .metric-card {
        background: #111827;
        border: 1px solid rgba(255,255,255,0.10);
        border-radius: 18px;
        padding: 18px 18px;
        box-shadow: 0 18px 55px rgba(0,0,0,0.18);
        min-height: 120px;
    }
    .metric-label {
        color: #94A3B8;
        font-size: 0.80rem;
        text-transform: uppercase;
        letter-spacing: 0.09em;
        margin-bottom: 8px;
    }
    .metric-value {
        color: #FFFFFF;
        font-size: 1.75rem;
        font-weight: 850;
        line-height: 1.1;
    }
    .metric-note {
        color: #A7F3D0;
        font-size: 0.83rem;
        margin-top: 8px;
    }
    .panel {
        background: #111827;
        border: 1px solid rgba(255,255,255,0.10);
        border-radius: 20px;
        padding: 18px;
        box-shadow: 0 18px 55px rgba(0,0,0,0.18);
    }
    div[data-testid="stDataFrame"] {
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 14px;
        overflow: hidden;
    }
    .stButton>button {
        border-radius: 12px;
        background: #14B8A6;
        color: #FFFFFF;
        border: 0;
        font-weight: 800;
    }
    .stButton>button:hover {
        background: #2DD4BF;
        color: #0B1020;
        border: 0;
    }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


COLORS = {
    "teal": "#14B8A6",
    "cyan": "#22D3EE",
    "violet": "#8B5CF6",
    "orange": "#F97316",
    "rose": "#F43F5E",
    "green": "#22C55E",
    "slate": "#64748B",
    "grid": "rgba(148, 163, 184, 0.22)",
    "paper": "rgba(0,0,0,0)",
    "plot": "#111827",
    "font": "#E5E7EB",
}


def clean_name(value: str) -> str:
    return value.replace("_", " ").title()


def fmt_millions(value: float | int | None) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"${value / 1_000_000:,.1f}M"


def fmt_ratio(value: float | int | None) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{value:,.2f}x"


def fmt_days(value: float | int | None) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{value:,.0f} days"


def fmt_pct(value: float | int | None) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{100 * value:,.0f}%"


def style_plotly(fig: go.Figure, height: int = 420) -> go.Figure:
    fig.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor=COLORS["paper"],
        plot_bgcolor=COLORS["plot"],
        font=dict(color=COLORS["font"], family="Inter, Arial, sans-serif"),
        margin=dict(l=30, r=25, t=55, b=35),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor="rgba(17,24,39,0.65)",
        ),
    )
    fig.update_xaxes(gridcolor=COLORS["grid"], zerolinecolor=COLORS["grid"])
    fig.update_yaxes(gridcolor=COLORS["grid"], zerolinecolor=COLORS["grid"])
    return fig


def run_pipeline() -> None:
    result = subprocess.run(
        [sys.executable, str(RUN_ANALYSIS_SCRIPT)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout or "Analysis pipeline failed.")


@st.cache_data(show_spinner=False)
def load_csv(filename: str) -> pd.DataFrame:
    path = TABLES_DIR / filename
    if not path.exists():
        run_pipeline()
    return pd.read_csv(path)


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    stress = load_csv("stress_scenario_summary.csv")
    strategies = load_csv("strategy_comparison_summary.csv")
    best = load_csv("best_strategy_by_scenario.csv")
    cashflow = load_csv("cashflow_ladder.csv")
    return stress, strategies, best, cashflow


with st.sidebar:
    st.markdown("### Treasury Control Panel")
    st.caption("Run scenarios, compare responses, and inspect liquidity stress outputs.")

    if st.button("Rebuild analysis pipeline", use_container_width=True):
        try:
            with st.spinner("Rebuilding database and outputs..."):
                run_pipeline()
                st.cache_data.clear()
            st.success("Pipeline rebuilt successfully.")
        except Exception as exc:
            st.error(f"Pipeline failed: {exc}")

    st.divider()

try:
    stress_df, strategy_df, best_df, cashflow_df = load_data()
except Exception as exc:
    st.error(f"Could not load dashboard data: {exc}")
    st.stop()

scenario_options = stress_df["scenario_name"].tolist()

with st.sidebar:
    selected_scenario = st.selectbox(
        "Stress scenario",
        options=scenario_options,
        format_func=clean_name,
        index=scenario_options.index("combined_severe_stress")
        if "combined_severe_stress" in scenario_options
        else 0,
    )

    st.markdown("### What this shows")
    st.caption(
        "The dashboard compares stressed liquidity, cash flow pressure, and treasury response actions. "
        "Higher survival horizon is better; lower cost is better."
    )

selected_stress = stress_df.loc[stress_df["scenario_name"] == selected_scenario].iloc[0]
selected_strategies = strategy_df.loc[
    strategy_df["scenario_name"] == selected_scenario
].copy()
selected_strategies["action_label"] = selected_strategies["action_name"].map(clean_name)
selected_best = best_df.loc[best_df["scenario_name"] == selected_scenario].iloc[0]

st.markdown(
    """
    <div class="hero-card">
        <div class="hero-title">Treasury Liquidity Stress Testing & Decision Engine</div>
        <div class="hero-subtitle">
            SQLite-backed bank liquidity simulator with stress scenarios, funding actions, survival horizon estimates,
            and strategy ranking. Built to show how treasury teams think through liquidity pressure, funding cost,
            and balance-sheet resilience.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

metric_cols = st.columns(4)
metrics = [
    ("Liquid Asset Buffer", fmt_millions(selected_stress["stressed_liquid_asset_buffer"]), "Stressed usable liquidity"),
    ("30-Day Stress Need", fmt_millions(selected_stress["total_30d_net_stress_need"]), "Runoff + net outflows"),
    ("Coverage Ratio", fmt_ratio(selected_stress["short_term_coverage_ratio"]), "Buffer / stress need"),
    ("Best Action", clean_name(selected_best["action_name"]), f"Survival: {fmt_days(selected_best['survival_horizon_days'])}"),
]

for col, (label, value, note) in zip(metric_cols, metrics):
    with col:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">{label}</div>
                <div class="metric-value">{value}</div>
                <div class="metric-note">{note}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.write("")

left, right = st.columns([1.1, 0.9])

with left:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Scenario stress profile</div>', unsafe_allow_html=True)
    fig = px.bar(
        stress_df.assign(scenario_label=stress_df["scenario_name"].map(clean_name)),
        x="scenario_label",
        y="short_term_coverage_ratio",
        color="short_term_coverage_ratio",
        color_continuous_scale=[COLORS["rose"], COLORS["orange"], COLORS["teal"]],
        labels={"scenario_label": "Scenario", "short_term_coverage_ratio": "Coverage Ratio"},
        title="Short-Term Coverage Ratio by Scenario",
    )
    fig.add_hline(
        y=1.0,
        line_dash="dash",
        line_color=COLORS["rose"],
        annotation_text="1.0x stress threshold",
        annotation_position="top left",
    )
    fig.update_layout(coloraxis_showscale=False)
    fig.update_traces(marker_line_width=0, hovertemplate="%{x}<br>Coverage: %{y:.2f}x<extra></extra>")
    fig.update_xaxes(tickangle=-35)
    st.plotly_chart(style_plotly(fig, height=430), use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

with right:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Best strategy by scenario</div>', unsafe_allow_html=True)
    best_chart_df = best_df.assign(action_label=best_df["action_name"].map(clean_name))
    fig = px.histogram(
        best_chart_df,
        x="action_label",
        color="action_label",
        color_discrete_sequence=[COLORS["teal"], COLORS["violet"], COLORS["orange"], COLORS["cyan"]],
        labels={"action_label": "Selected Action", "count": "Scenarios"},
        title="Recommended Action Frequency",
    )
    fig.update_layout(showlegend=False, bargap=0.35)
    fig.update_traces(marker_line_width=0, hovertemplate="%{x}<br>Count: %{y}<extra></extra>")
    st.plotly_chart(style_plotly(fig, height=430), use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

st.write("")

st.markdown('<div class="panel">', unsafe_allow_html=True)
st.markdown(f'<div class="section-title">Strategy comparison: {clean_name(selected_scenario)}</div>', unsafe_allow_html=True)

comparison_cols = st.columns([0.55, 0.45])

with comparison_cols[0]:
    fig = px.bar(
        selected_strategies,
        x="action_label",
        y="survival_horizon_days",
        color="decision_score",
        color_continuous_scale=[COLORS["slate"], COLORS["violet"], COLORS["teal"]],
        labels={"action_label": "Treasury Action", "survival_horizon_days": "Survival Horizon Days"},
        title="Survival Horizon by Treasury Action",
    )
    fig.update_layout(coloraxis_showscale=False)
    fig.update_traces(marker_line_width=0, hovertemplate="%{x}<br>Survival: %{y:.0f} days<extra></extra>")
    st.plotly_chart(style_plotly(fig, height=410), use_container_width=True)

with comparison_cols[1]:
    scatter_df = selected_strategies.copy()
    scatter_df["cost_millions"] = scatter_df["estimated_30d_cost"] / 1_000_000
    fig = px.scatter(
        scatter_df,
        x="cost_millions",
        y="survival_horizon_days",
        size="liquidity_raised",
        color="action_label",
        color_discrete_sequence=[COLORS["slate"], COLORS["teal"], COLORS["cyan"], COLORS["orange"]],
        labels={"cost_millions": "Estimated 30-Day Cost ($M)", "survival_horizon_days": "Survival Horizon Days"},
        title="Cost vs Survival Trade-Off",
        hover_data={"action_label": True, "liquidity_raised": ":,.0f", "decision_score": ":.2f"},
    )
    fig.update_traces(marker=dict(opacity=0.9, line=dict(width=1, color="#FFFFFF")))
    st.plotly_chart(style_plotly(fig, height=410), use_container_width=True)

summary_table = selected_strategies[
    [
        "action_label",
        "liquidity_raised",
        "gap_closed_pct",
        "survival_horizon_days",
        "estimated_30d_cost",
        "decision_score",
        "strategy_rank",
        "limiting_factor",
    ]
].rename(
    columns={
        "action_label": "Action",
        "liquidity_raised": "Liquidity Raised",
        "gap_closed_pct": "Gap Closed",
        "survival_horizon_days": "Survival Days",
        "estimated_30d_cost": "30-Day Cost",
        "decision_score": "Decision Score",
        "strategy_rank": "Rank",
        "limiting_factor": "Limiting Factor",
    }
)

st.dataframe(
    summary_table.style.format(
        {
            "Liquidity Raised": lambda x: fmt_millions(x),
            "Gap Closed": lambda x: fmt_pct(x),
            "Survival Days": "{:.0f}",
            "30-Day Cost": lambda x: fmt_millions(x),
            "Decision Score": "{:.3f}",
        }
    ),
    use_container_width=True,
    hide_index=True,
)

st.markdown('</div>', unsafe_allow_html=True)

st.write("")

cash_left, cash_right = st.columns([0.55, 0.45])

with cash_left:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Baseline cash flow ladder</div>', unsafe_allow_html=True)
    ladder = cashflow_df.copy()
    ladder["bucket"] = ladder["bucket_start_day"].astype(str) + "–" + ladder["bucket_end_day"].astype(str) + " days"
    ladder_long = ladder.melt(
        id_vars="bucket",
        value_vars=["total_inflows", "total_outflows", "net_cashflow"],
        var_name="flow_type",
        value_name="amount",
    )
    ladder_long["flow_label"] = ladder_long["flow_type"].map(
        {
            "total_inflows": "Inflows",
            "total_outflows": "Outflows",
            "net_cashflow": "Net Cash Flow",
        }
    )
    fig = px.bar(
        ladder_long,
        x="bucket",
        y="amount",
        color="flow_label",
        barmode="group",
        color_discrete_map={
            "Inflows": COLORS["teal"],
            "Outflows": COLORS["rose"],
            "Net Cash Flow": COLORS["cyan"],
        },
        labels={"bucket": "Maturity Bucket", "amount": "Cash Flow ($)"},
        title="Cash Flow Ladder by Maturity Bucket",
    )
    fig.update_yaxes(tickprefix="$", tickformat=",.0s")
    st.plotly_chart(style_plotly(fig, height=430), use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

with cash_right:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Cumulative liquidity pressure</div>', unsafe_allow_html=True)
    fig = px.area(
        ladder,
        x="bucket",
        y="cumulative_net_cashflow",
        labels={"bucket": "Maturity Bucket", "cumulative_net_cashflow": "Cumulative Net Cash Flow"},
        title="Cumulative Net Cash Flow",
    )
    fig.update_traces(fillcolor="rgba(244, 63, 94, 0.28)", line_color=COLORS["rose"], line_width=3)
    fig.add_hline(y=0, line_color=COLORS["grid"], line_width=1)
    fig.update_yaxes(tickprefix="$", tickformat=",.0s")
    st.plotly_chart(style_plotly(fig, height=430), use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

st.write("")

with st.expander("View scenario data"):
    scenario_display = stress_df.copy()
    scenario_display["Scenario"] = scenario_display["scenario_name"].map(clean_name)
    scenario_display = scenario_display[
        [
            "Scenario",
            "stressed_deposit_runoff",
            "stressed_liquid_asset_buffer",
            "total_30d_net_stress_need",
            "short_term_coverage_ratio",
            "survival_horizon_days",
            "avg_stressed_funding_rate_pct",
        ]
    ].rename(
        columns={
            "stressed_deposit_runoff": "Deposit Runoff",
            "stressed_liquid_asset_buffer": "Liquid Asset Buffer",
            "total_30d_net_stress_need": "30-Day Stress Need",
            "short_term_coverage_ratio": "Coverage Ratio",
            "survival_horizon_days": "Survival Days",
            "avg_stressed_funding_rate_pct": "Avg Funding Rate",
        }
    )
    st.dataframe(
        scenario_display.style.format(
            {
                "Deposit Runoff": lambda x: fmt_millions(x),
                "Liquid Asset Buffer": lambda x: fmt_millions(x),
                "30-Day Stress Need": lambda x: fmt_millions(x),
                "Coverage Ratio": "{:.2f}x",
                "Survival Days": "{:.0f}",
                "Avg Funding Rate": "{:.2%}",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

st.caption(
    "Synthetic educational model. The dashboard is designed to demonstrate SQL data modeling, liquidity stress testing, "
    "scenario analysis, and treasury decision trade-offs."
)
