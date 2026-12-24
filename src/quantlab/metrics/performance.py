"""Core performance and risk statistics."""
from __future__ import annotations

import numpy as np
import pandas as pd


def summarize_performance(
    equity_curve: pd.Series, trades: pd.DataFrame | None = None, periods_per_year: int = 252
) -> dict[str, float]:
    """Calculate return, drawdown, volatility, Sharpe, and trade win rate."""
    equity = equity_curve.astype(float).dropna()
    if equity.empty or (equity <= 0).any():
        raise ValueError("equity_curve must contain positive values")
    if periods_per_year < 1:
        raise ValueError("periods_per_year must be positive")
    returns = equity.pct_change().dropna()
    total_return = float(equity.iloc[-1] / equity.iloc[0] - 1.0)
    years = max(len(returns) / periods_per_year, 1.0 / periods_per_year)
    cagr = float((equity.iloc[-1] / equity.iloc[0]) ** (1.0 / years) - 1.0)
    drawdowns = equity / equity.cummax() - 1.0
    volatility = float(returns.std(ddof=1) * np.sqrt(periods_per_year)) if len(returns) > 1 else 0.0
    daily_std = float(returns.std(ddof=1)) if len(returns) > 1 else 0.0
    sharpe = float(returns.mean() / daily_std * np.sqrt(periods_per_year)) if daily_std > 0 else 0.0
    trade_count = int(len(trades)) if trades is not None else 0
    win_rate = float((trades["pnl"] > 0).mean()) if trade_count and "pnl" in trades else 0.0
    return {
        "total_return": total_return,
        "cagr": cagr,
        "max_drawdown": float(drawdowns.min()),
        "annualized_volatility": volatility,
        "sharpe_ratio": sharpe,
        "trade_count": float(trade_count),
        "win_rate": win_rate,
        "final_equity": float(equity.iloc[-1]),
    }
