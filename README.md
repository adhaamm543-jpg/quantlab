# QuantLab

**A reproducible, research-first quantitative trading laboratory.**

QuantLab is a Python project for testing systematic trading hypotheses with explicit execution rules, transaction costs, risk metrics, and automated tests. The first implementation focuses on a long-only Moving Average High/Low channel (MA89) on 4-hour bars, alongside a separate multi-asset weekly CRT research module.

> This repository is a research project, not a signal service or automated broker. It makes no claim of profitability. Backtests are not evidence of future returns.

## Research principles

- **Statistics over intuition:** define rules before testing; report sample size and uncertainty.
- **No look-ahead:** decisions use completed bars and execute no earlier than the next bar's open in the generic single-asset engine.
- **Long-only:** no short selling, margin, leverage, or borrowed capital.
- **Costs included:** commission and slippage are configurable.
- **Risk before return:** track drawdown, volatility, Sharpe ratio, trade count, and win rate.
- **Out-of-sample discipline:** keep a final holdout period; do not optimize parameters on it.
- **Sharia screening is separate:** code cannot certify the permissibility of a security or transaction. Screen instruments and transaction mechanics independently.
- **No live execution:** this repository does not connect to a broker or submit orders.

## Implemented

| Component | What it does |
|---|---|
| OHLCV validation | Checks required columns, timestamps, price bounds, missing values, and volume |
| Indicators | SMA and separate High/Low moving-average channel |
| MA channel strategy | Long entry above upper channel; exit below lower channel |
| Generic backtest engine | Single-asset, next-bar-open execution, fractional units, commission and slippage |
| CRT Weekly strategy | Multi-asset weekly signals, original equal-weight return convention, switch costs, and SPY benchmark |
| Metrics | Total return, CAGR, maximum drawdown, annualized volatility, Sharpe, trade count, win rate |
| CLI | Run MA89 from local OHLCV CSV or CRT Weekly from Yahoo Finance data |
| Tests / CI | Automated tests on pushes and pull requests |

## Baseline strategy specification

- Upper line = rolling SMA of High, window 89.
- Lower line = rolling SMA of Low, window 89.
- Entry decision = completed close above upper line.
- Exit decision = completed close below lower line.
- Exposure = 0% or 100% of available equity.
- Execution = next bar open, with configurable commission and slippage.
- No stop-loss or profit target is added to this baseline; those would be separate hypotheses requiring independent tests.

The MA89 rule is an initial research hypothesis, not a validated edge. Results must be compared with buy-and-hold and evaluated across instruments, market regimes, and a separate out-of-sample period.

## CRT Weekly Upgraded

- [Original supplied Colab script](src/quantlab/strategies/crt_weekly_upgraded.py) — preserved unchanged.
- [Reusable QuantLab implementation](src/quantlab/strategies/crt_weekly.py) — weekly signals and portfolio calculation.
- [Integration and run guide](docs/CRT_WEEKLY_INTEGRATION.md).
- [Reported results and validation record](docs/CRT_WEEKLY_UPGRADED.md).

Install the optional research dependency and run:

```bash
pip install -e ".[research,dev]"
quantlab-crt-weekly
pytest
```

The CRT port intentionally preserves the source script's return/cost convention. It is separate from the generic single-asset next-open engine, so its results must not be interpreted as broker-fill simulation. The previously reported performance has not been independently reproduced yet.

## SPY benchmark standard

See [SPY Benchmark Review](docs/SPY_BENCHMARK_REVIEW.md) for project-wide comparison gates and validation requirements for CRT, MA89, and IFVG.

## Quick start

Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
```

## Run the MA89 experiment

Prepare a CSV with columns:

`timestamp,open,high,low,close,volume`

Then run:

```bash
quantlab --csv path/to/data_4h.csv --window 89 --initial-cash 10000
```

Optional parameters include `--commission-bps`, `--slippage-bps`, `--periods-per-year`, and `--output-dir`. The CLI writes an equity curve, trade ledger, and metrics CSV to `reports/generated`.

See [the MA89 experiment guide](examples/run_ma89_channel.md) and [research methodology](docs/methodology.md).

## Repository structure

```text
src/quantlab/
  data/          OHLCV validation
  indicators/    moving-average calculations
  strategies/    explicit strategy rules
  backtest/      generic single-asset portfolio simulation
  metrics/       performance and risk statistics
tests/           automated tests
docs/             methodology and assumptions
examples/         reproducible experiment instructions
```

## Limitations

The generic simulator assumes fractional units and modeled fills at the next bar's open. It does not model bid/ask spread dynamics, market impact, partial fills, dividends, corporate actions, funding, taxes, or broker-specific constraints. The CRT module reproduces the source script's portfolio-return convention rather than fill-level cash accounting. Annualization depends on the instrument and timeframe; choose it explicitly.

## Disclaimer

For education and quantitative research only. Historical simulation can contain data and modeling errors and does not predict future performance. Nothing in this repository is investment, legal, or religious advice.
