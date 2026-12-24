# SPY Benchmark Review — Strategy Triage

**Status:** Research plan and evidence inventory; no strategy is approved for live trading.  
**Decision standard:** compare every strategy with SPY buy-and-hold over identical dates and a consistent total-return convention.

## 1. Acceptance gates

These are project research thresholds, not promises or proof of future performance.

| Gate | Initial threshold | How it is judged |
|---|---:|---|
| CAGR | Greater than SPY | Same start/end dates, currency, and total-return convention |
| Maximum drawdown | 25% or less | Calculated from the same-frequency equity curves |
| Sharpe ratio | Greater than SPY | Same risk-free-rate assumption and annualization |
| Profit factor | At least 1.50 | Based on a complete, reconciled trade ledger; not meaningful for buy-and-hold's single position |
| Out-of-sample | Positive and robust | Untouched holdout plus walk-forward evaluation |
| Trading frictions | Included | Commission, spread, slippage, and realistic next-bar execution |
| Integrity | No critical bias | No look-ahead, survivorship, repainting, or data leakage |

A strategy can remain useful if it does not beat SPY's raw CAGR but materially improves risk-adjusted performance or drawdown. The primary objective, however, is to seek higher total return while keeping maximum drawdown at or below 25%.

## 2. Existing strategy inventory

| Strategy | Evidence currently available | Initial status | Next action |
|---|---|---|---|
| CRT Weekly Upgraded (BUF 0.5%) | Original source preserved; reusable weekly multi-asset module, CLI and unit tests implemented. Owner-supplied 2020–2026 summary remains unreproduced. | **Implemented; performance unverified** | Run on the exact original data/configuration; reconcile equity curve, switches and benchmark convention; then evaluate holdout and risk metrics |
| MA89 High/Low Channel (4H baseline) | Implemented in QuantLab; no strategy performance result supplied in the repository record | **Not evaluated** | Run against SPY buy-and-hold using identical dates and costs; calculate all acceptance metrics |
| IFVG long-only (4H) | Planned for SPY, QQQ, DIA and GLD; prior run did not execute because required CSV filenames were missing (SPY.csv, QQQ.csv, DIA.csv, GLD.csv) | **Not tested** | Supply correctly named, validated 4H files; rerun with predeclared execution/cost assumptions |

### CRT reported figures (not independently reproduced)

| Metric | CRT Weekly Upgraded | SPY Buy & Hold |
|---|---:|---:|
| Switches | 443 | 1 |
| Final equity | $36,316.04 | $24,768.90 |
| Total return | 263.16% | 147.69% |
| CAGR | 20.37% | 13.93% |
| Maximum drawdown | 24.63% | 31.83% |
| Calmar | 0.83 | 0.44 |

The reported figures suggest that CRT clears the preliminary CAGR and drawdown thresholds. They do **not** establish a pass: Sharpe and profit factor are unavailable, dividend treatment and exact dates are unconfirmed, the 443 switches are not reconciled to a trade ledger, and the original code is now attached and implemented, but the raw data/configuration, exact equity curve and a reconciled trade ledger are still missing. The apparent SPY comparison must also be checked for identical dates, cash exposure, and total-return treatment.

## 3. Fair benchmark protocol

1. Use the exact same start/end timestamps and trading calendar for strategy and SPY.
2. Use adjusted prices and include distributions in total return where applicable. State explicitly if only price return is available.
3. Start both equity curves with the same initial capital and currency.
4. Apply strategy-specific commissions, spread and slippage; do not silently give the strategy more favorable fills than the benchmark.
5. Report exposure, turnover, completed trades, average win/loss, expectancy, profit factor, time under water, and recovery time in addition to CAGR, max drawdown, Sharpe, Sortino and Calmar.
6. Use chronological development/validation/untouched test partitions. Do not tune parameters on the final holdout.
7. Run walk-forward and parameter-sensitivity checks. Record every tested variant to expose multiple-testing and selection bias.
8. Treat missing metrics or missing artifacts as **not evaluated**, never as zero and never as a pass.

## 4. Required evidence before promotion

- Strategy source code and immutable parameter/configuration file.
- Raw OHLCV files, vendor, timeframe, timezone, adjustment policy and retrieval date.
- Trade ledger with signal timestamp, order timestamp, fill price, quantity, fees and exit reason.
- Daily (or consistently sampled) marked-to-market equity curve, including cash.
- Benchmark equity curve using the same dates and return convention.
- Reproducible run command/environment and saved output.

## 5. Current triage decision

1. **CRT:** highest priority for audit because its reported result is already above the preliminary return and drawdown thresholds. It remains unverified until independently reproduced.
2. **MA89:** keep as the existing implemented baseline; do not assume it has an edge until it has a benchmarked result.
3. **IFVG:** do not rank it yet. The prior run produced no valid result, so it needs data before evaluation.

No strategy is approved for live trading by this review. A failed gate means reject, revise only with a documented hypothesis, or archive; it does not justify repeatedly changing parameters until the backtest passes.
