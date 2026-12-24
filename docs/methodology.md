# Research methodology

## Signal timing and look-ahead control

Indicators and decisions use completed OHLCV bars only. A target exposure decided at bar *t* is eligible for execution at the open of bar *t+1*. The backtest never fills a close-confirmed signal at the same bar's close.

## Baseline: MA High/Low channel

- Upper channel: rolling simple moving average of High.
- Lower channel: rolling simple moving average of Low.
- Enter long when a completed close is above the upper channel.
- Exit when a completed close is below the lower channel.
- Exposure is either 0% or 100%; no leverage or short positions.

This is a hypothesis to test, not a claim of edge. Test alternative windows only with a pre-declared protocol and reserve out-of-sample data.

## Costs and execution

The engine models commission and slippage in basis points and executes at the next bar's open. It assumes fractional units and immediate execution at the modeled price. It does not model spread dynamics, market impact, partial fills, funding, dividends, corporate actions, or broker-specific constraints. Add these before relying on results.

## Required evaluation

Report total return, CAGR, maximum drawdown, annualized volatility, Sharpe ratio, number of completed trades, and win rate. Compare against buy-and-hold over the same dates. Include a separate out-of-sample period and sensitivity analysis. Do not optimize on the test set.

## Data integrity

Use adjusted prices when appropriate and document source, timezone, session calendar, missing bars, and corporate-action treatment. Never mix instruments or timeframes without explicit normalization.

## Research-only boundary

No live order routing is included. A backtest cannot determine Sharia compliance; screen the security and actual transaction structure independently.
