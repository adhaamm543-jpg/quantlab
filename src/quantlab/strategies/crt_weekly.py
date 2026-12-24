"""CRT Weekly Upgraded signals and portfolio simulation.

This module ports the supplied Colab calculations without changing their
signal formulas or portfolio-return convention. It is intentionally separate
from the single-instrument, next-bar-open QuantLab engine because the source
script models a weekly, equal-weight basket using close-to-close returns.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class CRTWeeklyResult:
    """Outputs from the continuous CRT and SPY comparison."""

    summary: pd.DataFrame
    equity: pd.DataFrame
    signals: pd.DataFrame
    watchlist: pd.DataFrame
    switches: pd.DataFrame


def _normalize_panel(frame: pd.DataFrame, name: str) -> pd.DataFrame:
    if frame.empty:
        raise ValueError(f"{name} data cannot be empty")
    if not isinstance(frame.index, pd.DatetimeIndex):
        raise ValueError(f"{name} index must be a DatetimeIndex")
    if frame.index.has_duplicates or not frame.index.is_monotonic_increasing:
        raise ValueError(f"{name} index must be unique and sorted ascending")
    data = frame.copy()
    data.columns = [str(column).strip() for column in data.columns]
    return data.sort_index().ffill()


def build_weekly_signals(
    close_daily: pd.DataFrame,
    high_daily: pd.DataFrame,
    low_daily: pd.DataFrame,
    tickers: tuple[str, ...] = (
        "NVDA", "AAPL", "MSFT", "AMZN", "TSLA", "AVGO", "AMD", "COST", "SPY"
    ),
    buffer: float = 0.005,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build weekly close-confirmed signals using the original CRT formulas.

    Weekly bars are W-FRI. The previous weekly close is compared with the
    high/low references from two weekly bars earlier. A long remains active
    until the previous weekly close falls below the rolling two-week low
    reference. Missing daily values are forward-filled, matching the source
    Colab script; callers should audit data gaps before relying on results.
    """
    if buffer < 0:
        raise ValueError("buffer cannot be negative")
    close = _normalize_panel(close_daily, "close")
    high = _normalize_panel(high_daily, "high")
    low = _normalize_panel(low_daily, "low")

    available = [
        ticker for ticker in tickers
        if ticker in close.columns and ticker in high.columns and ticker in low.columns
    ]
    if "SPY" not in available:
        raise ValueError("SPY is required as the benchmark")
    stocks = [ticker for ticker in available if ticker != "SPY"]
    if not stocks:
        raise ValueError("At least one strategy ticker is required")

    close_w = close[available].resample("W-FRI").last().dropna(how="all")
    high_w = high[available].resample("W-FRI").max().reindex(close_w.index).ffill()
    low_w = low[available].resample("W-FRI").min().reindex(close_w.index).ffill()

    previous_close = close_w[stocks].shift(1)
    reference_high = high_w[stocks].shift(2)
    reference_low = low_w[stocks].shift(2)
    midpoint = 0.5 * (reference_high + reference_low)
    exit_floor = low_w[stocks].rolling(2).min().shift(2)

    long_event = (
        (previous_close > reference_high * (1.0 + buffer))
        & (previous_close > midpoint)
    )
    exit_event = previous_close < exit_floor

    state = pd.DataFrame(np.nan, index=close_w.index, columns=stocks)
    state = state.mask(long_event.fillna(False), 1.0)
    state = state.mask(exit_event.fillna(False), 0.0)
    signals = state.ffill().fillna(0.0).gt(0.5)

    references = pd.concat(
        {
            "previous_close": previous_close,
            "entry_trigger": reference_high * (1.0 + buffer),
            "mid_reference": midpoint,
            "exit_floor_2w": exit_floor,
        },
        axis=1,
    )
    return close_w, signals, references


