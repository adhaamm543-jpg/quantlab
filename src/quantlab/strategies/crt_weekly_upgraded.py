import numpy as np
import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt

# ==========================================
# CRT Weekly Upgraded - Final Colab Script
# ==========================================
TICKERS = ["NVDA", "AAPL", "MSFT", "AMZN", "TSLA", "AVGO", "AMD", "COST", "SPY"]
START_DATE = "2020-01-01"
END_DATE = "2026-12-24"
CASH_TOTAL = 10000.0
FEE_RATE = 0.005   # 0.5% per switch (cash account, no leverage)
BUFFER = 0.005     # 0.5% breakout confirmation above reference high

raw = yf.download(TICKERS, start=START_DATE, end=END_DATE, auto_adjust=True, progress=False)

def extract_field(raw_df, field):
    if isinstance(raw_df.columns, pd.MultiIndex):
        if field in raw_df.columns.get_level_values(0):
            df = raw_df[field].copy()
        else:
            df = raw_df.xs(field, axis=1, level=-1).copy()
    else:
        df = raw_df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df.sort_index().ffill()

close_d = extract_field(raw, "Close")
high_d  = extract_field(raw, "High")
low_d   = extract_field(raw, "Low")

cols = [c for c in TICKERS if c in close_d.columns and c in high_d.columns and c in low_d.columns]
stocks = [c for c in cols if c != "SPY"]

# Weekly candles (W-FRI)
close_w = close_d[cols].resample("W-FRI").last().dropna(how="all")
high_w  = high_d[cols].resample("W-FRI").max().reindex(close_w.index).ffill()
low_w   = low_d[cols].resample("W-FRI").min().reindex(close_w.index).ffill()

# No-lookahead CRT Weekly Upgraded signals
c_prev     = close_w[stocks].shift(1)
h_ref      = high_w[stocks].shift(2)
l_ref      = low_w[stocks].shift(2)
mid_ref    = 0.5 * (h_ref + l_ref)
exit_floor = low_w[stocks].rolling(2).min().shift(2)

long_ev = (c_prev > h_ref * (1.0 + BUFFER)) & (c_prev > mid_ref)
exit_ev = (c_prev < exit_floor)

state = pd.DataFrame(np.nan, index=close_w.index, columns=stocks)
state = state.mask(long_ev.fillna(False), 1.0)
state = state.mask(exit_ev.fillna(False), 0.0)
sig_full = state.ffill().fillna(0.0).gt(0.5)

# Continuous 2020-2026 backtest
sub_c = close_w.loc[START_DATE:END_DATE]
sig   = sig_full.loc[START_DATE:END_DATE]

w_ret = sub_c[stocks].pct_change().fillna(0.0)
sw    = sig.astype(int).diff().abs().fillna(0)
init_e = int(sig.iloc[0].sum())
total_switches = int(sw.sum().sum()) + init_e

net_ret = (w_ret * sig).mean(axis=1) - (sw.mean(axis=1) * FEE_RATE)
net_ret.iloc[0] -= (init_e / len(stocks)) * FEE_RATE
curve_crt = CASH_TOTAL * (1.0 + net_ret).cumprod()

spy = sub_c["SPY"]
curve_spy = CASH_TOTAL * (1.0 - FEE_RATE) * (spy / spy.iloc[0])

def summarize(curve, name, switches_val):
    final = float(curve.iloc[-1])
    ret = (final / CASH_TOTAL - 1.0) * 100.0
    dd_s = (curve.cummax() - curve) / curve.cummax() * 100.0
    dd = float(dd_s.max())
    dd_dt = dd_s.idxmax().strftime("%Y-%m-%d")
    yrs = max((curve.index[-1] - curve.index[0]).days / 365.25, 0.01)
    cagr = ((final / CASH_TOTAL) ** (1.0 / yrs) - 1.0) * 100.0
    calmar = (cagr / dd) if dd > 0 else np.nan
    return {
        "strategy": name,
        "switches": switches_val,
        "final_$": round(final, 2),
        "ret_%": round(ret, 2),
        "cagr_%": round(cagr, 2),
        "max_dd_%": round(dd, 2),
        "dd_date": dd_dt,
        "calmar": round(calmar, 2),
    }

summary_df = pd.DataFrame([
    summarize(curve_crt, "CRT Weekly Upgraded (BUF 0.5%)", total_switches),
    summarize(curve_spy, "SPY Buy & Hold", 1),
]).set_index("strategy")

print("=== Continuous 2020-2026 Summary ===")
print(summary_df.to_string())

# Latest weekly watchlist for paper trading
last_dt = sub_c.index[-1]
prev_dt = sub_c.index[-2]
watch = pd.DataFrame({
    "prev_close": c_prev.loc[last_dt].round(2),
    "entry_trig_0.5%": (h_ref.loc[last_dt] * (1.0 + BUFFER)).round(2),
    "mid_ref": mid_ref.loc[last_dt].round(2),
    "exit_floor_2w": exit_floor.loc[last_dt].round(2),
    "active_long": sig.loc[last_dt],
    "changed_last_wk": sw.loc[last_dt].gt(0),
})
print(f"\n=== Paper Watchlist (as of {last_dt.strftime('%Y-%m-%d')}, prev close {prev_dt.strftime('%Y-%m-%d')}) ===")
print(watch.to_string())

watch.to_csv("crt_weekly_upgraded_watchlist.csv")

# Equity curve & drawdown
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
ax1.plot(curve_crt.index, curve_crt, label="CRT Weekly Upgraded (0.5%)")
ax1.plot(curve_spy.index, curve_spy, label="SPY Buy & Hold")
ax1.set_title("2020-2026 Continuous Equity & Drawdown ($10k, 0.5% fee)")
ax1.legend(); ax1.grid(True, alpha=0.3)

dd_crt = (curve_crt.cummax() - curve_crt) / curve_crt.cummax() * 100.0
dd_spy = (curve_spy.cummax() - curve_spy) / curve_spy.cummax() * 100.0
ax2.fill_between(dd_crt.index, -dd_crt, 0, alpha=0.35, label="CRT DD %")
ax2.fill_between(dd_spy.index, -dd_spy, 0, alpha=0.25, label="SPY DD %")
ax2.set_ylabel("Drawdown %")
ax2.legend(); ax2.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()
