PRAGMA foreign_keys = ON;

INSERT INTO deposits (
    deposit_id,
    customer_segment,
    product_type,
    balance,
    insured_flag,
    stability_category,
    base_runoff_pct
) VALUES
    (1, 'retail', 'insured_chequing', 12500000, 1, 'stable', 0.03),
    (2, 'retail', 'insured_savings', 18000000, 1, 'stable', 0.04),
    (3, 'retail', 'term_deposit', 22000000, 1, 'stable', 0.02),
    (4, 'retail', 'uninsured_savings', 9500000, 0, 'moderate', 0.08),
    (5, 'retail', 'high_net_worth_savings', 13500000, 0, 'moderate', 0.10),
    (6, 'retail', 'brokered_deposit', 7500000, 0, 'unstable', 0.18),

    (7, 'commercial', 'operating_account', 15500000, 0, 'moderate', 0.12),
    (8, 'commercial', 'payroll_account', 11000000, 0, 'moderate', 0.10),
    (9, 'commercial', 'merchant_services_deposit', 8600000, 0, 'moderate', 0.13),
    (10, 'commercial', 'excess_cash_deposit', 10200000, 0, 'unstable', 0.22),
    (11, 'commercial', 'short_term_deposit', 6700000, 0, 'unstable', 0.24),

    (12, 'corporate', 'operating_deposit', 24500000, 0, 'moderate', 0.16),
    (13, 'corporate', 'treasury_deposit', 28000000, 0, 'unstable', 0.28),
    (14, 'corporate', 'non_operating_deposit', 31000000, 0, 'unstable', 0.32),
    (15, 'corporate', 'escrow_deposit', 14500000, 0, 'moderate', 0.14),
    (16, 'corporate', 'short_term_cash_management', 17500000, 0, 'unstable', 0.30),

    (17, 'institutional', 'asset_manager_cash', 23000000, 0, 'unstable', 0.35),
    (18, 'institutional', 'pension_operating_deposit', 16500000, 0, 'moderate', 0.18),
    (19, 'institutional', 'hedge_fund_cash', 21500000, 0, 'unstable', 0.40),
    (20, 'institutional', 'custody_cash_balance', 19000000, 0, 'moderate', 0.20);

INSERT INTO assets (
    asset_id,
    asset_type,
    liquidity_class,
    market_value,
    base_haircut_pct,
    encumbered_flag,
    eligible_for_repo
) VALUES
    (1, 'cash', 'cash', 28000000, 0.00, 0, 0),
    (2, 'central_bank_reserves', 'cash', 42000000, 0.00, 0, 0),
    (3, 'treasury_bills', 'level_1', 35000000, 0.01, 0, 1),
    (4, 'government_bonds_short', 'level_1', 41000000, 0.02, 0, 1),
    (5, 'government_bonds_long', 'level_1', 28500000, 0.04, 0, 1),
    (6, 'covered_bonds', 'level_2a', 18000000, 0.07, 0, 1),
    (7, 'agency_bonds', 'level_2a', 22500000, 0.06, 0, 1),
    (8, 'investment_grade_corporate_bonds', 'level_2b', 19500000, 0.12, 0, 1),
    (9, 'investment_grade_corporate_bonds', 'level_2b', 15800000, 0.12, 1, 1),
    (10, 'equity_index_etf', 'level_2b', 9200000, 0.20, 0, 0),
    (11, 'residential_mortgages', 'illiquid', 76000000, 0.35, 0, 0),
    (12, 'commercial_loans', 'illiquid', 54000000, 0.45, 0, 0),
    (13, 'consumer_loans', 'illiquid', 29500000, 0.50, 0, 0),
    (14, 'small_business_loans', 'illiquid', 21500000, 0.55, 0, 0),
    (15, 'treasury_bills', 'level_1', 16000000, 0.01, 1, 1),
    (16, 'government_bonds_short', 'level_1', 13000000, 0.02, 0, 1),
    (17, 'covered_bonds', 'level_2a', 11500000, 0.07, 1, 1),
    (18, 'cash', 'cash', 7000000, 0.00, 0, 0),
    (19, 'agency_bonds', 'level_2a', 9800000, 0.06, 0, 1),
    (20, 'investment_grade_corporate_bonds', 'level_2b', 12200000, 0.12, 0, 1);

