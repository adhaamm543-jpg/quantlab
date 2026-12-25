# CRT Weekly Upgraded — QuantLab integration

## Status

The original Colab script is preserved at
[src/quantlab/strategies/crt_weekly_upgraded.py](../src/quantlab/strategies/crt_weekly_upgraded.py).
The reusable source-faithful implementation is in
[src/quantlab/strategies/crt_weekly.py](../src/quantlab/strategies/crt_weekly.py).
A separate execution-timed model is in
[src/quantlab/strategies/crt_weekly_execution.py](../src/quantlab/strategies/crt_weekly_execution.py).

## Run

Install the research extra and development tools:

```bash
pip install -e ".[research,dev]"
pytest
```

Run both calculations on the same adjusted OHLC data:

```bash
quantlab-crt-weekly --start 2020-01-01 --end 2026-12-24 \
  --cash 10000 --fee-rate 0.005 --buffer 0.005 \
  --output-dir reports/crt_weekly
```

The end date follows yfinance's exclusive-end convention. Reports include
separate summaries/equity curves/signals for both calculation methods, plus
the original model's paper watchlist.

## Replaying a saved data snapshot

A download run saves four adjusted OHLC panels and `run_metadata.json` in the
output directory. Replay those exact inputs without contacting yfinance:

```bash
quantlab-crt-weekly --data-dir reports/crt_weekly \
  --output-dir reports/crt_weekly_replay
```

When `--data-dir` is supplied, the snapshot metadata is authoritative for
dates, tickers, initial cash, fee rate, and breakout buffer. The replay writes
a fresh set of reports and copies the input panels into the output directory.
Keep the original snapshot unchanged as the audit record.

## Source-faithful calculation

- Universe defaults to NVDA, AAPL, MSFT, AMZN, TSLA, AVGO, AMD, COST, with SPY
  as the benchmark.
- Daily adjusted OHLC data is aggregated into W-FRI bars.
- Entry condition: prior weekly close > high reference from two weeks earlier
  multiplied by (1 + buffer), and above the midpoint of that reference week's
  high/low.
- Exit condition: prior weekly close < the minimum low of the two-week
  reference window, shifted by two weekly bars.
- Weekly portfolio return is the arithmetic mean across the fixed stock
  universe of close-to-close return multiplied by each active signal.
- Transaction costs follow the supplied source convention.
- SPY is buy-and-hold with one initial fee.

## Execution-timed calculation

The source-faithful model applies a signal to a close-to-close return interval
that begins before the signal could be executed. The separate execution model
uses the same signal rules but enters/exits at the first weekly open, then
earns only the open-to-open return through the next week. Each stock retains
a fixed 1/N portfolio slot; inactive slots remain cash. It does not reweight
active positions or use leverage.

## Limitations

Both models remain research-only. The execution-timed model assumes fills at
weekly opens and does not model spread, slippage, partial fills, market impact,
taxes, or broker-specific execution. Adjusted OHLC data, missing observations,
survivorship bias, and universe selection still require review. Historical
performance must be re-run from a recorded data snapshot before conclusions
are drawn.
