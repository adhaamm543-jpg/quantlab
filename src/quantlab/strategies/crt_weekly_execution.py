"""Execution-timed CRT weekly portfolio simulation.

Signals are confirmed using information available at the prior Friday close,
then entered/exited at the next week's first available open. Positions earn
open-to-open returns over the following weekly interval. This is separate from
the source-faithful close-to-close calculation in crt_weekly.py.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from quantlab.strategies.crt_weekly import build_weekly_signals


@dataclass(frozen=True)
class CRTWeeklyExecutionResult:
    """Outputs from the next-week-open execution simulation."""

    summary: pd.DataFrame
    equity: pd.DataFrame
    signals: pd.DataFrame
    switches: pd.DataFrame


def _weekly_open(open_daily: pd.DataFrame, tickers: list[str]) -> pd.DataFrame:
    if open_daily.empty:
        raise ValueError("open data cannot be empty")
    if not isinstance(open_daily.index, pd.DatetimeIndex):
        raise TypeError("open index must be a DatetimeIndex")
    if open_daily.index.has_duplicates or not open_daily.index.is_monotonic_increasing:
        raise ValueError("open index must be unique and sorted ascending")
    missing = [ticker for ticker in tickers if ticker not in open_daily.columns]
    if missing:
        raise ValueError(f"open data is missing tickers: {missing}")
    return open_daily[tickers].copy().ffill().resample("W-FRI").first().dropna(how="all")


def _metrics(curve: pd.Series, label: str, initial_cash: float, switch_count: int) -> dict:
    full_curve = pd.concat(
        [pd.Series([initial_cash], index=[curve.index[0] - pd.Timedelta(days=7)]), curve]
    )
    final = float(curve.iloc[-1])
    total_return = (final / initial_cash - 1.0) * 100.0
    drawdown = (full_curve.cummax() - full_curve) / full_curve.cummax() * 100.0
    years = max((curve.index[-1] - full_curve.index[0]).days / 365.25, 0.01)
    cagr = ((final / initial_cash) ** (1.0 / years) - 1.0) * 100.0
    max_dd = float(drawdown.max())
    return {
        "strategy": label,
        "switches": switch_count,
        "final_equity": round(final, 2),
        "total_return_pct": round(total_return, 2),
        "cagr_pct": round(cagr, 2),
        "max_drawdown_pct": round(max_dd, 2),
        "max_drawdown_date": drawdown.idxmax().strftime("%Y-%m-%d"),
        "calmar": round(cagr / max_dd, 2) if max_dd > 0 else np.nan,
    }


def run_crt_weekly_execution_backtest(
    open_daily: pd.DataFrame,
    close_daily: pd.DataFrame,
    high_daily: pd.DataFrame,
    low_daily: pd.DataFrame,
    *,
    start_date: str = "2020-01-01",
    end_date: str = "2026-12-24",
    initial_cash: float = 10_000.0,
    fee_rate: float = 0.005,
    buffer: float = 0.005,
    tickers: tuple[str, ...] = (
        "NVDA", "AAPL", "MSFT", "AMZN", "TSLA", "AVGO", "AMD", "COST", "SPY"
    ),
) -> CRTWeeklyExecutionResult:
    """Run CRT with next-week-open entries/exits and open-to-open returns.

    Each stock has a fixed 1/N portfolio slot. An inactive slot remains cash;
    active slots are not levered or reweighted to fill the whole portfolio.
    Fee is charged on each slot activation/deactivation at its 1/N weight.
    The benchmark buys SPY at the first weekly open and holds it.
    """
    if initial_cash <= 0:
        raise ValueError("initial_cash must be positive")
    if fee_rate < 0:
        raise ValueError("fee_rate cannot be negative")

    available = [ticker for ticker in tickers if ticker in close_daily.columns]
    stocks = [ticker for ticker in available if ticker != "SPY"]
    if "SPY" not in available or not stocks:
        raise ValueError("SPY and at least one strategy ticker are required")

    _, signals_all, _ = build_weekly_signals(
        close_daily, high_daily, low_daily, tickers=tickers, buffer=buffer
    )
    open_all = _weekly_open(open_daily, available)
    common_index = signals_all.index.intersection(open_all.index)
    signals_all = signals_all.loc[common_index, stocks]
    open_all = open_all.loc[common_index, available]

    selected = (common_index >= pd.Timestamp(start_date)) & (
        common_index <= pd.Timestamp(end_date)
    )
    open_w = open_all.loc[selected]
    signals = signals_all.loc[selected]
    if len(open_w) < 2:
        raise ValueError("At least two weekly opens are required in the selected date range")

    # A signal stamped at week t is known before that week's first open.
    # It earns only the return from open(t) to open(t+1).
    interval_returns = open_w[stocks].shift(-1).div(open_w[stocks]).sub(1.0).iloc[:-1]
    held_signals = signals.iloc[:-1]
    changes = signals.astype(int).diff().abs().fillna(0)
    initial_entries = int(signals.iloc[0].sum())
    executed_changes = changes.iloc[:-1]
    fees = executed_changes.sum(axis=1).div(len(stocks)).mul(fee_rate)
    fees.iloc[0] += initial_entries / len(stocks) * fee_rate

    gross_returns = interval_returns.mul(held_signals).mean(axis=1)
    net_returns = gross_returns.sub(fees)
    equity_index = open_w.index[1:]
    crt_curve = initial_cash * (1.0 + net_returns).cumprod()
    crt_curve.index = equity_index

    spy_returns = open_w["SPY"].shift(-1).div(open_w["SPY"]).sub(1.0).iloc[:-1]
    spy_curve = initial_cash * (1.0 - fee_rate) * (1.0 + spy_returns).cumprod()
    spy_curve.index = equity_index

    switch_count = int(executed_changes.sum().sum()) + initial_entries
    summary = pd.DataFrame(
        [
            _metrics(crt_curve, "CRT Weekly / Next Open", initial_cash, switch_count),
            _metrics(spy_curve, "SPY Buy & Hold / Next Open", initial_cash, 1),
        ]
    ).set_index("strategy")
    equity = pd.DataFrame(
        {
            "crt_equity": crt_curve,
            "spy_equity": spy_curve,
            "crt_return": net_returns.to_numpy(),
            "spy_return": spy_returns.to_numpy(),
            "portfolio_gross_return": gross_returns.to_numpy(),
            "transaction_cost": fees.to_numpy(),
        },
        index=equity_index,
    )
    return CRTWeeklyExecutionResult(
        summary=summary,
        equity=equity,
        signals=signals,
        switches=executed_changes,
    )
