import numpy as np
import pandas as pd

from database import DB_PATH, OUTPUTS_DIR, get_connection
from stress_engine import (
    build_stressed_cashflow_ladder,
    calculate_stressed_assets,
    calculate_stressed_deposit_runoff,
    calculate_stressed_funding,
    estimate_survival_horizon,
    format_money,
)


TABLE_OUTPUT_DIR = OUTPUTS_DIR / "tables"
DAYS_IN_COST_WINDOW = 30
DAYS_IN_YEAR = 360


def read_table(table_name: str) -> pd.DataFrame:
    """
    Read a full database table into a pandas DataFrame.
    """
    with get_connection(DB_PATH) as connection:
        return pd.read_sql_query(f"SELECT * FROM {table_name};", connection)


def calculate_30_day_cost(amount: float, annual_rate: float) -> float:
    """
    Estimate the 30-day cost of funding.

    annual_rate is expected as a decimal. Example: 0.055 = 5.50%.
    """
    return amount * annual_rate * (DAYS_IN_COST_WINDOW / DAYS_IN_YEAR)


def calculate_immediate_cash_buffer(stressed_assets: pd.DataFrame) -> float:
    """
    Calculate immediately available cash and central bank reserves.

    This intentionally excludes securities. Securities can support liquidity, but
    the strategy layer tests whether they are mobilized through repo or outright
    asset sales.
    """
    cash_assets = stressed_assets[
        (stressed_assets["liquidity_class"] == "cash")
        & (stressed_assets["encumbered_flag"] == 0)
    ]
    return float(cash_assets["market_value"].sum())


def calculate_sellable_security_capacity(stressed_assets: pd.DataFrame) -> float:
    """
    Calculate how much cash could be raised by selling available liquid securities.

    Cash is excluded because it is already part of the immediate cash buffer.
    Illiquid and encumbered assets are excluded.
    """
    sellable = stressed_assets[
        (stressed_assets["liquidity_class"].isin(["level_1", "level_2a", "level_2b"]))
        & (stressed_assets["encumbered_flag"] == 0)
    ]
    return float(sellable["stressed_usable_liquidity_value"].sum())


def calculate_weighted_sale_haircut(stressed_assets: pd.DataFrame) -> float:
    """
    Calculate the weighted average stressed haircut on sellable securities.
    """
    sellable = stressed_assets[
        (stressed_assets["liquidity_class"].isin(["level_1", "level_2a", "level_2b"]))
        & (stressed_assets["encumbered_flag"] == 0)
    ].copy()

    if sellable.empty or sellable["market_value"].sum() == 0:
        return 0.0

    return float(
        (sellable["market_value"] * sellable["stressed_haircut_pct"]).sum()
        / sellable["market_value"].sum()
    )


def get_funding_capacity_and_rate(
    stressed_funding: pd.DataFrame,
    funding_type: str,
) -> tuple[float, float]:
    """
    Return total capacity and capacity-weighted stressed funding rate.
    """
    subset = stressed_funding[stressed_funding["funding_type"] == funding_type]

    if subset.empty:
        return 0.0, 0.0

    capacity = float(subset["max_capacity"].sum())

    if capacity == 0:
        return 0.0, 0.0

    weighted_rate = float(
        (subset["max_capacity"] * subset["stressed_rate_pct"]).sum() / capacity
    )

    return capacity, weighted_rate


def calculate_gap_closed_pct(liquidity_raised: float, liquidity_gap_30d: float) -> float:
    """
    Calculate the percentage of the 30-day liquidity gap closed by the action.
    """
    if liquidity_gap_30d <= 0:
        return 1.0

    return min(liquidity_raised / liquidity_gap_30d, 1.0)


def normalize_series(series: pd.Series) -> pd.Series:
    """
    Normalize a numeric series to the 0 to 1 range.
    If all values are equal, return 1 for every row to avoid division by zero.
    """
    min_value = float(series.min())
    max_value = float(series.max())

    if np.isclose(max_value, min_value):
        return pd.Series(np.ones(len(series)), index=series.index)

    return (series - min_value) / (max_value - min_value)


def score_strategies(results: pd.DataFrame) -> pd.DataFrame:
    """
    Score strategies within each scenario.

    The score rewards survival horizon and gap closure, while penalizing cost.
    This is intentionally simple and explainable rather than a black-box model.
    """
    scored_frames: list[pd.DataFrame] = []

    for _, group in results.groupby("scenario_name", sort=False):
        group = group.copy()
        group["survival_score"] = normalize_series(group["survival_horizon_days"])
        group["gap_score"] = group["gap_closed_pct"].clip(lower=0, upper=1)
        group["cost_score"] = normalize_series(group["estimated_30d_cost"])

        group["decision_score"] = (
            0.55 * group["survival_score"]
            + 0.30 * group["gap_score"]
            - 0.15 * group["cost_score"]
        )
        group["strategy_rank"] = group["decision_score"].rank(
            ascending=False,
            method="dense",
        ).astype(int)

        scored_frames.append(group)

    return pd.concat(scored_frames, ignore_index=True)


