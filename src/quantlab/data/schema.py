"""OHLCV input validation helpers."""
from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = ("open", "high", "low", "close", "volume")


def validate_ohlcv(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a normalized OHLCV copy or raise ValueError for invalid data."""
    if frame.empty:
        raise ValueError("OHLCV data cannot be empty")
    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"Missing required OHLCV columns: {missing}")

    data = frame.loc[:, REQUIRED_COLUMNS].copy()
    if not isinstance(data.index, pd.DatetimeIndex):
        raise ValueError("OHLCV index must be a DatetimeIndex")
    if data.index.has_duplicates:
        raise ValueError("OHLCV index contains duplicate timestamps")
    if not data.index.is_monotonic_increasing:
        raise ValueError("OHLCV index must be sorted ascending")
    data = data.apply(pd.to_numeric, errors="coerce")
    if data.isna().any().any():
        raise ValueError("OHLCV data contains missing or non-numeric values")
    if (data[["open", "high", "low", "close"]] <= 0).any().any():
        raise ValueError("OHLC prices must be positive")
    if (data["volume"] < 0).any():
        raise ValueError("Volume cannot be negative")
    invalid_range = (data["high"] < data[["open", "low", "close"]].max(axis=1)) | (
        data["low"] > data[["open", "high", "close"]].min(axis=1)
    )
    if invalid_range.any():
        raise ValueError("OHLC values violate high/low price bounds")
    return data
