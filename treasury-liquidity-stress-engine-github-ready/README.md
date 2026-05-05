# Treasury Liquidity Stress Testing & Decision Engine

A SQLite-backed bank treasury simulator that models liquidity stress, funding actions, survival horizon, and strategy ranking through a clean Python pipeline and Streamlit dashboard.

> This project uses fully synthetic data. It is designed as an educational treasury-risk simulation and does not represent any real bank's internal data or liquidity position.

![Dashboard preview](assets/dashboard_preview.png)

## What This Project Does

Banks need to maintain enough usable liquidity to meet obligations during normal and stressed conditions. This project models a simplified bank balance sheet and asks:

**If deposits run off, funding becomes more expensive, and assets receive larger haircuts, which treasury action best preserves liquidity while controlling cost?**

The engine compares four treasury actions:

| Action | Meaning |
|---|---|
| Do nothing | No liquidity action is taken. |
| Borrow wholesale | Raise unsecured funding at a stressed borrowing rate. |
| Repo securities | Pledge eligible securities for secured funding. |
| Sell liquid assets | Convert eligible securities into cash, with an estimated liquidation cost. |

## Core Features

- Normalized SQLite database for deposits, assets, funding sources, cash flows, scenarios, and treasury actions.
- SQL analytics layer using views, CTE-style logic, aggregates, indexes, and window functions.
- Python stress engine for deposit runoff, asset haircut shocks, and funding spread shocks.
- Strategy engine that ranks treasury responses by survival horizon, gap closure, and estimated 30-day cost.
- Streamlit dashboard for interactive scenario exploration.
- Generated output tables and charts included in the repository.

## Dashboard

Run the live dashboard with:

```bash
streamlit run app.py
```

The dashboard includes:

- scenario selector
- KPI cards for liquidity buffer, 30-day stress need, coverage ratio, and best action
- coverage ratio by scenario
- recommended action frequency
- strategy comparison table
- cost versus survival trade-off view
- cash flow ladder and cumulative liquidity pressure chart

## Selected Results

### Baseline Liquidity Metrics

| Metric | Value |
|---|---:|
| Liquid asset buffer | $274.3M |
| Repo collateral capacity | $189.9M |
| Total deposits | $330.5M |
| Baseline expected deposit runoff | $65.3M |
| 30-day contractual net outflows | $70.0M |
| Total 30-day stress need | $135.3M |
| Short-term coverage ratio | 2.03x |
| Total funding capacity | $280.0M |

### Stress Scenario Summary

| Scenario                  | Stressed liquid asset buffer   | 30-day stress need   | Coverage ratio   |   Survival days |
|:--------------------------|:-------------------------------|:---------------------|:-----------------|----------------:|
| Baseline No Stress        | $274.3M                        | $135.3M              | 2.03x            |              90 |
| Mild Deposit Pressure     | $272.2M                        | $164.1M              | 1.66x            |              90 |
| Moderate Corporate Runoff | $270.1M                        | $202.0M              | 1.34x            |              90 |
| Severe Corporate Runoff   | $267.0M                        | $238.8M              | 1.12x            |              90 |
| Institutional Flight      | $268.0M                        | $218.6M              | 1.23x            |              90 |
| Market Liquidity Shock    | $261.8M                        | $195.5M              | 1.34x            |              90 |
| Funding Market Freeze     | $263.9M                        | $218.3M              | 1.21x            |              90 |
| Retail Confidence Shock   | $269.1M                        | $182.7M              | 1.47x            |              90 |
| Combined Severe Stress    | $257.6M                        | $258.4M              | 1.00x            |              30 |
| Extreme Tail Scenario     | $253.4M                        | $275.5M              | 0.92x            |              30 |

### Strategy Comparison Under Combined Severe Stress

| Action             | Liquidity raised   |   Survival days | Estimated 30-day cost   | Gap closed   |   Rank |
|:-------------------|:-------------------|----------------:|:------------------------|:-------------|-------:|
| Repo Securities    | $50.0M             |              14 | $295,833                | 27.6%        |      1 |
| Borrow Wholesale   | $50.0M             |              14 | $351,250                | 27.6%        |      2 |
| Sell Liquid Assets | $50.0M             |              14 | $6,734,068              | 27.6%        |      3 |
| Do Nothing         | $0.0M              |               7 | $0                      | 0.0%         |      4 |

### Baseline Cash Flow Ladder

| Bucket     | Inflows   | Outflows   | Net cash flow   | Cumulative net cash flow   |
|:-----------|:----------|:-----------|:----------------|:---------------------------|
| 0-7 days   | $27.0M    | $53.0M     | $-26.0M         | $-26.0M                    |
| 8-14 days  | $20.0M    | $36.0M     | $-16.0M         | $-42.0M                    |
| 15-30 days | $40.0M    | $68.0M     | $-28.0M         | $-70.0M                    |
| 31-60 days | $36.0M    | $61.0M     | $-25.0M         | $-95.0M                    |
| 61-90 days | $64.0M    | $51.5M     | $12.5M          | $-82.5M                    |

