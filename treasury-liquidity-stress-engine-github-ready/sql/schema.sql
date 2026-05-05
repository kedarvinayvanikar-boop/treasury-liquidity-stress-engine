PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS strategy_actions;
DROP TABLE IF EXISTS stress_scenarios;
DROP TABLE IF EXISTS cashflows;
DROP TABLE IF EXISTS funding_sources;
DROP TABLE IF EXISTS assets;
DROP TABLE IF EXISTS deposits;

CREATE TABLE deposits (
    deposit_id INTEGER PRIMARY KEY,
    customer_segment TEXT NOT NULL CHECK (
        customer_segment IN ('retail', 'commercial', 'corporate', 'institutional')
    ),
    product_type TEXT NOT NULL,
    balance REAL NOT NULL CHECK (balance >= 0),
    insured_flag INTEGER NOT NULL CHECK (insured_flag IN (0, 1)),
    stability_category TEXT NOT NULL CHECK (
        stability_category IN ('stable', 'moderate', 'unstable')
    ),
    base_runoff_pct REAL NOT NULL CHECK (
        base_runoff_pct >= 0 AND base_runoff_pct <= 1
    )
);

CREATE TABLE assets (
    asset_id INTEGER PRIMARY KEY,
    asset_type TEXT NOT NULL,
    liquidity_class TEXT NOT NULL CHECK (
        liquidity_class IN ('cash', 'level_1', 'level_2a', 'level_2b', 'illiquid')
    ),
    market_value REAL NOT NULL CHECK (market_value >= 0),
    base_haircut_pct REAL NOT NULL CHECK (
        base_haircut_pct >= 0 AND base_haircut_pct <= 1
    ),
    encumbered_flag INTEGER NOT NULL CHECK (encumbered_flag IN (0, 1)),
    eligible_for_repo INTEGER NOT NULL CHECK (eligible_for_repo IN (0, 1))
);

CREATE TABLE funding_sources (
    funding_id INTEGER PRIMARY KEY,
    funding_type TEXT NOT NULL CHECK (
        funding_type IN ('wholesale_unsecured', 'repo_secured', 'contingent_credit_line')
    ),
    max_capacity REAL NOT NULL CHECK (max_capacity >= 0),
    base_rate_pct REAL NOT NULL CHECK (base_rate_pct >= 0),
    secured_flag INTEGER NOT NULL CHECK (secured_flag IN (0, 1))
);

CREATE TABLE cashflows (
    cashflow_id INTEGER PRIMARY KEY,
    flow_name TEXT NOT NULL,
    flow_type TEXT NOT NULL CHECK (flow_type IN ('inflow', 'outflow')),
    bucket_start_day INTEGER NOT NULL CHECK (bucket_start_day >= 0),
    bucket_end_day INTEGER NOT NULL CHECK (bucket_end_day >= bucket_start_day),
    amount REAL NOT NULL CHECK (amount >= 0)
);

CREATE TABLE stress_scenarios (
    scenario_id INTEGER PRIMARY KEY,
    scenario_name TEXT NOT NULL UNIQUE,
    retail_runoff_multiplier REAL NOT NULL CHECK (retail_runoff_multiplier >= 0),
    commercial_runoff_multiplier REAL NOT NULL CHECK (commercial_runoff_multiplier >= 0),
    corporate_runoff_multiplier REAL NOT NULL CHECK (corporate_runoff_multiplier >= 0),
    institutional_runoff_multiplier REAL NOT NULL CHECK (institutional_runoff_multiplier >= 0),
    asset_haircut_addon_pct REAL NOT NULL CHECK (
        asset_haircut_addon_pct >= 0 AND asset_haircut_addon_pct <= 1
    ),
    funding_spread_shock_bps REAL NOT NULL CHECK (funding_spread_shock_bps >= 0)
);

CREATE TABLE strategy_actions (
    action_id INTEGER PRIMARY KEY,
    action_name TEXT NOT NULL UNIQUE CHECK (
        action_name IN ('do_nothing', 'borrow_wholesale', 'repo_securities', 'sell_liquid_assets')
    ),
    action_description TEXT NOT NULL,
    target_funding_amount REAL NOT NULL CHECK (target_funding_amount >= 0),
    uses_assets INTEGER NOT NULL CHECK (uses_assets IN (0, 1)),
    uses_external_funding INTEGER NOT NULL CHECK (uses_external_funding IN (0, 1))
);

CREATE INDEX idx_deposits_segment
ON deposits(customer_segment);

CREATE INDEX idx_deposits_stability
ON deposits(stability_category);

CREATE INDEX idx_assets_liquidity_class
ON assets(liquidity_class);

CREATE INDEX idx_assets_repo_eligible
ON assets(eligible_for_repo);

CREATE INDEX idx_cashflows_bucket
ON cashflows(bucket_start_day, bucket_end_day);

CREATE INDEX idx_cashflows_type
ON cashflows(flow_type);
