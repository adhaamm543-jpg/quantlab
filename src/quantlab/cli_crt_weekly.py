"""CLI runner for source-faithful and execution-timed CRT weekly tests."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from quantlab.strategies.crt_weekly import run_crt_weekly_backtest
from quantlab.strategies.crt_weekly_execution import run_crt_weekly_execution_backtest


DEFAULT_TICKERS = ("NVDA", "AAPL", "MSFT", "AMZN", "TSLA", "AVGO", "AMD", "COST", "SPY")


def _extract_field(raw: pd.DataFrame, field: str) -> pd.DataFrame:
    if isinstance(raw.columns, pd.MultiIndex):
        if field in raw.columns.get_level_values(0):
            panel = raw[field].copy()
        elif field in raw.columns.get_level_values(-1):
            panel = raw.xs(field, axis=1, level=-1).copy()
        else:
            raise ValueError(f"Downloaded data does not contain {field}")
    else:
        panel = raw.copy()
    panel.columns = [str(column).strip() for column in panel.columns]
    return panel.sort_index().ffill()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run source-faithful and next-open CRT weekly backtests."
    )
    parser.add_argument("--start", default="2020-01-01")
    parser.add_argument("--end", default="2026-12-24", help="yfinance end date is exclusive")
    parser.add_argument("--cash", type=float, default=10_000.0)
    parser.add_argument("--fee-rate", type=float, default=0.005,
                        help="Fee fraction per switch (default: 0.005 = 0.5%%)")
    parser.add_argument("--buffer", type=float, default=0.005,
                        help="Breakout buffer fraction (default: 0.005 = 0.5%%)")
    parser.add_argument("--output-dir", default="reports/crt_weekly")
    parser.add_argument("--tickers", nargs="+", default=list(DEFAULT_TICKERS))
    return parser


def main() -> None:
    args = build_parser().parse_args()
    try:
        import yfinance as yf
    except ImportError as exc:
        raise SystemExit(
            "Install the research extra first: pip install -e '.[research]'"
        ) from exc

    raw = yf.download(
        args.tickers,
        start=args.start,
        end=args.end,
        auto_adjust=True,
        progress=False,
    )
    if raw.empty:
        raise SystemExit("No market data was returned; check tickers and date range.")

    open_ = _extract_field(raw, "Open")
    close = _extract_field(raw, "Close")
    high = _extract_field(raw, "High")
    low = _extract_field(raw, "Low")
    common = set(open_.columns) & set(close.columns) & set(high.columns) & set(low.columns)
    missing = sorted(set(args.tickers) - common)
    if missing:
        raise SystemExit(f"Downloaded OHLC data is incomplete for: {missing}")
    tickers = tuple(args.tickers)

    original = run_crt_weekly_backtest(
        close, high, low, start_date=args.start, end_date=args.end,
        initial_cash=args.cash, fee_rate=args.fee_rate, buffer=args.buffer,
        tickers=tickers,
    )
    execution = run_crt_weekly_execution_backtest(
        open_, close, high, low, start_date=args.start, end_date=args.end,
        initial_cash=args.cash, fee_rate=args.fee_rate, buffer=args.buffer,
        tickers=tickers,
    )

    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)

    # Persist exact input panels to make this run reproducible.
    for field, panel in (
        ("open", open_), ("close", close), ("high", high), ("low", low)
    ):
        panel.to_csv(output / f"adjusted_{field}.csv")

    metadata = {
        "start": args.start,
        "end_exclusive": args.end,
        "tickers": list(tickers),
        "auto_adjust": True,
        "fee_rate": args.fee_rate,
        "buffer": args.buffer,
        "initial_cash": args.cash,
        "yfinance_version": yf.__version__,
        "price_data": "adjusted OHLC downloaded by yfinance",
        "note": "CSV files in this directory are the exact input panels for this run.",
    }
    (output / "run_metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )

    original.summary.to_csv(output / "source_faithful_summary.csv")
    original.equity.to_csv(output / "source_faithful_equity.csv")
    original.watchlist.to_csv(output / "watchlist.csv")
    original.signals.to_csv(output / "source_faithful_signals.csv")
    original.switches.to_csv(output / "source_faithful_switches.csv")
    execution.summary.to_csv(output / "next_open_summary.csv")
    execution.equity.to_csv(output / "next_open_equity.csv")
    execution.signals.to_csv(output / "next_open_signals.csv")
    execution.switches.to_csv(output / "next_open_switches.csv")

    print("=== Source-faithful CRT / SPY ===")
    print(original.summary.to_string())
    print("\n=== Execution-timed CRT / SPY (next weekly open) ===")
    print(execution.summary.to_string())
    print(f"\nSaved reports to: {output.resolve()}")


if __name__ == "__main__":
    main()
