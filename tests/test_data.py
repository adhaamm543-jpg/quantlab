import pandas as pd
import pytest

from quantlab.data.schema import validate_ohlcv


def test_rejects_invalid_high_low_range():
    index = pd.date_range("2024-01-01", periods=1)
    frame = pd.DataFrame({
        "open": [10], "high": [9], "low": [8], "close": [9], "volume": [1]
    }, index=index)
    with pytest.raises(ValueError):
        validate_ohlcv(frame)
