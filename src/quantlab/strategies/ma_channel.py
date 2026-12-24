"""Long-only moving-average channel research strategy."""
from __future__ import annotations

import pandas as pd

from quantlab.indicators.moving_average import moving_average_channel


def ma_channel_signals(frame: pd.DataFrame, window: int = 89) -> pd.Series:
    """Return target exposure (0 or 1) from close-confirmed channel breaks.

    Enter when close crosses above the High moving-average channel.
    Exit when close crosses below the Low moving-average channel.
    Signals are close-of-bar decisions; the backtest executes them no earlier
    than the next bar's open.
    """
    channel = moving_average_channel(frame, window=window)
    close = frame["close"]
    ready = channel["upper"].notna() & channel["lower"].notna()
    enter = (close > channel["upper"]) & ready
    exit_ = (close < channel["lower"]) & ready

    target = pd.Series(0.0, index=frame.index, name="target_position")
    in_market = False
    for timestamp in frame.index:
        if not ready.loc[timestamp]:
            target.loc[timestamp] = 0.0
            continue
        if not in_market and bool(enter.loc[timestamp]):
            in_market = True
        elif in_market and bool(exit_.loc[timestamp]):
            in_market = False
        target.loc[timestamp] = 1.0 if in_market else 0.0
    return target
