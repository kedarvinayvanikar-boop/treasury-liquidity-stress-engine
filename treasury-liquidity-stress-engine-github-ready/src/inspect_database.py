from database import fetch_all


def print_section(title: str) -> None:
    """
    Print a clean section heading for command-line inspection output.
    """
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def print_rows(query: str) -> None:
    """
    Print query results as simple dictionaries.
    """
    rows = fetch_all(query)

    for row in rows:
        print(dict(row))


def main() -> None:
    """
    Display a quick inspection summary of the seeded treasury database.
    """
    print_section("Deposit balances by customer segment")
    print_rows(
        """
        SELECT
            customer_segment,
            ROUND(SUM(balance), 2) AS total_balance,
            COUNT(*) AS record_count
        FROM deposits
        GROUP BY customer_segment
        ORDER BY total_balance DESC;
        """
    )

    print_section("Asset values by liquidity class")
    print_rows(
        """
        SELECT
            liquidity_class,
            ROUND(SUM(market_value), 2) AS total_market_value,
            COUNT(*) AS record_count
        FROM assets
        GROUP BY liquidity_class
        ORDER BY total_market_value DESC;
        """
    )

    print_section("Funding sources")
    print_rows(
        """
        SELECT
            funding_type,
            ROUND(SUM(max_capacity), 2) AS total_capacity,
            ROUND(AVG(base_rate_pct), 4) AS avg_base_rate_pct
        FROM funding_sources
        GROUP BY funding_type
        ORDER BY total_capacity DESC;
        """
    )

    print_section("Stress scenarios")
    print_rows(
        """
        SELECT
            scenario_id,
            scenario_name,
            funding_spread_shock_bps,
            asset_haircut_addon_pct
        FROM stress_scenarios
        ORDER BY scenario_id;
        """
    )

    print_section("Available SQL analytics views")
    print_rows(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'view'
        ORDER BY name;
        """
    )


if __name__ == "__main__":
    main()
