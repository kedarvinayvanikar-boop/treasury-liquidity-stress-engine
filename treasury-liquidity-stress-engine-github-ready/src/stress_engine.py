import numpy as np
import pandas as pd

from database import DB_PATH, OUTPUTS_DIR, get_connection


TABLE_OUTPUT_DIR = OUTPUTS_DIR / "tables"

LIQUID_CLASSES = {"cash", "level_1", "level_2a", "level_2b"}
REPO_ELIGIBLE_CLASSES = {"level_1", "level_2a", "level_2b"}
RUNOFF_ALLOCATION = {
    "0_7": 0.40,
    "8_14": 0.30,
    "15_30": 0.30,
}


def read_table(table_name: str) -> pd.DataFrame:
    """
    Read an entire database table into a pandas DataFrame.
    """
    with get_connection(DB_PATH) as connection:
        return pd.read_sql_query(f"SELECT * FROM {table_name};", connection)


def read_sql(query: str) -> pd.DataFrame:
    """
    Read a SQL query into a pandas DataFrame.
    """
    with get_connection(DB_PATH) as connection:
        return pd.read_sql_query(query, connection)


def format_money(value: float) -> str:
    """
    Format dollar values in millions for readable command-line output.
    """
    return f"${value / 1_000_000:,.2f}M"


def basis_points_to_decimal(bps: float) -> float:
    """
    Convert basis points into decimal rate terms.

    Example:
        150 bps = 0.0150 = 1.50%
    """
    return bps / 10_000


def get_segment_multiplier(row: pd.Series, scenario: pd.Series) -> float:
    """
    Return the runoff multiplier for a deposit row based on customer segment.
    """
    multiplier_by_segment = {
        "retail": scenario["retail_runoff_multiplier"],
        "commercial": scenario["commercial_runoff_multiplier"],
        "corporate": scenario["corporate_runoff_multiplier"],
        "institutional": scenario["institutional_runoff_multiplier"],
    }

    return float(multiplier_by_segment[row["customer_segment"]])


def calculate_stressed_deposit_runoff(
    deposits: pd.DataFrame,
    scenario: pd.Series,
) -> pd.DataFrame:
    """
    Apply scenario-specific runoff multipliers to each deposit record.

    Output columns include:
    - stressed_runoff_pct
    - stressed_runoff_amount
    - post_stress_balance
    """
    stressed = deposits.copy()
    stressed["segment_multiplier"] = stressed.apply(
        lambda row: get_segment_multiplier(row, scenario), axis=1
    )
    stressed["stressed_runoff_pct"] = (
        stressed["base_runoff_pct"] * stressed["segment_multiplier"]
    ).clip(lower=0, upper=0.95)
    stressed["stressed_runoff_amount"] = (
        stressed["balance"] * stressed["stressed_runoff_pct"]
    )
    stressed["post_stress_balance"] = (
        stressed["balance"] - stressed["stressed_runoff_amount"]
    )

    return stressed


def calculate_stressed_assets(
    assets: pd.DataFrame,
    scenario: pd.Series,
) -> pd.DataFrame:
    """
    Apply scenario-specific haircut add-ons to eligible assets.

    Cash is not haircut in this simplified model. Marketable securities receive
    the base haircut plus the scenario haircut add-on. Illiquid and encumbered
    assets are tracked but not counted in the liquid asset buffer.
    """
    stressed = assets.copy()
    haircut_addon = float(scenario["asset_haircut_addon_pct"])

    stressed["stressed_haircut_pct"] = np.where(
        stressed["liquidity_class"] == "cash",
        stressed["base_haircut_pct"],
        stressed["base_haircut_pct"] + haircut_addon,
    )
    stressed["stressed_haircut_pct"] = stressed["stressed_haircut_pct"].clip(
        lower=0, upper=0.95
    )

    stressed["available_for_liquidity"] = (
        stressed["liquidity_class"].isin(LIQUID_CLASSES)
        & (stressed["encumbered_flag"] == 0)
    )
    stressed["stressed_usable_liquidity_value"] = np.where(
        stressed["available_for_liquidity"],
        stressed["market_value"] * (1 - stressed["stressed_haircut_pct"]),
        0,
    )

    stressed["available_for_repo"] = (
        stressed["liquidity_class"].isin(REPO_ELIGIBLE_CLASSES)
        & (stressed["eligible_for_repo"] == 1)
        & (stressed["encumbered_flag"] == 0)
    )
    stressed["stressed_repo_capacity"] = np.where(
        stressed["available_for_repo"],
        stressed["market_value"] * (1 - stressed["stressed_haircut_pct"]),
        0,
    )

    return stressed


def calculate_stressed_funding(
    funding_sources: pd.DataFrame,
    scenario: pd.Series,
) -> pd.DataFrame:
    """
    Apply a funding spread shock to each funding source.
    """
    stressed = funding_sources.copy()
    shock_decimal = basis_points_to_decimal(float(scenario["funding_spread_shock_bps"]))
    stressed["stressed_rate_pct"] = stressed["base_rate_pct"] + shock_decimal
    stressed["annual_interest_cost_at_capacity"] = (
        stressed["max_capacity"] * stressed["stressed_rate_pct"]
    )

    return stressed


