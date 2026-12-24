# QuantLab

A research-first Python toolkit for systematic market analysis, strategy testing, and risk measurement.

## Project principles

- **Evidence before claims:** no strategy is described as profitable or high win-rate without reproducible testing.
- **Long-only by default:** no short selling, leverage, margin, or borrowed capital in the initial research scope.
- **Separate research from execution:** this repository does not place live trades.
- **Risk before return:** report drawdown, exposure, turnover, costs, and sample size alongside returns.
- **Sharia review is separate:** quantitative code cannot certify that a security or transaction is Sharia-compliant. Instruments and transaction mechanics require independent screening.

## Initial scope

1. Load and validate historical OHLCV data.
2. Calculate transparent indicators.
3. Define deterministic entry and exit rules.
4. Run backtests with transaction-cost assumptions.
5. Evaluate performance and risk metrics.
6. Export reproducible reports.

## First research target

Investigate a long-only moving-average channel using separate moving averages of High and Low prices, initially on 4-hour bars. No performance claim will be made until data quality, signal timing, costs, and out-of-sample behavior have been checked.

## Quick start

Python 3.11 or newer is recommended.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Repository status

Early research scaffold. Market-data adapters, backtest engine, strategy implementations, and reports will be added in separate, testable steps.

## Disclaimer

For research and education only. Backtests are simulations, can contain data and modeling errors, and do not predict future results. Nothing here is investment, legal, or religious advice.
