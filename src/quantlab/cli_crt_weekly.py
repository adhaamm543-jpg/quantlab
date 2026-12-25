"""CLI runner for source-faithful and execution-timed CRT weekly tests."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from quantlab.strategies.crt_weekly import run_crt_weekly_backtest
from quantlab.strategies.crt_weekly_execution import run_crt_weekly_execution_backtest


DEFAULT_TICKERS = ("NVDA", "AAPL", "MSFT", "AMZN", "TSLA", "AVGO", "AMD", "COST", "SPY")
OHLC_FIELDS = ("open", "close", "high", "low")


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


def _read_snapshot(data_dir: Path) -> tuple[dict, dict[str, pd.DataFrame]]:
    """Load the exact adjusted OHLC panels and run settings from a prior run."""
    metadata_path = data_dir / "run_metadata.json"
    if not metadata_path.is_file():
        raise SystemExit(f"Snapshot metadata not found: {metadata_path}")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    required_metadata = {
        "start", "end_exclusive", "tickers", "fee_rate", "buffer", "initial_cash"
    }
    missing_metadata = sorted(required_metadata - metadata.keys())
    if missing_metadata:
        raise SystemExit(f"Snapshot metadata is missing fields: {missing_metadata}")

    panels: dict[str, pd.DataFrame] = {}
    for field in OHLC_FIELDS:
        path = data_dir / f"adjusted_{field}.csv"
        if not path.is_file():
            raise SystemExit(f"Snapshot OHLC file not found: {path}")
        panel = pd.read_csv(path, index_col=0, parse_dates=True)
        panel.columns = [str(column).strip() for column in panel.columns]
        panel = panel.apply(pd.to_numeric, errors="coerce")
        if panel.empty or not isinstance(panel.index, pd.DatetimeIndex):
            raise SystemExit(f"Snapshot panel is empty or has invalid dates: {path}")
        if panel.index.has_duplicates or not panel.index.is_monotonic_increasing:
            raise SystemExit(f"Snapshot dates must be unique and sorted: {path}")
        panels[field] = panel

    tickers = metadata["tickers"]
    if not isinstance(tickers, list) or not tickers:
        raise SystemExit("Snapshot metadata 'tickers' must be a non-empty list.")
    for field, panel in panels.items():
        absent = sorted(set(tickers) - set(panel.columns))
        if absent:
            raise SystemExit(f"Snapshot {field} panel is missing tickers: {absent}")
    return metadata, panels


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
    parser.add_argument("--data-dir", help="Replay a saved snapshot directory; no download is performed")
    parser.add_argument("--tickers", nargs="+", default=list(DEFAULT_TICKERS))
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.data_dir:
        metadata, panels = _read_snapshot(Path(args.data_dir))
        # Snapshot settings are authoritative so replay uses the original run configuration.
        args.start = metadata["start"]
        args.end = metadata["end_exclusive"]
        args.cash = float(metadata["initial_cash"])
        args.fee_rate = float(metadata["fee_rate"])
        args.buffer = float(metadata["buffer"])
        args.tickers = list(metadata["tickers"])
        open_, close, high, low = (
            panels["open"], panels["close"], panels["high"], panels["low"]
        )
    else:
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

    # Persist the panels used by this run, including when replaying another snapshot.
    for field, panel in (
        ("open", open_), ("close", close), ("high", high), ("low", low)
    ):
        panel.to_csv(output / f"adjusted_{field}.csv", index_label="Date")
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
    print("\\n=== Execution-timed CRT / SPY (next weekly open) ===")
    print(execution.summary.to_string())
    print(f"\\nSaved reports to: {output.resolve()}")


if __name__ == "__main__":
    main()
