PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS v_baseline_liquidity_metrics;
DROP VIEW IF EXISTS v_30_day_outflows;
DROP VIEW IF EXISTS v_cashflow_ladder;
DROP VIEW IF EXISTS v_cashflow_bucket_summary;
DROP VIEW IF EXISTS v_funding_capacity;
DROP VIEW IF EXISTS v_repo_collateral_capacity;
DROP VIEW IF EXISTS v_liquid_asset_buffer;
DROP VIEW IF EXISTS v_asset_liquidity_summary;
DROP VIEW IF EXISTS v_deposit_runoff_baseline;
DROP VIEW IF EXISTS v_deposit_summary;

CREATE VIEW v_deposit_summary AS
SELECT
    customer_segment,
    stability_category,
    insured_flag,
    COUNT(*) AS account_count,
    ROUND(SUM(balance), 2) AS total_balance,
    ROUND(AVG(base_runoff_pct), 4) AS avg_base_runoff_pct,
    ROUND(SUM(balance * base_runoff_pct), 2) AS expected_baseline_runoff
FROM deposits
GROUP BY customer_segment, stability_category, insured_flag;

CREATE VIEW v_deposit_runoff_baseline AS
SELECT
    deposit_id,
    customer_segment,
    product_type,
    balance,
    base_runoff_pct,
    ROUND(balance * base_runoff_pct, 2) AS expected_runoff_amount,
    ROUND(balance - (balance * base_runoff_pct), 2) AS post_runoff_balance
FROM deposits;

CREATE VIEW v_asset_liquidity_summary AS
SELECT
    liquidity_class,
    encumbered_flag,
    eligible_for_repo,
    COUNT(*) AS asset_count,
    ROUND(SUM(market_value), 2) AS total_market_value,
    ROUND(AVG(base_haircut_pct), 4) AS avg_base_haircut_pct,
    ROUND(SUM(market_value * (1 - base_haircut_pct)), 2) AS haircut_adjusted_value
FROM assets
GROUP BY liquidity_class, encumbered_flag, eligible_for_repo;

CREATE VIEW v_liquid_asset_buffer AS
SELECT
    asset_id,
    asset_type,
    liquidity_class,
    market_value,
    base_haircut_pct,
    encumbered_flag,
    eligible_for_repo,
    CASE
        WHEN liquidity_class IN ('cash', 'level_1', 'level_2a', 'level_2b')
             AND encumbered_flag = 0
        THEN 1
        ELSE 0
    END AS available_for_liquidity,
    ROUND(
        CASE
            WHEN liquidity_class IN ('cash', 'level_1', 'level_2a', 'level_2b')
                 AND encumbered_flag = 0
            THEN market_value * (1 - base_haircut_pct)
            ELSE 0
        END,
        2
    ) AS usable_liquidity_value
FROM assets;

CREATE VIEW v_repo_collateral_capacity AS
SELECT
    asset_id,
    asset_type,
    liquidity_class,
    market_value,
    base_haircut_pct,
    ROUND(market_value * (1 - base_haircut_pct), 2) AS repo_funding_capacity
FROM assets
WHERE eligible_for_repo = 1
  AND encumbered_flag = 0
  AND liquidity_class IN ('level_1', 'level_2a', 'level_2b');

CREATE VIEW v_funding_capacity AS
SELECT
    funding_type,
    secured_flag,
    COUNT(*) AS source_count,
    ROUND(SUM(max_capacity), 2) AS total_capacity,
    ROUND(SUM(max_capacity * base_rate_pct) / SUM(max_capacity), 4) AS weighted_avg_rate_pct
FROM funding_sources
GROUP BY funding_type, secured_flag;

CREATE VIEW v_cashflow_bucket_summary AS
SELECT
    bucket_start_day,
    bucket_end_day,
    ROUND(SUM(CASE WHEN flow_type = 'inflow' THEN amount ELSE 0 END), 2) AS total_inflows,
    ROUND(SUM(CASE WHEN flow_type = 'outflow' THEN amount ELSE 0 END), 2) AS total_outflows,
    ROUND(
        SUM(CASE WHEN flow_type = 'inflow' THEN amount ELSE 0 END)
        - SUM(CASE WHEN flow_type = 'outflow' THEN amount ELSE 0 END),
        2
    ) AS net_cashflow
FROM cashflows
GROUP BY bucket_start_day, bucket_end_day;

CREATE VIEW v_cashflow_ladder AS
SELECT
    bucket_start_day,
    bucket_end_day,
    total_inflows,
    total_outflows,
    net_cashflow,
    ROUND(
        SUM(net_cashflow) OVER (
            ORDER BY bucket_start_day, bucket_end_day
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ),
        2
    ) AS cumulative_net_cashflow
FROM v_cashflow_bucket_summary;

CREATE VIEW v_30_day_outflows AS
SELECT
    ROUND(SUM(CASE WHEN flow_type = 'outflow' THEN amount ELSE 0 END), 2) AS contractual_outflows_30d,
    ROUND(SUM(CASE WHEN flow_type = 'inflow' THEN amount ELSE 0 END), 2) AS contractual_inflows_30d,
    ROUND(
        SUM(CASE WHEN flow_type = 'outflow' THEN amount ELSE 0 END)
        - SUM(CASE WHEN flow_type = 'inflow' THEN amount ELSE 0 END),
        2
    ) AS contractual_net_outflows_30d
FROM cashflows
WHERE bucket_end_day <= 30;

CREATE VIEW v_baseline_liquidity_metrics AS
WITH
liquid_assets AS (
    SELECT COALESCE(SUM(usable_liquidity_value), 0) AS liquid_asset_buffer
    FROM v_liquid_asset_buffer
),
repo_capacity AS (
    SELECT COALESCE(SUM(repo_funding_capacity), 0) AS repo_capacity
    FROM v_repo_collateral_capacity
),
deposits_base AS (
    SELECT
        COALESCE(SUM(balance), 0) AS total_deposits,
        COALESCE(SUM(balance * base_runoff_pct), 0) AS baseline_deposit_runoff
    FROM deposits
),
cashflow_30d AS (
    SELECT
        contractual_outflows_30d,
        contractual_inflows_30d,
        contractual_net_outflows_30d
    FROM v_30_day_outflows
),
funding AS (
    SELECT COALESCE(SUM(max_capacity), 0) AS total_funding_capacity
    FROM funding_sources
)
SELECT
    ROUND(liquid_assets.liquid_asset_buffer, 2) AS liquid_asset_buffer,
    ROUND(repo_capacity.repo_capacity, 2) AS repo_capacity,
    ROUND(deposits_base.total_deposits, 2) AS total_deposits,
    ROUND(deposits_base.baseline_deposit_runoff, 2) AS baseline_deposit_runoff,
    ROUND(cashflow_30d.contractual_outflows_30d, 2) AS contractual_outflows_30d,
    ROUND(cashflow_30d.contractual_inflows_30d, 2) AS contractual_inflows_30d,
    ROUND(cashflow_30d.contractual_net_outflows_30d, 2) AS contractual_net_outflows_30d,
    ROUND(cashflow_30d.contractual_net_outflows_30d + deposits_base.baseline_deposit_runoff, 2) AS total_30d_net_stress_need,
    ROUND(
        liquid_assets.liquid_asset_buffer /
        NULLIF(cashflow_30d.contractual_net_outflows_30d + deposits_base.baseline_deposit_runoff, 0),
        4
    ) AS short_term_coverage_ratio,
    ROUND(funding.total_funding_capacity, 2) AS total_funding_capacity
FROM liquid_assets, repo_capacity, deposits_base, cashflow_30d, funding;
