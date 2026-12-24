import pandas as pd
import pytest

from quantlab.backtest.engine import run_backtest


def sample_data():
    index = pd.date_range("2024-01-01", periods=4, freq="4h")
    return pd.DataFrame({
        "open": [100.0, 101.0, 102.0, 103.0],
        "high": [101.0, 102.0, 103.0, 104.0],
        "low": [99.0, 100.0, 101.0, 102.0],
        "close": [100.0, 101.0, 102.0, 103.0],
        "volume": [1000] * 4,
    }, index=index)


def test_signal_executes_on_next_bar_and_finishes_flat():
    data = sample_data()
    target = pd.Series([1.0, 1.0, 0.0, 0.0], index=data.index)
    curve, trades = run_backtest(data, target, initial_cash=1000, commission_bps=0, slippage_bps=0)
    assert curve.iloc[0]["position"] == 0.0
    assert curve.iloc[1]["position"] == 1.0
    assert curve.iloc[-1]["position"] == 0.0
    assert len(trades) == 1
    assert trades.iloc[0]["pnl"] == pytest.approx(curve.iloc[-1]["equity"] - 1000.0)


def test_short_positions_are_rejected():
    data = sample_data()
    target = pd.Series([-1.0] * len(data), index=data.index)
    with pytest.raises(ValueError):
        run_backtest(data, target)
