# CRT Weekly Upgraded — QuantLab integration

## Status

The original Colab script is preserved at
[src/quantlab/strategies/crt_weekly_upgraded.py](../src/quantlab/strategies/crt_weekly_upgraded.py).
The reusable implementation is in
[src/quantlab/strategies/crt_weekly.py](../src/quantlab/strategies/crt_weekly.py),
with a CLI entry point named `quantlab-crt-weekly`.

## Run

Install the research extra and development tools:

```bash
pip install -e ".[research,dev]"
pytest
```

Run the default universe and date range:

```bash
quantlab-crt-weekly
```

Override the date range, costs, or output folder:

```bash
quantlab-crt-weekly --start 2020-01-01 --end 2026-12-24 \
  --cash 10000 --fee-rate 0.005 --buffer 0.005 \
  --output-dir reports/crt_weekly
```

The end date follows yfinance's exclusive-end convention. Reports include
summary metrics, the CRT/SPY equity curves, weekly signals, switch events,
and the latest paper watchlist.

## Preserved source mechanics

- Universe defaults to NVDA, AAPL, MSFT, AMZN, TSLA, AVGO, AMD, COST, with SPY
  as the benchmark.
- Daily adjusted OHLC data is aggregated into W-FRI bars.
- Entry condition: prior weekly close > high reference from two weeks earlier
  multiplied by (1 + buffer), and above the midpoint of that reference week's
  high/low.
- Exit condition: prior weekly close < the minimum low of the two-week
  reference window, shifted by two weekly bars.
- The last state is carried forward until an entry or exit event.
- Weekly portfolio return is the arithmetic mean across the fixed stock
  universe of each stock's close-to-close return multiplied by its active
  signal.
- Transaction costs follow the original script: average switch count across
  the fixed stock universe multiplied by fee rate; initial active positions
  incur an initial proportional fee.
- SPY is buy-and-hold with one initial fee.

## Important modeling caveat

This is a faithful software port of the supplied calculation, not a new
execution model. In particular, the original accounting does not maintain
per-symbol cash balances or model fills at weekly opens. It applies signals
to weekly close-to-close returns and averages over the full stock universe,
including inactive names as zero-return contributions. Keep this convention
visible when comparing results. The generic QuantLab single-asset next-open
engine is deliberately not used because that would change the source
calculation.

The strategy remains research-only. The earlier reported performance figures
are not automatically reproduced by this integration; re-run against the
same data snapshot and compare exact outputs before treating them as valid.