def evaluate_strategy(
    scenario: pd.Series,
    action: pd.Series,
    stressed_assets: pd.DataFrame,
    stressed_funding: pd.DataFrame,
    cashflows: pd.DataFrame,
    stressed_deposit_runoff: float,
) -> tuple[dict[str, float | int | str], pd.DataFrame]:
    """
    Evaluate one treasury action under one stress scenario.
    """
    action_name = str(action["action_name"])
    target_amount = float(action["target_funding_amount"])

    immediate_cash = calculate_immediate_cash_buffer(stressed_assets)
    repo_collateral_capacity = float(stressed_assets["stressed_repo_capacity"].sum())
    sellable_security_capacity = calculate_sellable_security_capacity(stressed_assets)
    weighted_sale_haircut = calculate_weighted_sale_haircut(stressed_assets)

    wholesale_capacity, wholesale_rate = get_funding_capacity_and_rate(
        stressed_funding,
        "wholesale_unsecured",
    )
    repo_funding_capacity, repo_rate = get_funding_capacity_and_rate(
        stressed_funding,
        "repo_secured",
    )

    liquidity_raised = 0.0
    estimated_30d_cost = 0.0
    funding_source_used = "none"
    limiting_factor = "not_applicable"

    if action_name == "do_nothing":
        liquidity_raised = 0.0
        estimated_30d_cost = 0.0
        funding_source_used = "none"
        limiting_factor = "no_action_taken"

    elif action_name == "borrow_wholesale":
        liquidity_raised = min(target_amount, wholesale_capacity)
        estimated_30d_cost = calculate_30_day_cost(liquidity_raised, wholesale_rate)
        funding_source_used = "wholesale_unsecured"
        limiting_factor = "target_amount" if target_amount <= wholesale_capacity else "wholesale_capacity"

    elif action_name == "repo_securities":
        max_repo_amount = min(repo_collateral_capacity, repo_funding_capacity)
        liquidity_raised = min(target_amount, max_repo_amount)
        estimated_30d_cost = calculate_30_day_cost(liquidity_raised, repo_rate)
        funding_source_used = "repo_secured"

        if target_amount <= max_repo_amount:
            limiting_factor = "target_amount"
        elif repo_collateral_capacity <= repo_funding_capacity:
            limiting_factor = "repo_collateral_capacity"
        else:
            limiting_factor = "repo_funding_capacity"

    elif action_name == "sell_liquid_assets":
        liquidity_raised = min(target_amount, sellable_security_capacity)
        estimated_30d_cost = liquidity_raised * weighted_sale_haircut
        funding_source_used = "asset_sale"
        limiting_factor = "target_amount" if target_amount <= sellable_security_capacity else "sellable_security_capacity"

    else:
        raise ValueError(f"Unsupported strategy action: {action_name}")

    starting_liquidity_after_action = immediate_cash + liquidity_raised
    action_ladder = build_stressed_cashflow_ladder(
        cashflows=cashflows,
        total_deposit_runoff=stressed_deposit_runoff,
        starting_liquidity_buffer=starting_liquidity_after_action,
    )
    survival_horizon_days = estimate_survival_horizon(action_ladder)

    cashflow_30d = cashflows[cashflows["bucket_end_day"] <= 30]
    contractual_outflows_30d = float(
        cashflow_30d.loc[cashflow_30d["flow_type"] == "outflow", "amount"].sum()
    )
    contractual_inflows_30d = float(
        cashflow_30d.loc[cashflow_30d["flow_type"] == "inflow", "amount"].sum()
    )
    contractual_net_outflows_30d = contractual_outflows_30d - contractual_inflows_30d
    total_30d_net_stress_need = contractual_net_outflows_30d + stressed_deposit_runoff
    liquidity_gap_30d = max(total_30d_net_stress_need - immediate_cash, 0.0)
    gap_closed_pct = calculate_gap_closed_pct(liquidity_raised, liquidity_gap_30d)

    liquidity_after_30d = float(
        action_ladder.loc[action_ladder["bucket_end_day"] <= 30, "remaining_liquidity"].iloc[-1]
    )

    summary = {
        "scenario_id": int(scenario["scenario_id"]),
        "scenario_name": str(scenario["scenario_name"]),
        "action_id": int(action["action_id"]),
        "action_name": action_name,
        "immediate_cash_buffer": immediate_cash,
        "target_funding_amount": target_amount,
        "liquidity_raised": liquidity_raised,
        "starting_liquidity_after_action": starting_liquidity_after_action,
        "stressed_deposit_runoff": stressed_deposit_runoff,
        "total_30d_net_stress_need": total_30d_net_stress_need,
        "liquidity_gap_30d": liquidity_gap_30d,
        "gap_closed_pct": gap_closed_pct,
        "liquidity_after_30d": liquidity_after_30d,
        "survival_horizon_days": survival_horizon_days,
        "estimated_30d_cost": estimated_30d_cost,
        "repo_collateral_capacity": repo_collateral_capacity,
        "sellable_security_capacity": sellable_security_capacity,
        "funding_source_used": funding_source_used,
        "limiting_factor": limiting_factor,
    }

    action_ladder.insert(0, "action_name", action_name)
    action_ladder.insert(0, "scenario_name", scenario["scenario_name"])
    action_ladder.insert(0, "scenario_id", scenario["scenario_id"])

    return summary, action_ladder


