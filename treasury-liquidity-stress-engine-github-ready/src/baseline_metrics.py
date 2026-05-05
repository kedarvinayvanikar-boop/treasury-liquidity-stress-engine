import pandas as pd

from database import DB_PATH, OUTPUTS_DIR, get_connection


TABLE_OUTPUT_DIR = OUTPUTS_DIR / "tables"


def read_sql(query: str) -> pd.DataFrame:
    """
    Read a SQL query into a pandas DataFrame.
    """
    with get_connection(DB_PATH) as connection:
        return pd.read_sql_query(query, connection)


def save_table(df: pd.DataFrame, filename: str) -> None:
    """
    Save a DataFrame to the outputs/tables folder as a CSV file.
    """
    TABLE_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = TABLE_OUTPUT_DIR / filename
    df.to_csv(output_path, index=False)
    print(f"Saved: {output_path}")


def format_money(value: float) -> str:
    """
    Format large dollar values in millions for command-line readability.
    """
    return f"${value / 1_000_000:,.2f}M"


def print_section(title: str) -> None:
    """
    Print a clean section heading.
    """
    print("\n" + "=" * 88)
    print(title)
    print("=" * 88)


def export_baseline_tables() -> None:
    """
    Export key baseline analytics views to CSV files.
    """
    exports = {
        "deposit_summary.csv": "SELECT * FROM v_deposit_summary;",
        "asset_liquidity_summary.csv": "SELECT * FROM v_asset_liquidity_summary;",
        "liquid_asset_buffer.csv": "SELECT * FROM v_liquid_asset_buffer;",
        "repo_collateral_capacity.csv": "SELECT * FROM v_repo_collateral_capacity;",
        "funding_capacity.csv": "SELECT * FROM v_funding_capacity;",
        "cashflow_ladder.csv": "SELECT * FROM v_cashflow_ladder;",
        "baseline_liquidity_metrics.csv": "SELECT * FROM v_baseline_liquidity_metrics;",
    }

    for filename, query in exports.items():
        save_table(read_sql(query), filename)


def print_baseline_summary() -> None:
    """
    Print the main baseline liquidity metrics in recruiter/interview-friendly language.
    """
    metrics = read_sql("SELECT * FROM v_baseline_liquidity_metrics;").iloc[0]
    cashflow_ladder = read_sql("SELECT * FROM v_cashflow_ladder ORDER BY bucket_start_day;")

    print_section("Baseline Liquidity Summary")
    print(f"Liquid asset buffer: {format_money(metrics['liquid_asset_buffer'])}")
    print(f"Repo collateral capacity: {format_money(metrics['repo_capacity'])}")
    print(f"Total deposits: {format_money(metrics['total_deposits'])}")
    print(f"Baseline expected deposit runoff: {format_money(metrics['baseline_deposit_runoff'])}")
    print(f"30-day contractual net outflows: {format_money(metrics['contractual_net_outflows_30d'])}")
    print(f"Total 30-day net stress need: {format_money(metrics['total_30d_net_stress_need'])}")
    print(f"Short-term coverage ratio: {metrics['short_term_coverage_ratio']:.2f}x")
    print(f"Total funding capacity: {format_money(metrics['total_funding_capacity'])}")

    print_section("Cash Flow Ladder")
    print(cashflow_ladder.to_string(index=False))


def main() -> None:
    """
    Run baseline liquidity analytics and export the key tables.
    """
    print_baseline_summary()
    print_section("Exporting Baseline Tables")
    export_baseline_tables()


if __name__ == "__main__":
    main()
