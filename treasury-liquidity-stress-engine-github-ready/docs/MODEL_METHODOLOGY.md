# Model Methodology

This project is a simplified treasury liquidity simulation. It is designed to connect database design, liquidity risk concepts, and decision-oriented analytics.

## 1. Baseline Liquidity Position

The baseline analytics layer calculates:

- total deposits by customer segment
- baseline expected runoff
- haircut-adjusted liquid asset buffer
- repo collateral capacity
- funding source capacity
- cash-flow ladder by maturity bucket
- short-term coverage ratio

The simplified short-term coverage ratio is:

```text
Short-term coverage ratio = Stressed liquid asset buffer / Total 30-day net stress need
```

## 2. Deposit Runoff Stress

Each deposit record has a baseline runoff percentage. Scenario multipliers increase or decrease runoff by segment.

```text
Stressed runoff amount = Deposit balance × Base runoff percentage × Scenario runoff multiplier
```

The project allocates stressed deposit runoff across the first 30 days:

| Bucket | Allocation |
|---|---:|
| 0-7 days | 40% |
| 8-14 days | 30% |
| 15-30 days | 30% |

## 3. Asset Haircut Stress

A haircut reduces the usable liquidity value of an asset.

```text
Usable value = Market value × (1 - haircut)
```

A stress scenario can add a haircut shock:

```text
Stressed haircut = Base haircut + Scenario haircut add-on
```

This captures the idea that securities may generate less funding during stressed market conditions.

## 4. Funding Spread Stress

Funding spread shocks increase borrowing rates.

```text
Stressed funding rate = Base rate + (Spread shock bps / 10,000)
```

For example, a 150 bps spread shock increases funding cost by 1.50 percentage points.

## 5. Cash Flow Ladder

The model groups contractual inflows and outflows by bucket and calculates net cash flow:

```text
Net cash flow = Inflows - Outflows
```

It then calculates cumulative net cash flow over time. This shows where liquidity pressure builds.

## 6. Survival Horizon

Survival horizon estimates how long liquidity remains positive after stress and any treasury action.

Simplified logic:

1. Start with immediate cash buffer plus liquidity raised by the action.
2. Subtract stressed net cash outflows across time buckets.
3. Identify the first bucket where liquidity becomes negative.

## 7. Treasury Strategy Comparison

The model compares four actions:

| Action | Model Treatment |
|---|---|
| Do nothing | Raises no additional liquidity. |
| Borrow wholesale | Raises unsecured funding and applies stressed borrowing cost. |
| Repo securities | Raises secured funding using repo-eligible collateral and stressed repo rates. |
| Sell liquid assets | Converts eligible assets into cash and applies an estimated liquidation cost. |

Each action is evaluated by:

- liquidity raised
- 30-day cost
- liquidity gap closed
- liquidity after 30 days
- survival horizon
- decision score

## 8. Decision Score

The decision score is an explainable ranking framework. It rewards higher survival horizon and higher gap closure, while penalizing higher cost.

The score is not intended to be a production optimization model. It is a transparent way to compare treasury actions under common assumptions.

## 9. Limitations

This model is intentionally simplified. It does not include:

- full regulatory LCR or NSFR classifications
- real-time payment data
- actual bank data
- stochastic deposit behavior
- legal/entity-specific liquidity constraints
- counterparty concentration limits
- central bank facility eligibility rules

The purpose is to demonstrate the mechanics of liquidity stress testing and treasury decision support using a reproducible technical system.
