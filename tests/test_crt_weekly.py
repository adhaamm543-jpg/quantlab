import numpy as np
import pandas as pd
import pytest

from quantlab.strategies.crt_weekly import build_weekly_signals, run_crt_weekly_backtest


TICKERS = ("AAA", "SPY")


def daily_panels():
    index = pd.bdate_range("2023-01-02", periods=90)
    close = pd.DataFrame(
        {
            "AAA": np.linspace(100.0, 150.0, len(index)),
            "SPY": np.linspace(400.0, 440.0, len(index)),
        },
        index=index,
    )
    high = close + 2.0
    low = close - 2.0
    return close, high, low


def test_weekly_signal_panels_align_and_are_binary():
    close, high, low = daily_panels()
    weekly_close, signals, references = build_weekly_signals(
        close, high, low, tickers=TICKERS
    )
    assert weekly_close.index.equals(signals.index)
    assert signals.columns.tolist() == ["AAA"]
    assert set(signals.stack().unique()).issubset({False, True})
    assert references["previous_close"].columns.tolist() == ["AAA"]


def test_signal_uses_two_week_reference_and_buffer():
    index = pd.date_range("2024-01-05", periods=5, freq="W-FRI")
    close = pd.DataFrame({"AAA": [100, 100, 102, 110, 111], "SPY": [100] * 5}, index=index)
    high = pd.DataFrame({"AAA": [105, 106, 107, 108, 109], "SPY": [101] * 5}, index=index)
    low = pd.DataFrame({"AAA": [95, 96, 97, 98, 99], "SPY": [99] * 5}, index=index)
    _, signals, _ = build_weekly_signals(close, high, low, tickers=TICKERS, buffer=0.005)
    # At week 4, the signal uses week 3 close and week 2 high reference.
    assert bool(signals.iloc[4]["AAA"]) is True


def test_backtest_produces_spy_comparison_and_watchlist():
    close, high, low = daily_panels()
    result = run_crt_weekly_backtest(
        close, high, low, start_date="2023-01-01", end_date="2024-01-01",
        tickers=TICKERS,
    )
    assert result.summary.index.tolist() == ["CRT Weekly Upgraded", "SPY Buy & Hold"]
    assert {"crt_equity", "spy_equity"}.issubset(result.equity.columns)
    assert {"active_long", "entry_trigger", "exit_floor_2w"}.issubset(
        result.watchlist.columns
    )
    assert len(result.equity) >= 2


def test_invalid_costs_and_missing_spy_are_rejected():
    close, high, low = daily_panels()
    with pytest.raises(ValueError, match="fee_rate"):
        run_crt_weekly_backtest(close, high, low, fee_rate=-0.01, tickers=TICKERS)
    with pytest.raises(ValueError, match="SPY"):
        build_weekly_signals(close[["AAA"]], high[["AAA"]], low[["AAA"]], tickers=("AAA",))


def test_snapshot_loader_round_trips_saved_ohlc_and_metadata(tmp_path):
    import json

    from quantlab.cli_crt_weekly import _read_snapshot

    dates = pd.bdate_range("2024-01-02", periods=3)
    expected = pd.DataFrame({"AAA": [10.1, 10.2, 10.3], "SPY": [100.1, 100.2, 100.3]}, index=dates)
    expected.index.name = "Date"
    for field in ("open", "close", "high", "low"):
        expected.to_csv(tmp_path / f"adjusted_{field}.csv", index_label="Date")
    metadata = {
        "start": "2024-01-01",
        "end_exclusive": "2024-02-01",
        "tickers": ["AAA", "SPY"],
        "fee_rate": 0.005,
        "buffer": 0.005,
        "initial_cash": 10000.0,
    }
    (tmp_path / "run_metadata.json").write_text(json.dumps(metadata), encoding="utf-8")

    loaded_metadata, panels = _read_snapshot(tmp_path)

    assert loaded_metadata == metadata
    for field in ("open", "close", "high", "low"):
        pd.testing.assert_frame_equal(panels[field], expected)


def test_snapshot_loader_rejects_missing_ohlc_file(tmp_path):
    import json

    from quantlab.cli_crt_weekly import _read_snapshot

    metadata = {
        "start": "2024-01-01",
        "end_exclusive": "2024-02-01",
        "tickers": ["AAA", "SPY"],
        "fee_rate": 0.005,
        "buffer": 0.005,
        "initial_cash": 10000.0,
    }
    (tmp_path / "run_metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
    with pytest.raises(SystemExit, match="Snapshot OHLC file not found"):
        _read_snapshot(tmp_path)
