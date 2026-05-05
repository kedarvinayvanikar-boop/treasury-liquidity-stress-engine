# Case Study: Treasury Liquidity Stress Testing & Decision Engine

## Executive Summary

This project builds a simplified bank treasury decision engine using SQLite and Python. The system models a synthetic bank balance sheet, applies liquidity stress scenarios, and compares treasury response actions by survival horizon, funding cost, and gap closure.

The goal is not to predict a real bank's liquidity position. The goal is to demonstrate how a treasury analyst can structure balance-sheet data, apply stress assumptions, and turn liquidity deterioration into decision-oriented outputs.

## Business Problem

A bank can look stable under normal conditions but become vulnerable if several pressures happen together:

- corporate or institutional deposits run off quickly
- funding markets become more expensive
- liquid securities receive larger haircuts
- short-term cash outflows exceed available cash and funding capacity

Treasury teams need to answer a practical question:

> Under stress, which action preserves liquidity most efficiently: do nothing, borrow unsecured, repo securities, or sell liquid assets?

## System Architecture

The project has three layers.

### 1. SQLite Data Layer

The SQLite database stores six core tables:

- `deposits`
- `assets`
- `funding_sources`
- `cashflows`
- `stress_scenarios`
- `strategy_actions`

This structure separates balance-sheet components, contractual cash flows, stress assumptions, and decision actions so the model can be rebuilt and extended cleanly.

### 2. SQL Analytics Layer

The SQL layer creates reusable views for:

- deposit summaries
- baseline deposit runoff
- liquid asset buffer
- repo collateral capacity
- funding capacity
- cash flow ladder
- baseline liquidity metrics

This makes the project database-driven rather than just a pandas notebook.

### 3. Python Simulation Layer

The Python layer:

- rebuilds and seeds the database
- applies deposit runoff multipliers
- applies asset haircut add-ons
- applies funding spread shocks
- recalculates liquidity stress metrics
- compares treasury actions
- exports charts and CSV outputs

## Stress Testing Methodology

The model evaluates 10 scenarios, from baseline conditions to an extreme tail scenario.

Each stress scenario can affect three areas:

1. **Deposit runoff**  
   Deposit balances are stressed by segment. Retail deposits are generally more stable, while corporate and institutional deposits receive larger runoff multipliers.

2. **Asset haircuts**  
   Liquid assets are haircut-adjusted to reflect the idea that securities may generate less cash when sold or pledged during stress.

3. **Funding spread shocks**  
   Funding sources become more expensive as market conditions worsen.

The model allocates stressed deposit runoff across the first 30 days:

- 40% in days 0-7
- 30% in days 8-14
- 30% in days 15-30

This creates a simple cash-flow ladder instead of treating runoff as one lump-sum loss.

## Strategy Comparison Methodology

For each scenario, the engine compares four treasury actions:

1. **Do nothing**  
   No additional liquidity is raised.

2. **Borrow wholesale**  
   The bank raises unsecured funding, increasing liquidity but paying a higher stressed funding cost.

3. **Repo securities**  
   The bank pledges repo-eligible securities for secured funding, increasing liquidity while preserving asset ownership.

4. **Sell liquid assets**  
   The bank sells eligible securities to generate cash, but this reduces balance-sheet flexibility and includes an estimated liquidation cost.

Each action is scored using:

- survival horizon
- percentage of liquidity gap closed
- estimated 30-day cost

The decision score rewards survival and gap closure while penalizing cost.

## Key Results

### Baseline Liquidity Position

The synthetic bank starts with:

- liquid asset buffer: **$274.29M**
- repo collateral capacity: **$189.93M**
- total deposits: **$330.50M**
- baseline expected deposit runoff: **$65.31M**
- 30-day contractual net outflows: **$70.00M**
- total 30-day net stress need: **$135.31M**
- short-term coverage ratio: **2.03x**
- total funding capacity: **$280.00M**

### Stress Scenario Findings

Under the most severe scenarios, liquidity deteriorates materially:

- `combined_severe_stress`: short-term coverage ratio falls to about **1.00x**
- `extreme_tail_scenario`: short-term coverage ratio falls to about **0.92x**

This means the bank's stressed liquidity need can exceed its haircut-adjusted liquid asset buffer.

### Strategy Findings

Across the modeled scenarios, `repo_securities` ranks as the best response because it raises the target liquidity amount at lower estimated 30-day cost than unsecured borrowing or forced asset sales.

In severe scenarios, doing nothing can reduce survival horizon to roughly **7 days**, while funding actions can extend it to roughly **14 days** in the simplified model.

## Interpretation

The model shows that liquidity management is not just about holding liquid assets. It is about deciding how to mobilize liquidity under stress.

The most important insight is that the best treasury action depends on both liquidity raised and the cost/flexibility trade-off:

- unsecured borrowing preserves assets but can become expensive
- repo funding can be efficient if eligible collateral is available
- asset sales generate cash but reduce future flexibility
- doing nothing may preserve cost in the short run but can quickly create a liquidity failure

## Technical Skills Demonstrated

This project demonstrates:

- normalized SQLite schema design
- SQL constraints, indexes, views, CTEs, joins, and window functions
- Python database integration using `sqlite3`
- pandas-based scenario simulation
- vectorized stress calculations
- cash-flow ladder analysis
- survival horizon estimation
- decision scoring and strategy ranking
- automated chart and CSV generation

## Limitations

This is a simplified educational model. It does not attempt to replicate a full regulatory LCR or NSFR calculation, and it does not use confidential bank data.

Main limitations:

- synthetic data only
- simplified deposit runoff assumptions
- simplified asset haircut treatment
- simple decision score rather than a full optimization model
- no real-time transaction feed
- no regulatory capital integration

## Future Improvements

Potential extensions include:

- adding intraday liquidity monitoring
- adding stochastic Monte Carlo runoff paths
- replacing fixed strategy amounts with an optimization solver
- adding counterparty-specific repo constraints
- modeling asset sale market impact more dynamically
- adding regulatory LCR/NSFR classification logic
- adding automated scenario sensitivity reports
