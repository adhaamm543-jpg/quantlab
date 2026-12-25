import numpy as np
import pandas as pd

from quantlab.strategies.crt_weekly_execution import run_crt_weekly_execution_backtest


def test_execution_model_uses_next_week_open_to_open_returns():
    index = pd.bdate_range("2023-01-02", periods=100)
    close = pd.DataFrame(
        {"AAA": np.linspace(100.0, 200.0, len(index)),
         "SPY": np.linspace(400.0, 500.0, len(index))},
        index=index,
    )
    open_ = close * 0.99
    high = close * 1.01
    low = close * 0.98

    result = run_crt_weekly_execution_backtest(
        open_, close, high, low,
        start_date="2023-01-01", end_date="2024-01-01",
        tickers=("AAA", "SPY"),
    )

    assert result.summary.index.tolist() == [
        "CRT Weekly / Next Open", "SPY Buy & Hold / Next Open"
    ]
    assert len(result.equity) == len(result.signals) - 1
    assert "transaction_cost" in result.equity
    assert result.equity.index.equals(result.signals.index[1:])

    # Benchmark returns must be calculated from weekly first-open to
    # following-week first-open, not from close-to-close prices.
    weekly_open = open_.resample("W-FRI").first()
    expected_spy = (
        weekly_open.loc[result.signals.index, "SPY"].shift(-1)
        .div(weekly_open.loc[result.signals.index, "SPY"]).sub(1.0).iloc[:-1]
    )
    np.testing.assert_allclose(
        result.equity["spy_return"].to_numpy(), expected_spy.to_numpy()
    )


def test_execution_model_rejects_missing_spy():
    index = pd.bdate_range("2023-01-02", periods=20)
    panel = pd.DataFrame({"AAA": np.arange(20) + 100.0}, index=index)
    try:
        run_crt_weekly_execution_backtest(
            panel, panel, panel + 1, panel - 1, tickers=("AAA",)
        )
    except ValueError as exc:
        assert "SPY" in str(exc)
    else:
        raise AssertionError("Expected missing SPY to be rejected")
