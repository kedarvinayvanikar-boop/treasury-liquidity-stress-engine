-- Baseline inspection queries for the Treasury Liquidity Stress Testing & Decision Engine.
-- These are meant for manual learning/inspection in a SQLite client.

-- 1. Deposit base by customer segment and stability category
SELECT *
FROM v_deposit_summary
ORDER BY customer_segment, stability_category;

-- 2. Expected baseline deposit runoff by individual deposit product
SELECT *
FROM v_deposit_runoff_baseline
ORDER BY expected_runoff_amount DESC;

-- 3. Liquid asset buffer after base haircuts
SELECT *
FROM v_liquid_asset_buffer
ORDER BY usable_liquidity_value DESC;

-- 4. Repo collateral capacity from eligible unencumbered securities
SELECT *
FROM v_repo_collateral_capacity
ORDER BY repo_funding_capacity DESC;

-- 5. Funding capacity by funding type
SELECT *
FROM v_funding_capacity
ORDER BY total_capacity DESC;

-- 6. Cash flow ladder with cumulative net cash flow
SELECT *
FROM v_cashflow_ladder
ORDER BY bucket_start_day, bucket_end_day;

-- 7. One-row baseline liquidity metric summary
SELECT *
FROM v_baseline_liquidity_metrics;