def run_strategy_comparison() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Evaluate every strategy action under every stress scenario.
    """
    deposits = read_table("deposits")
    assets = read_table("assets")
    funding_sources = read_table("funding_sources")
    cashflows = read_table("cashflows")
    scenarios = read_table("stress_scenarios")
    actions = read_table("strategy_actions")

    summaries: list[dict[str, float | int | str]] = []
    ladders: list[pd.DataFrame] = []

    for _, scenario in scenarios.sort_values("scenario_id").iterrows():
        stressed_deposits = calculate_stressed_deposit_runoff(deposits, scenario)
        stressed_assets = calculate_stressed_assets(assets, scenario)
        stressed_funding = calculate_stressed_funding(funding_sources, scenario)
        stressed_deposit_runoff = float(stressed_deposits["stressed_runoff_amount"].sum())

        for _, action in actions.sort_values("action_id").iterrows():
            summary, ladder = evaluate_strategy(
                scenario=scenario,
                action=action,
                stressed_assets=stressed_assets,
                stressed_funding=stressed_funding,
                cashflows=cashflows,
                stressed_deposit_runoff=stressed_deposit_runoff,
            )
            summaries.append(summary)
            ladders.append(ladder)

    summary_df = pd.DataFrame(summaries)
    ladder_df = pd.concat(ladders, ignore_index=True)
    scored_summary_df = score_strategies(summary_df)

    return scored_summary_df, ladder_df


def save_outputs(summary_df: pd.DataFrame, ladder_df: pd.DataFrame) -> None:
    """
    Save strategy outputs as CSV files.
    """
    TABLE_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    summary_path = TABLE_OUTPUT_DIR / "strategy_comparison_summary.csv"
    ladder_path = TABLE_OUTPUT_DIR / "strategy_cashflow_ladders.csv"
    best_actions_path = TABLE_OUTPUT_DIR / "best_strategy_by_scenario.csv"

    summary_df.to_csv(summary_path, index=False)
    ladder_df.to_csv(ladder_path, index=False)

    best_actions = (
        summary_df[summary_df["strategy_rank"] == 1]
        .sort_values("scenario_id")
        .reset_index(drop=True)
    )
    best_actions.to_csv(best_actions_path, index=False)

    print(f"Saved: {summary_path}")
    print(f"Saved: {ladder_path}")
    print(f"Saved: {best_actions_path}")


def print_best_strategy_summary(summary_df: pd.DataFrame) -> None:
    """
    Print the best-ranked action for each stress scenario.
    """
    best_actions = (
        summary_df[summary_df["strategy_rank"] == 1]
        .sort_values("scenario_id")
        .copy()
    )

    display_cols = [
        "scenario_name",
        "action_name",
        "liquidity_raised",
        "estimated_30d_cost",
        "gap_closed_pct",
        "survival_horizon_days",
        "decision_score",
    ]

    printable = best_actions[display_cols].copy()
    printable["liquidity_raised"] = printable["liquidity_raised"].map(format_money)
    printable["estimated_30d_cost"] = printable["estimated_30d_cost"].map(format_money)
    printable["gap_closed_pct"] = printable["gap_closed_pct"].map(lambda value: f"{value * 100:.1f}%")
    printable["decision_score"] = printable["decision_score"].map(lambda value: f"{value:.3f}")

    print("\n" + "=" * 110)
    print("Best Treasury Strategy by Stress Scenario")
    print("=" * 110)
    print(printable.to_string(index=False))


def print_severe_scenario_detail(summary_df: pd.DataFrame, scenario_name: str = "combined_severe_stress") -> None:
    """
    Print all strategies for a selected severe scenario.
    """
    subset = summary_df[summary_df["scenario_name"] == scenario_name].copy()

    if subset.empty:
        return

    subset = subset.sort_values("strategy_rank")
    display_cols = [
        "strategy_rank",
        "action_name",
        "liquidity_raised",
        "liquidity_after_30d",
        "survival_horizon_days",
        "estimated_30d_cost",
        "limiting_factor",
    ]

    printable = subset[display_cols].copy()
    printable["liquidity_raised"] = printable["liquidity_raised"].map(format_money)
    printable["liquidity_after_30d"] = printable["liquidity_after_30d"].map(format_money)
    printable["estimated_30d_cost"] = printable["estimated_30d_cost"].map(format_money)

    print("\n" + "=" * 110)
    print(f"Strategy Detail: {scenario_name}")
    print("=" * 110)
    print(printable.to_string(index=False))


def main() -> None:
    """
    Run the full strategy comparison engine.
    """
    summary_df, ladder_df = run_strategy_comparison()
    print_best_strategy_summary(summary_df)
    print_severe_scenario_detail(summary_df)
    print("\nExporting strategy comparison outputs...")
    save_outputs(summary_df, ladder_df)


if __name__ == "__main__":
    main()
