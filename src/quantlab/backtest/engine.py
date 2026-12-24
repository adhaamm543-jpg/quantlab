"""A transparent, long-only OHLCV backtest engine."""
from __future__ import annotations

import pandas as pd

from quantlab.data.schema import validate_ohlcv


def run_backtest(
    frame: pd.DataFrame,
    target_position: pd.Series,
    initial_cash: float = 10_000.0,
    commission_bps: float = 1.0,
    slippage_bps: float = 2.0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Backtest target exposure using next-bar-open execution.

    Fractional units are allowed for research. Costs are charged on traded
    notional. No leverage or short positions are permitted. Any open position
    is liquidated at the final close for reporting.
    """
    data = validate_ohlcv(frame)
    if initial_cash <= 0:
        raise ValueError("initial_cash must be positive")
    if commission_bps < 0 or slippage_bps < 0:
        raise ValueError("Trading costs cannot be negative")
    if not target_position.index.equals(data.index):
        raise ValueError("target_position index must match OHLCV index")
    if target_position.isna().any() or not target_position.isin([0, 1]).all():
        raise ValueError("target_position must contain only 0 and 1")

    cash = float(initial_cash)
    units = 0.0
    rows: list[dict] = []
    trades: list[dict] = []
    entry = None

    for i, timestamp in enumerate(data.index):
        bar = data.iloc[i]
        desired = float(target_position.iloc[i - 1]) if i > 0 else 0.0
        current_exposure = 1.0 if units > 0 else 0.0

        if desired != current_exposure:
            if desired == 1.0:
                execution_price = float(bar["open"]) * (1.0 + slippage_bps / 10_000.0)
                quantity = cash / (execution_price * (1.0 + commission_bps / 10_000.0))
                notional = quantity * execution_price
                fee = notional * commission_bps / 10_000.0
                cash -= notional + fee
                units = quantity
                entry = {"timestamp": timestamp, "price": execution_price, "quantity": quantity, "entry_fee": fee}
            else:
                execution_price = float(bar["open"]) * (1.0 - slippage_bps / 10_000.0)
                notional = units * execution_price
                fee = notional * commission_bps / 10_000.0
                cash += notional - fee
                if entry is not None:
                    trades.append({
                        "entry_time": entry["timestamp"],
                        "exit_time": timestamp,
                        "entry_price": entry["price"],
                        "exit_price": execution_price,
                        "quantity": entry["quantity"],
                        "pnl": (execution_price - entry["price"]) * entry["quantity"] - entry["entry_fee"] - fee,
                        "return_pct": ((execution_price - entry["price"]) * entry["quantity"] - entry["entry_fee"] - fee) / (entry["price"] * entry["quantity"]) * 100.0,
                    })
                units = 0.0
                entry = None

        close_equity = cash + units * float(bar["close"])
        rows.append({
            "timestamp": timestamp,
            "cash": cash,
            "units": units,
            "position": 1.0 if units > 0 else 0.0,
            "equity": close_equity,
        })

    if units > 0:
        last = data.iloc[-1]
        execution_price = float(last["close"]) * (1.0 - slippage_bps / 10_000.0)
        notional = units * execution_price
        fee = notional * commission_bps / 10_000.0
        cash += notional - fee
        if entry is not None:
            trades.append({
                "entry_time": entry["timestamp"],
                "exit_time": data.index[-1],
                "entry_price": entry["price"],
                "exit_price": execution_price,
                "quantity": entry["quantity"],
                "pnl": (execution_price - entry["price"]) * entry["quantity"] - entry["entry_fee"] - fee,
                "return_pct": ((execution_price - entry["price"]) * entry["quantity"] - entry["entry_fee"] - fee) / (entry["price"] * entry["quantity"]) * 100.0,
            })
        rows[-1]["cash"] = cash
        rows[-1]["units"] = 0.0
        rows[-1]["position"] = 0.0
        rows[-1]["equity"] = cash

    curve = pd.DataFrame(rows).set_index("timestamp")
    curve["returns"] = curve["equity"].pct_change().fillna(0.0)
    return curve, pd.DataFrame(trades)
