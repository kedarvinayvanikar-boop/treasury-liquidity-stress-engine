from pathlib import Path
import sqlite3
import sys

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "treasury.db"
OUTPUT_TABLES = PROJECT_ROOT / "outputs" / "tables"
OUTPUT_CHARTS = PROJECT_ROOT / "outputs" / "charts"

REQUIRED_TABLES = {
    "deposits": 20,
    "assets": 20,
    "funding_sources": 4,
    "cashflows": 19,
    "stress_scenarios": 10,
    "strategy_actions": 4,
}

REQUIRED_OUTPUT_FILES = [
    OUTPUT_TABLES / "baseline_liquidity_metrics.csv",
    OUTPUT_TABLES / "cashflow_ladder.csv",
    OUTPUT_TABLES / "stress_scenario_summary.csv",
    OUTPUT_TABLES / "stress_cashflow_ladders.csv",
    OUTPUT_TABLES / "strategy_comparison_summary.csv",
    OUTPUT_TABLES / "strategy_cashflow_ladders.csv",
    OUTPUT_TABLES / "best_strategy_by_scenario.csv",
    OUTPUT_CHARTS / "stressed_liquid_asset_buffer_by_scenario.png",
    OUTPUT_CHARTS / "short_term_coverage_ratio_by_scenario.png",
    OUTPUT_CHARTS / "baseline_cumulative_cashflow_ladder.png",
    OUTPUT_CHARTS / "severe_scenario_survival_by_strategy.png",
    OUTPUT_CHARTS / "strategy_cost_vs_survival.png",
    OUTPUT_CHARTS / "best_strategy_frequency.png",
]


def validate_database_tables() -> list[str]:
    failures = []

    if not DB_PATH.exists():
        return [f"Missing database file: {DB_PATH}"]

    with sqlite3.connect(DB_PATH) as connection:
        for table_name, expected_min_rows in REQUIRED_TABLES.items():
            query = f"SELECT COUNT(*) FROM {table_name};"
            count = connection.execute(query).fetchone()[0]
            if count < expected_min_rows:
                failures.append(
                    f"Table {table_name} has {count} rows; expected at least {expected_min_rows}."
                )

    return failures


def validate_output_files() -> list[str]:
    failures = []

    for path in REQUIRED_OUTPUT_FILES:
        if not path.exists():
            failures.append(f"Missing output file: {path}")
        elif path.stat().st_size == 0:
            failures.append(f"Output file is empty: {path}")

    return failures


def validate_model_outputs() -> list[str]:
    failures = []

    stress_summary_path = OUTPUT_TABLES / "stress_scenario_summary.csv"
    strategy_summary_path = OUTPUT_TABLES / "strategy_comparison_summary.csv"
    best_strategy_path = OUTPUT_TABLES / "best_strategy_by_scenario.csv"

    if stress_summary_path.exists():
        stress = pd.read_csv(stress_summary_path)
        if len(stress) < 10:
            failures.append("Stress scenario summary should contain at least 10 scenarios.")
        if "short_term_coverage_ratio" not in stress.columns:
            failures.append("Stress summary missing short_term_coverage_ratio column.")
        if "survival_horizon_days" not in stress.columns:
            failures.append("Stress summary missing survival_horizon_days column.")

    if strategy_summary_path.exists():
        strategy = pd.read_csv(strategy_summary_path)
        action_count = strategy["action_name"].nunique() if "action_name" in strategy.columns else 0
        scenario_count = strategy["scenario_name"].nunique() if "scenario_name" in strategy.columns else 0
        if action_count < 4:
            failures.append("Strategy comparison should evaluate at least 4 actions.")
        if scenario_count < 10:
            failures.append("Strategy comparison should evaluate at least 10 scenarios.")
        if "decision_score" not in strategy.columns:
            failures.append("Strategy comparison missing decision_score column.")

    if best_strategy_path.exists():
        best = pd.read_csv(best_strategy_path)
        if len(best) < 10:
            failures.append("Best strategy table should contain one recommendation per scenario.")

    return failures


def main() -> None:
    failures = []
    failures.extend(validate_database_tables())
    failures.extend(validate_output_files())
    failures.extend(validate_model_outputs())

    if failures:
        print("Validation failed.")
        for failure in failures:
            print(f"- {failure}")
        sys.exit(1)

    print("Validation passed.")
    print("Database tables, model outputs, strategy rankings, and charts were created successfully.")


if __name__ == "__main__":
    main()
