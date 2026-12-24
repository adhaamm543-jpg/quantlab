# Run the MA89 High/Low channel experiment

1. Obtain historical OHLCV data for one instrument and one timeframe.
2. Save it as a CSV with columns `timestamp,open,high,low,close,volume`.
3. Ensure timestamps are sorted, unique, and consistently timezone-aware.
4. Install the project and run:

```bash
pip install -e ".[dev]"
quantlab --csv path/to/your_4h_data.csv --window 89 --initial-cash 10000
```

The command writes `equity_curve.csv`, `trades.csv`, and `metrics.csv` under `reports/generated`.

For four-hour FX bars, 1512 is a rough annualization factor (six bars per trading day times 252 days). Use a different factor for other markets and calendars. The output is a research result, not a live-trading recommendation.
