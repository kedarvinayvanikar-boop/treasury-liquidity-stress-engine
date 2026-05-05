from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from database import OUTPUTS_DIR


TABLE_OUTPUT_DIR = OUTPUTS_DIR / "tables"
CHART_OUTPUT_DIR = OUTPUTS_DIR / "charts"


def read_output_table(filename: str) -> pd.DataFrame:
    """
    Read a CSV table from outputs/tables.
    """
    path = TABLE_OUTPUT_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Missing required output table: {path}. "
            "Run baseline_metrics.py, stress_engine.py, and strategy_engine.py first."
        )

    return pd.read_csv(path)


def millions(series: pd.Series) -> pd.Series:
    """
    Convert dollar values into millions for readable chart labels.
    """
    return series / 1_000_000


def save_chart(filename: str) -> Path:
    """
    Save the current matplotlib chart to outputs/charts.
    """
    CHART_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = CHART_OUTPUT_DIR / filename
    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close()
    print(f"Saved: {output_path}")
    return output_path


def plot_liquid_asset_buffer_by_scenario() -> Path:
    """
    Plot stressed liquid asset buffer by scenario.
    """
    df = read_output_table("stress_scenario_summary.csv").sort_values("scenario_id")

    plt.figure(figsize=(11, 6))
    plt.bar(df["scenario_name"], millions(df["stressed_liquid_asset_buffer"]))
    plt.title("Stressed Liquid Asset Buffer by Scenario")
    plt.xlabel("Stress Scenario")
    plt.ylabel("Liquid Asset Buffer ($M)")
    plt.xticks(rotation=45, ha="right")

    return save_chart("stressed_liquid_asset_buffer_by_scenario.png")


def plot_coverage_ratio_by_scenario() -> Path:
    """
    Plot short-term coverage ratio by stress scenario.
    """
    df = read_output_table("stress_scenario_summary.csv").sort_values("scenario_id")

    plt.figure(figsize=(11, 6))
    plt.plot(df["scenario_name"], df["short_term_coverage_ratio"], marker="o")
    plt.axhline(y=1.0, linestyle="--", linewidth=1)
    plt.title("Short-Term Coverage Ratio by Scenario")
    plt.xlabel("Stress Scenario")
    plt.ylabel("Coverage Ratio (x)")
    plt.xticks(rotation=45, ha="right")

    return save_chart("short_term_coverage_ratio_by_scenario.png")


def plot_baseline_cashflow_ladder() -> Path:
    """
    Plot baseline cumulative cash flow ladder by maturity bucket.
    """
    df = read_output_table("cashflow_ladder.csv").sort_values("bucket_end_day")
    labels = df["bucket_start_day"].astype(str) + "-" + df["bucket_end_day"].astype(str) + "d"

    plt.figure(figsize=(9, 5))
    plt.plot(labels, millions(df["cumulative_net_cashflow"]), marker="o")
    plt.axhline(y=0, linestyle="--", linewidth=1)
    plt.title("Baseline Cumulative Cash Flow Ladder")
    plt.xlabel("Maturity Bucket")
    plt.ylabel("Cumulative Net Cash Flow ($M)")

    return save_chart("baseline_cumulative_cashflow_ladder.png")


def plot_strategy_survival_for_severe_scenario(
    scenario_name: str = "combined_severe_stress",
) -> Path:
    """
    Plot survival horizon for each strategy under a selected severe scenario.
    """
    df = read_output_table("strategy_comparison_summary.csv")
    subset = df[df["scenario_name"] == scenario_name].sort_values("strategy_rank")

    if subset.empty:
        raise ValueError(f"Scenario not found in strategy output: {scenario_name}")

    plt.figure(figsize=(9, 5))
    plt.bar(subset["action_name"], subset["survival_horizon_days"])
    plt.title(f"Survival Horizon by Strategy: {scenario_name}")
    plt.xlabel("Treasury Action")
    plt.ylabel("Survival Horizon (Days)")
    plt.xticks(rotation=20, ha="right")

    return save_chart("severe_scenario_survival_by_strategy.png")


def plot_strategy_cost_vs_survival() -> Path:
    """
    Plot estimated 30-day cost against survival horizon across all strategies.
    """
    df = read_output_table("strategy_comparison_summary.csv")

    plt.figure(figsize=(9, 6))
    plt.scatter(millions(df["estimated_30d_cost"]), df["survival_horizon_days"])
    plt.title("Strategy Trade-Off: Funding Cost vs Survival Horizon")
    plt.xlabel("Estimated 30-Day Cost ($M)")
    plt.ylabel("Survival Horizon (Days)")

    return save_chart("strategy_cost_vs_survival.png")


def plot_best_strategy_frequency() -> Path:
    """
    Plot how often each strategy ranks first across stress scenarios.
    """
    df = read_output_table("best_strategy_by_scenario.csv")
    counts = df["action_name"].value_counts().sort_values(ascending=False)

    plt.figure(figsize=(8, 5))
    plt.bar(counts.index, counts.values)
    plt.title("Best-Ranked Treasury Action Frequency")
    plt.xlabel("Treasury Action")
    plt.ylabel("Number of Scenarios Ranked #1")
    plt.xticks(rotation=20, ha="right")

    return save_chart("best_strategy_frequency.png")


def create_all_charts() -> list[Path]:
    """
    Create all project charts and return their file paths.
    """
    chart_paths = [
        plot_liquid_asset_buffer_by_scenario(),
        plot_coverage_ratio_by_scenario(),
        plot_baseline_cashflow_ladder(),
        plot_strategy_survival_for_severe_scenario(),
        plot_strategy_cost_vs_survival(),
        plot_best_strategy_frequency(),
    ]

    return chart_paths


def main() -> None:
    """
    Generate all visualization outputs.
    """
    print("Generating project charts...")
    create_all_charts()
    print("Visualization generation complete.")


if __name__ == "__main__":
    main()
