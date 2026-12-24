"""CLI runner for the CRT Weekly Upgraded multi-asset research strategy."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from quantlab.strategies.crt_weekly import run_crt_weekly_backtest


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
        description="Run the CRT Weekly Upgraded multi-stock backtest."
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

    close = _extract_field(raw, "Close")
    high = _extract_field(raw, "High")
    low = _extract_field(raw, "Low")
    result = run_crt_weekly_backtest(
        close,
        high,
        low,
        start_date=args.start,
        end_date=args.end,
        initial_cash=args.cash,
        fee_rate=args.fee_rate,
        buffer=args.buffer,
        tickers=tuple(args.tickers),
    )

    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    result.summary.to_csv(output / "summary.csv")
    result.equity.to_csv(output / "equity_curve.csv")
    result.watchlist.to_csv(output / "watchlist.csv")
    result.signals.to_csv(output / "weekly_signals.csv")
    result.switches.to_csv(output / "weekly_switches.csv")

    print("=== CRT Weekly Upgraded / SPY Benchmark ===")
    print(result.summary.to_string())
    print(
        f"\n=== Paper watchlist as of {result.watchlist.attrs['as_of']} "
        f"(previous week: {result.watchlist.attrs['previous_week']}) ==="
    )
    print(result.watchlist.to_string())
    print(f"\nSaved reports to: {output.resolve()}")


if __name__ == "__main__":
    main()