def _summarize_curve(
    curve: pd.Series, name: str, initial_cash: float, switches: int
) -> dict[str, float | str | int]:
    final = float(curve.iloc[-1])
    total_return = (final / initial_cash - 1.0) * 100.0
    drawdown = (curve.cummax() - curve) / curve.cummax() * 100.0
    max_drawdown = float(drawdown.max())
    years = max((curve.index[-1] - curve.index[0]).days / 365.25, 0.01)
    cagr = ((final / initial_cash) ** (1.0 / years) - 1.0) * 100.0
    return {
        "strategy": name,
        "switches": switches,
        "final_equity": round(final, 2),
        "total_return_pct": round(total_return, 2),
        "cagr_pct": round(cagr, 2),
        "max_drawdown_pct": round(max_drawdown, 2),
        "max_drawdown_date": drawdown.idxmax().strftime("%Y-%m-%d"),
        "calmar": round(cagr / max_drawdown, 2) if max_drawdown > 0 else np.nan,
    }


def run_crt_weekly_backtest(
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
) -> CRTWeeklyResult:
    """Run the supplied continuous weekly portfolio calculation.

    Portfolio return is the cross-sectional mean of each stock's weekly
    close-to-close return multiplied by its active signal. Transaction costs
    are charged as (number of switches / number of strategy stocks) * fee_rate.
    SPY is buy-and-hold with one initial fee. This intentionally reproduces
    the supplied script's accounting convention; it is not a fill-level
    broker simulation.
    """
    if initial_cash <= 0:
        raise ValueError("initial_cash must be positive")
    if fee_rate < 0:
        raise ValueError("fee_rate cannot be negative")

    close_w, signals_full, references_full = build_weekly_signals(
        close_daily, high_daily, low_daily, tickers=tickers, buffer=buffer
    )
    stocks = list(signals_full.columns)
    subset_close = close_w.loc[start_date:end_date]
    signals = signals_full.loc[start_date:end_date]
    references = references_full.loc[start_date:end_date]

    if len(subset_close) < 2:
        raise ValueError("At least two weekly bars are required in the selected date range")
    if "SPY" not in subset_close.columns:
        raise ValueError("SPY benchmark is unavailable in the selected date range")

    stock_returns = subset_close[stocks].pct_change().fillna(0.0)
    switches = signals.astype(int).diff().abs().fillna(0)
    initial_entries = int(signals.iloc[0].sum())
    switch_count = int(switches.sum().sum()) + initial_entries

    net_returns = (stock_returns * signals).mean(axis=1) - (
        switches.mean(axis=1) * fee_rate
    )
    net_returns.iloc[0] -= (initial_entries / len(stocks)) * fee_rate
    crt_equity = initial_cash * (1.0 + net_returns).cumprod()

    spy_close = subset_close["SPY"]
    spy_equity = initial_cash * (1.0 - fee_rate) * (spy_close / spy_close.iloc[0])

    summary = pd.DataFrame(
        [
            _summarize_curve(
                crt_equity, "CRT Weekly Upgraded", initial_cash, switch_count
            ),
            _summarize_curve(spy_equity, "SPY Buy & Hold", initial_cash, 1),
        ]
    ).set_index("strategy")

    equity = pd.DataFrame(
        {
            "crt_equity": crt_equity,
            "spy_equity": spy_equity,
            "crt_return": net_returns,
            "spy_return": spy_equity.pct_change().fillna(0.0),
        }
    )
    last_date = subset_close.index[-1]
    previous_date = subset_close.index[-2]
    watchlist = pd.DataFrame(
        {
            "previous_close": references["previous_close"].loc[last_date].round(2),
            "entry_trigger": references["entry_trigger"].loc[last_date].round(2),
            "mid_reference": references["mid_reference"].loc[last_date].round(2),
            "exit_floor_2w": references["exit_floor_2w"].loc[last_date].round(2),
            "active_long": signals.loc[last_date],
            "changed_last_week": switches.loc[last_date].gt(0),
        }
    )
    watchlist.attrs["as_of"] = last_date.strftime("%Y-%m-%d")
    watchlist.attrs["previous_week"] = previous_date.strftime("%Y-%m-%d")

    return CRTWeeklyResult(
        summary=summary,
        equity=equity,
        signals=signals,
        watchlist=watchlist,
        switches=switches,
    )
