"""Command-line interface for reproducible CSV backtests."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from quantlab.backtest.engine import run_backtest
from quantlab.data.schema import validate_ohlcv
from quantlab.metrics.performance import summarize_performance
from quantlab.strategies.ma_channel import ma_channel_signals


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a QuantLab MA High/Low channel backtest.")
    parser.add_argument("--csv", required=True, help="CSV with timestamp, OHLC and volume columns")
    parser.add_argument("--window", type=int, default=89, help="Moving-average window (default: 89)")
    parser.add_argument("--initial-cash", type=float, default=10_000.0)
    parser.add_argument("--commission-bps", type=float, default=1.0)
    parser.add_argument("--slippage-bps", type=float, default=2.0)
    parser.add_argument("--periods-per-year", type=int, default=1512,
                        help="Annualization factor; 1512 approximates 4H FX bars")
    parser.add_argument("--output-dir", default="reports/generated")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    raw = pd.read_csv(args.csv, parse_dates=["timestamp"]).set_index("timestamp")
    data = validate_ohlcv(raw)
    signals = ma_channel_signals(data, window=args.window)
    curve, trades = run_backtest(
        data,
        signals,
        initial_cash=args.initial_cash,
        commission_bps=args.commission_bps,
        slippage_bps=args.slippage_bps,
    )
    metrics = summarize_performance(
        curve["equity"], trades, periods_per_year=args.periods_per_year
    )

    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    curve.to_csv(output / "equity_curve.csv")
    trades.to_csv(output / "trades.csv", index=False)
    pd.Series(metrics, name="value").to_csv(output / "metrics.csv")
    print("QuantLab backtest complete")
    for name, value in metrics.items():
        print(f"{name}: {value:.6f}")


if __name__ == "__main__":
    main()
