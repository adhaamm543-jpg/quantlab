import pandas as pd

from quantlab.strategies.ma_channel import ma_channel_signals


def test_channel_signals_are_binary_and_aligned():
    index = pd.date_range("2024-01-01", periods=120, freq="4h")
    close = pd.Series(range(100, 220), index=index, dtype=float)
    frame = pd.DataFrame({
        "open": close, "high": close + 1, "low": close - 1,
        "close": close, "volume": 1000,
    }, index=index)
    signals = ma_channel_signals(frame, window=10)
    assert signals.index.equals(index)
    assert set(signals.unique()).issubset({0.0, 1.0})
    assert signals.iloc[-1] == 1.0
