"""Moving-average indicators with explicit warm-up behavior."""
from __future__ import annotations

import pandas as pd


def sma(series: pd.Series, window: int) -> pd.Series:
    """Simple moving average; values remain NaN until a full window exists."""
    if window < 1:
        raise ValueError("window must be >= 1")
    return series.astype(float).rolling(window=window, min_periods=window).mean()


def moving_average_channel(
    frame: pd.DataFrame, window: int = 89
) -> pd.DataFrame:
    """Calculate separate rolling averages of High and Low."""
    if window < 1:
        raise ValueError("window must be >= 1")
    return pd.DataFrame(
        {
            "upper": sma(frame["high"], window),
            "lower": sma(frame["low"], window),
        },
        index=frame.index,
    )