INSERT INTO funding_sources (
    funding_id,
    funding_type,
    max_capacity,
    base_rate_pct,
    secured_flag
) VALUES
    (1, 'wholesale_unsecured', 80000000, 0.0525, 0),
    (2, 'repo_secured', 95000000, 0.0410, 1),
    (3, 'contingent_credit_line', 60000000, 0.0680, 0),
    (4, 'wholesale_unsecured', 45000000, 0.0575, 0);

INSERT INTO cashflows (
    cashflow_id,
    flow_name,
    flow_type,
    bucket_start_day,
    bucket_end_day,
    amount
) VALUES
    (1, 'loan_repayments_0_7d', 'inflow', 0, 7, 18000000),
    (2, 'securities_maturities_0_7d', 'inflow', 0, 7, 9000000),
    (3, 'client_payments_0_7d', 'outflow', 0, 7, 31000000),
    (4, 'wholesale_maturity_0_7d', 'outflow', 0, 7, 22000000),

    (5, 'loan_repayments_8_14d', 'inflow', 8, 14, 13500000),
    (6, 'securities_maturities_8_14d', 'inflow', 8, 14, 6500000),
    (7, 'client_payments_8_14d', 'outflow', 8, 14, 26500000),
    (8, 'derivative_collateral_8_14d', 'outflow', 8, 14, 9500000),

    (9, 'loan_repayments_15_30d', 'inflow', 15, 30, 26000000),
    (10, 'securities_maturities_15_30d', 'inflow', 15, 30, 14000000),
    (11, 'client_payments_15_30d', 'outflow', 15, 30, 38000000),
    (12, 'wholesale_maturity_15_30d', 'outflow', 15, 30, 30000000),

    (13, 'loan_repayments_31_60d', 'inflow', 31, 60, 36000000),
    (14, 'term_deposit_rolloff_31_60d', 'outflow', 31, 60, 28000000),
    (15, 'wholesale_maturity_31_60d', 'outflow', 31, 60, 33000000),

    (16, 'loan_repayments_61_90d', 'inflow', 61, 90, 42000000),
    (17, 'securities_maturities_61_90d', 'inflow', 61, 90, 22000000),
    (18, 'term_deposit_rolloff_61_90d', 'outflow', 61, 90, 39000000),
    (19, 'operating_expenses_61_90d', 'outflow', 61, 90, 12500000);

INSERT INTO stress_scenarios (
    scenario_id,
    scenario_name,
    retail_runoff_multiplier,
    commercial_runoff_multiplier,
    corporate_runoff_multiplier,
    institutional_runoff_multiplier,
    asset_haircut_addon_pct,
    funding_spread_shock_bps
) VALUES
    (1, 'baseline_no_stress', 1.00, 1.00, 1.00, 1.00, 0.000, 0),
    (2, 'mild_deposit_pressure', 1.25, 1.35, 1.45, 1.50, 0.010, 50),
    (3, 'moderate_corporate_runoff', 1.50, 1.75, 2.00, 2.25, 0.020, 100),
    (4, 'severe_corporate_runoff', 1.75, 2.25, 2.75, 3.00, 0.035, 150),
    (5, 'institutional_flight', 1.30, 1.60, 2.25, 3.25, 0.030, 125),
    (6, 'market_liquidity_shock', 1.25, 1.60, 1.90, 2.20, 0.060, 175),
    (7, 'funding_market_freeze', 1.40, 1.80, 2.30, 2.70, 0.050, 250),
    (8, 'retail_confidence_shock', 2.25, 1.45, 1.65, 1.80, 0.025, 100),
    (9, 'combined_severe_stress', 2.00, 2.50, 3.25, 3.75, 0.080, 300),
    (10, 'extreme_tail_scenario', 2.50, 3.00, 4.00, 4.50, 0.100, 400);

INSERT INTO strategy_actions (
    action_id,
    action_name,
    action_description,
    target_funding_amount,
    uses_assets,
    uses_external_funding
) VALUES
    (1, 'do_nothing', 'No treasury action is taken; liquidity position evolves under the stress scenario only.', 0, 0, 0),
    (2, 'borrow_wholesale', 'Raise unsecured wholesale funding up to the target amount, subject to available capacity and stressed funding cost.', 50000000, 0, 1),
    (3, 'repo_securities', 'Raise secured funding by pledging eligible unencumbered securities after applying stressed collateral haircuts.', 50000000, 1, 1),
    (4, 'sell_liquid_assets', 'Sell available liquid securities to raise cash, reducing future liquidity flexibility.', 50000000, 1, 0);