## Visual Outputs

### Short-Term Coverage Ratio by Scenario

![Short-term coverage ratio](outputs/charts/short_term_coverage_ratio_by_scenario.png)

### Strategy Cost vs. Survival Trade-Off

![Strategy cost vs survival](outputs/charts/strategy_cost_vs_survival.png)

### Severe Scenario Survival by Strategy

![Severe scenario survival by strategy](outputs/charts/severe_scenario_survival_by_strategy.png)

## Project Architecture

```text
.
├── app.py                         # Streamlit dashboard
├── CASE_STUDY.md                  # Business and methodology write-up
├── README.md                      # GitHub project overview
├── requirements.txt               # Python dependencies
├── assets/
│   └── dashboard_preview.png      # Dashboard screenshot
├── data/
│   └── treasury.db                # Generated SQLite database with synthetic data
├── docs/
│   ├── DATA_DICTIONARY.md         # Database tables and column definitions
│   └── MODEL_METHODOLOGY.md       # Stress and strategy methodology
├── outputs/
│   ├── charts/                    # Generated chart outputs
│   └── tables/                    # Generated CSV outputs
├── sql/
│   ├── schema.sql                 # Database schema
│   ├── seed_data.sql              # Synthetic seed data
│   ├── views.sql                  # SQL analytics views
│   └── baseline_queries.sql       # Baseline query examples
└── src/
    ├── baseline_metrics.py        # Baseline analytics exporter
    ├── build_database.py          # Database rebuild script
    ├── database.py                # SQLite helper functions
    ├── inspect_database.py        # Database inspection utility
    ├── run_analysis.py            # Full pipeline runner
    ├── strategy_engine.py         # Treasury action comparison engine
    ├── stress_engine.py           # Stress scenario engine
    ├── validate_outputs.py        # Output validation checks
    └── visualizations.py          # Static chart generation
```

## Database Design

| Table | Purpose |
|---|---|
| `deposits` | Stores synthetic deposit balances by customer segment and stability category. |
| `assets` | Stores synthetic cash, securities, and illiquid assets with haircut and repo-eligibility fields. |
| `funding_sources` | Stores wholesale, repo, and backup funding capacities and base rates. |
| `cashflows` | Stores contractual inflows and outflows by maturity bucket. |
| `stress_scenarios` | Stores runoff multipliers, haircut add-ons, and funding spread shocks. |
| `strategy_actions` | Stores the treasury actions evaluated by the decision engine. |

## How to Run Locally

### 1. Clone or download the repository

```bash
git clone <your-repo-url>
cd treasury-liquidity-stress-engine
```

If you are uploading this project manually through GitHub, make sure the files in this ZIP are placed at the **root of the repository**, not inside an extra nested folder.

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the full analysis pipeline

```bash
python src/run_analysis.py
```

If your system uses `python3`, run:

```bash
python3 src/run_analysis.py
```

This command rebuilds the SQLite database, loads synthetic data, creates SQL views, runs baseline analytics, runs stress testing, compares treasury strategies, and generates output charts/tables.

### 4. Validate outputs

```bash
python src/validate_outputs.py
```

Expected output:

```text
Validation passed.
Database tables, model outputs, strategy rankings, and charts were created successfully.
```

### 5. Launch the dashboard

```bash
streamlit run app.py
```

## Methodology Summary

The model evaluates liquidity through four steps:

1. **Baseline balance-sheet setup**  
   The SQLite database stores synthetic deposits, assets, funding sources, and cash-flow buckets.

2. **Stress application**  
   Stress scenarios increase deposit runoff, increase asset haircuts, and widen funding spreads.

3. **Liquidity measurement**  
   The model calculates stressed liquid asset buffer, 30-day stress need, coverage ratio, cumulative cash-flow gap, and survival horizon.

4. **Strategy ranking**  
   Treasury actions are compared by liquidity raised, gap closed, survival horizon, and estimated 30-day cost.

More detail is available in [`docs/MODEL_METHODOLOGY.md`](docs/MODEL_METHODOLOGY.md) and [`CASE_STUDY.md`](CASE_STUDY.md).

## Important Limitations

This is a simplified educational model. It does not implement a full regulatory LCR or NSFR calculation and does not use real bank data. A production-grade system would need more granular contractual cash flows, intraday payment data, counterparty limits, regulatory classifications, behavioral deposit modeling, and governance controls.

## License

This project is licensed under the MIT License. See [`LICENSE`](LICENSE) for details.