def allocate_deposit_runoff_to_buckets(total_runoff: float) -> dict[tuple[int, int], float]:
    """
    Allocate stressed deposit runoff across the first 30 days.

    This is a simplifying assumption so survival horizon can be estimated with
    a cash-flow ladder rather than treating deposit runoff as one lump sum.
    """
    return {
        (0, 7): total_runoff * RUNOFF_ALLOCATION["0_7"],
        (8, 14): total_runoff * RUNOFF_ALLOCATION["8_14"],
        (15, 30): total_runoff * RUNOFF_ALLOCATION["15_30"],
    }


def build_stressed_cashflow_ladder(
    cashflows: pd.DataFrame,
    total_deposit_runoff: float,
    starting_liquidity_buffer: float,
) -> pd.DataFrame:
    """
    Build a stressed cash-flow ladder by adding deposit runoff to contractual
    outflows and calculating remaining liquidity after each bucket.
    """
    grouped = (
        cashflows.pivot_table(
            index=["bucket_start_day", "bucket_end_day"],
            columns="flow_type",
            values="amount",
            aggfunc="sum",
            fill_value=0,
        )
        .reset_index()
        .rename_axis(None, axis=1)
    )

    if "inflow" not in grouped.columns:
        grouped["inflow"] = 0.0
    if "outflow" not in grouped.columns:
        grouped["outflow"] = 0.0

    grouped = grouped.rename(
        columns={
            "inflow": "contractual_inflows",
            "outflow": "contractual_outflows",
        }
    )

    runoff_by_bucket = allocate_deposit_runoff_to_buckets(total_deposit_runoff)

    grouped["deposit_runoff_outflow"] = grouped.apply(
        lambda row: runoff_by_bucket.get(
            (int(row["bucket_start_day"]), int(row["bucket_end_day"])), 0.0
        ),
        axis=1,
    )
    grouped["stressed_total_outflows"] = (
        grouped["contractual_outflows"] + grouped["deposit_runoff_outflow"]
    )
    grouped["stressed_net_cashflow"] = (
        grouped["contractual_inflows"] - grouped["stressed_total_outflows"]
    )
    grouped["cumulative_stressed_net_cashflow"] = grouped[
        "stressed_net_cashflow"
    ].cumsum()
    grouped["remaining_liquidity"] = (
        starting_liquidity_buffer + grouped["cumulative_stressed_net_cashflow"]
    )

    return grouped.sort_values(["bucket_start_day", "bucket_end_day"]).reset_index(drop=True)


def estimate_survival_horizon(cashflow_ladder: pd.DataFrame) -> int:
    """
    Estimate the first bucket end day where remaining liquidity becomes negative.

    If liquidity never turns negative in the ladder, return the final bucket end day.
    """
    negative_rows = cashflow_ladder[cashflow_ladder["remaining_liquidity"] < 0]

    if negative_rows.empty:
        return int(cashflow_ladder["bucket_end_day"].max())

    return int(negative_rows.iloc[0]["bucket_end_day"])


def weighted_average_rate(funding: pd.DataFrame) -> float:
    """
    Calculate capacity-weighted average stressed funding rate.
    """
    total_capacity = funding["max_capacity"].sum()

    if total_capacity == 0:
        return 0.0

    return float((funding["max_capacity"] * funding["stressed_rate_pct"]).sum() / total_capacity)


