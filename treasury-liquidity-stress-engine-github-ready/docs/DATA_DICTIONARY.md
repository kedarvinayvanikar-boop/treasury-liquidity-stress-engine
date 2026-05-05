# Data Dictionary

This project uses a normalized SQLite database with synthetic treasury data. The database is generated from `sql/schema.sql` and populated by `sql/seed_data.sql`.

## `deposits`

| Column | Meaning |
|---|---|
| `deposit_id` | Unique deposit record identifier. |
| `customer_segment` | Customer segment: retail, commercial, corporate, or institutional. |
| `product_type` | Deposit product/category. |
| `balance` | Synthetic deposit balance. |
| `insured_flag` | Indicates whether the deposit is treated as insured/stable. |
| `stability_category` | Stable, moderate, or unstable. |
| `base_runoff_pct` | Baseline expected runoff percentage before scenario multipliers. |

## `assets`

| Column | Meaning |
|---|---|
| `asset_id` | Unique asset record identifier. |
| `asset_type` | Asset category such as cash, government bond, corporate bond, or loan. |
| `liquidity_class` | Liquidity classification: cash, level_1, level_2a, level_2b, or illiquid. |
| `market_value` | Synthetic market value. |
| `base_haircut_pct` | Baseline haircut applied to estimate usable liquidity value. |
| `encumbered_flag` | Indicates whether the asset is already pledged or unavailable. |
| `eligible_for_repo` | Indicates whether the asset can be used for repo funding. |

## `funding_sources`

| Column | Meaning |
|---|---|
| `funding_id` | Unique funding source identifier. |
| `funding_type` | Funding category such as wholesale unsecured, repo secured, or contingent credit line. |
| `max_capacity` | Maximum available funding amount. |
| `base_rate_pct` | Baseline annualized funding rate. |
| `secured_flag` | Indicates whether the source requires collateral. |

## `cashflows`

| Column | Meaning |
|---|---|
| `cashflow_id` | Unique cash-flow record identifier. |
| `flow_name` | Description of the inflow or outflow. |
| `flow_type` | Inflow or outflow. |
| `bucket_start_day` | Start day of the maturity bucket. |
| `bucket_end_day` | End day of the maturity bucket. |
| `amount` | Synthetic cash-flow amount. |

## `stress_scenarios`

| Column | Meaning |
|---|---|
| `scenario_id` | Unique scenario identifier. |
| `scenario_name` | Scenario name. |
| `retail_runoff_multiplier` | Multiplier applied to baseline retail runoff. |
| `commercial_runoff_multiplier` | Multiplier applied to baseline commercial runoff. |
| `corporate_runoff_multiplier` | Multiplier applied to baseline corporate runoff. |
| `institutional_runoff_multiplier` | Multiplier applied to baseline institutional runoff. |
| `asset_haircut_addon_pct` | Additional haircut applied to liquid assets under stress. |
| `funding_spread_shock_bps` | Funding spread shock in basis points. |

## `strategy_actions`

| Column | Meaning |
|---|---|
| `action_id` | Unique action identifier. |
| `action_name` | Treasury action name. |
| `action_description` | Plain-English action description. |
| `target_funding_amount` | Target amount the action attempts to raise. |
| `uses_assets` | Whether the action consumes/uses assets. |
| `uses_external_funding` | Whether the action uses external funding markets. |