def summarize_scenario(
    scenario: pd.Series,
    deposits: pd.DataFrame,
    assets: pd.DataFrame,
    funding_sources: pd.DataFrame,
    cashflows: pd.DataFrame,
) -> tuple[dict[str, float | int | str], pd.DataFrame]:
    """
    Run one stress scenario and return summary metrics plus its cash-flow ladder.
    """
    stressed_deposits = calculate_stressed_deposit_runoff(deposits, scenario)
    stressed_assets = calculate_stressed_assets(assets, scenario)
    stressed_funding = calculate_stressed_funding(funding_sources, scenario)

    total_deposits = float(stressed_deposits["balance"].sum())
    stressed_deposit_runoff = float(stressed_deposits["stressed_runoff_amount"].sum())
    stressed_liquid_asset_buffer = float(
        stressed_assets["stressed_usable_liquidity_value"].sum()
    )
    stressed_repo_capacity = float(stressed_assets["stressed_repo_capacity"].sum())
    total_funding_capacity = float(stressed_funding["max_capacity"].sum())
    avg_stressed_funding_rate = weighted_average_rate(stressed_funding)

    cashflow_30d = cashflows[cashflows["bucket_end_day"] <= 30]
    contractual_outflows_30d = float(
        cashflow_30d.loc[cashflow_30d["flow_type"] == "outflow", "amount"].sum()
    )
    contractual_inflows_30d = float(
        cashflow_30d.loc[cashflow_30d["flow_type"] == "inflow", "amount"].sum()
    )
    contractual_net_outflows_30d = contractual_outflows_30d - contractual_inflows_30d
    total_30d_net_stress_need = contractual_net_outflows_30d + stressed_deposit_runoff

    short_term_coverage_ratio = (
        stressed_liquid_asset_buffer / total_30d_net_stress_need
        if total_30d_net_stress_need > 0
        else np.nan
    )

    cashflow_ladder = build_stressed_cashflow_ladder(
        cashflows=cashflows,
        total_deposit_runoff=stressed_deposit_runoff,
        starting_liquidity_buffer=stressed_liquid_asset_buffer,
    )
    survival_horizon_days = estimate_survival_horizon(cashflow_ladder)

    summary = {
        "scenario_id": int(scenario["scenario_id"]),
        "scenario_name": str(scenario["scenario_name"]),
        "total_deposits": total_deposits,
        "stressed_deposit_runoff": stressed_deposit_runoff,
        "stressed_liquid_asset_buffer": stressed_liquid_asset_buffer,
        "stressed_repo_capacity": stressed_repo_capacity,
        "contractual_net_outflows_30d": contractual_net_outflows_30d,
        "total_30d_net_stress_need": total_30d_net_stress_need,
        "short_term_coverage_ratio": short_term_coverage_ratio,
        "total_funding_capacity": total_funding_capacity,
        "avg_stressed_funding_rate_pct": avg_stressed_funding_rate,
        "survival_horizon_days": survival_horizon_days,
    }

    cashflow_ladder.insert(0, "scenario_name", scenario["scenario_name"])
    cashflow_ladder.insert(0, "scenario_id", scenario["scenario_id"])

    return summary, cashflow_ladder


def run_all_stress_scenarios() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Run every scenario in stress_scenarios and return:
    - scenario summary table
    - detailed scenario cash-flow ladder table
    """
    deposits = read_table("deposits")
    assets = read_table("assets")
    funding_sources = read_table("funding_sources")
    cashflows = read_table("cashflows")
    scenarios = read_table("stress_scenarios")

    summaries: list[dict[str, float | int | str]] = []
    ladders: list[pd.DataFrame] = []

    for _, scenario in scenarios.sort_values("scenario_id").iterrows():
        summary, ladder = summarize_scenario(
            scenario=scenario,
            deposits=deposits,
            assets=assets,
            funding_sources=funding_sources,
            cashflows=cashflows,
        )
        summaries.append(summary)
        ladders.append(ladder)

    summary_df = pd.DataFrame(summaries)
    ladder_df = pd.concat(ladders, ignore_index=True)

    return summary_df, ladder_df


def save_outputs(summary_df: pd.DataFrame, ladder_df: pd.DataFrame) -> None:
    """
    Save stress scenario outputs as CSV files.
    """
    TABLE_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    summary_path = TABLE_OUTPUT_DIR / "stress_scenario_summary.csv"
    ladder_path = TABLE_OUTPUT_DIR / "stress_cashflow_ladders.csv"

    summary_df.to_csv(summary_path, index=False)
    ladder_df.to_csv(ladder_path, index=False)

    print(f"Saved: {summary_path}")
    print(f"Saved: {ladder_path}")


def print_stress_summary(summary_df: pd.DataFrame) -> None:
    """
    Print a readable scenario summary for the terminal.
    """
    display_cols = [
        "scenario_name",
        "stressed_deposit_runoff",
        "stressed_liquid_asset_buffer",
        "total_30d_net_stress_need",
        "short_term_coverage_ratio",
        "survival_horizon_days",
        "avg_stressed_funding_rate_pct",
    ]

    printable = summary_df[display_cols].copy()
    printable["stressed_deposit_runoff"] = printable["stressed_deposit_runoff"].map(format_money)
    printable["stressed_liquid_asset_buffer"] = printable[
        "stressed_liquid_asset_buffer"
    ].map(format_money)
    printable["total_30d_net_stress_need"] = printable[
        "total_30d_net_stress_need"
    ].map(format_money)
    printable["short_term_coverage_ratio"] = printable[
        "short_term_coverage_ratio"
    ].map(lambda value: f"{value:.2f}x")
    printable["avg_stressed_funding_rate_pct"] = printable[
        "avg_stressed_funding_rate_pct"
    ].map(lambda value: f"{value * 100:.2f}%")

    print("\n" + "=" * 110)
    print("Stress Scenario Summary")
    print("=" * 110)
    print(printable.to_string(index=False))


def main() -> None:
    """
    Run the full stress scenario engine.
    """
    summary_df, ladder_df = run_all_stress_scenarios()
    print_stress_summary(summary_df)
    print("\nExporting stress scenario outputs...")
    save_outputs(summary_df, ladder_df)


if __name__ == "__main__":
    main()
