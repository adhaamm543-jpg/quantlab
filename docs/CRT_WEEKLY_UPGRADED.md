# CRT Weekly Upgraded — Research Record

**Status:** Implemented in QuantLab; reported historical performance remains unverified; not approved for live trading.  
**Recorded:** 2026-12-25  
**Reported backtest window:** 2020–2026 (exact start/end timestamps and bar convention not supplied).  
**Reported parameter:** BUF = 0.5% (meaning and implementation not yet documented).  
**Timeframe:** Weekly W-FRI bars, as specified by the supplied source code.

## 1. Reported continuous backtest results

The following figures were supplied by the project owner. They have not yet been independently reproduced or audited.

| Metric | CRT Weekly Upgraded (BUF 0.5%) | SPY Buy & Hold |
|---|---:|---:|
| Switches | 443 | 1 |
| Final equity | $36,316.04 | $24,768.90 |
| Total return | 263.16% | 147.69% |
| CAGR | 20.37% | 13.93% |
| Maximum drawdown | 24.63% | 31.83% |
| Drawdown date | 2022-07-01 | 2020-03-20 |
| Calmar ratio | 0.83 | 0.44 |

**Assumed starting equity:** $10,000, implied by the reported final equity and total return. Confirm this against the original backtest configuration.

### Initial interpretation

- The reported strategy outperformed SPY by 115.47 percentage points in cumulative return.
- Reported CAGR exceeded SPY by 6.44 percentage points.
- Reported maximum drawdown was 7.20 percentage points lower.
- Reported Calmar ratio was approximately 1.89 times SPY's.

These are descriptive comparisons only. They do not establish a persistent statistical edge or predict future returns.

## 2. Paper watchlist snapshot

**Snapshot label supplied:** as of 2026-12-18; previous close date supplied: 2026-12-11.

| Ticker | Previous close | Entry trigger (+0.5%) | Mid reference | Exit floor (2W) | Active long | Changed last week |
|---|---:|---:|---:|---:|---|---|
| NVDA | 127.53 | 160.52 | 148.12 | 136.51 | No | No |
| AAPL | 338.65 | 361.24 | 351.58 | 343.72 | No | Yes |
| MSFT | 439.91 | 498.38 | 471.01 | 446.13 | No | No |
| AMZN | 252.39 | 268.33 | 259.06 | 235.96 | Yes | No |
| TSLA | 349.17 | 432.65 | 417.30 | 357.64 | No | Yes |
| AVGO | 350.15 | 347.15 | 328.82 | 277.49 | Yes | No |
| AMD | 420.28 | 495.23 | 459.62 | 370.40 | Yes | No |
| COST | 1048.88 | 1124.04 | 1094.83 | 1055.39 | No | Yes |

This is a historical paper-watchlist snapshot, not a current signal list. Prices and states must be refreshed before any analysis or use.

## 3. Strategy mechanics — recovered from the supplied source code

The supplied source code now defines the following calculation. QuantLab preserves the original Colab file and provides a reusable implementation in `src/quantlab/strategies/crt_weekly.py` plus the `quantlab-crt-weekly` CLI.

- Exact meaning and calculation of CRT.
- Candle/timeframe construction and signal confirmation timing.
- Exact entry, exit, reversal, and position-switch rules.
- Meaning of BUF and why 0.5% is used.
- Meaning and calculation of Mid Reference and Exit Floor 2W.
- Whether signals use weekly close only or can trigger intraperiod.
- Position sizing, exposure limits, cash handling, and simultaneous positions.
- Whether the 443 switches count entries, exits, symbol rotations, or another event.
- Commission, spread, slippage, dividends, corporate actions, and fill assumptions.
- Universe selection rules and treatment of delisted securities.
- Data vendor, timezone, adjustment policy, and exact test dates.

**Source status:** the original source is preserved at `src/quantlab/strategies/crt_weekly_upgraded.py`; the reusable module and CLI are implemented. The raw data snapshot, immutable run configuration, trade ledger and original equity curve are still required for reproduction.



### Implemented calculation

- Universe: NVDA, AAPL, MSFT, AMZN, TSLA, AVGO, AMD and COST; SPY is the benchmark.
- Daily adjusted OHLC data is aggregated into W-FRI weekly bars.
- Prior weekly close: `close_w.shift(1)`.
- Reference high/low: weekly high/low shifted by two bars.
- Midpoint: half the sum of that reference high and low.
- Exit floor: rolling two-week minimum low, shifted by two bars.
- Entry: prior weekly close exceeds reference high by the configured buffer (0.5% by default) and is above the midpoint.
- Exit: prior weekly close is below the two-week exit floor.
- State persists until a new entry or exit event.
- Portfolio return: arithmetic mean of each stock's weekly close-to-close return multiplied by its active signal.
- Switch cost: average switch count across the fixed stock universe multiplied by the fee rate; initial active positions are charged proportionally.
- SPY benchmark: buy-and-hold price ratio with one initial fee.

This reproduces the source script's arithmetic, not a fill-level multi-asset cash ledger. It does not model per-symbol cash balances or execution at weekly opens. See [CRT Weekly QuantLab integration](CRT_WEEKLY_INTEGRATION.md) for the explicit modeling caveat and run instructions.

## 4. Validation plan

Before treating the reported performance as evidence of an investable edge:

1. Reproduce the original results from the exact code, raw data, parameters, and execution assumptions.
2. Audit look-ahead bias, repainting, survivorship bias, selection bias, and use of future constituents.
3. Define what one “switch” means and reconcile the count with the trade ledger.
4. Include realistic commissions, spread, slippage, and execution timing.
5. Compare against SPY over identical dates, cash assumptions, and exposure conventions.
6. Separate development, validation, and untouched out-of-sample periods.
7. Run walk-forward tests, market-regime analysis, parameter sensitivity, and Monte Carlo/bootstrap analysis.
8. Report trade count, exposure, turnover, average win/loss, profit factor, expectancy, time under water, and recovery time.
9. Verify the watchlist calculations independently and label stale snapshots clearly.

## 5. Current conclusion

The supplied report is promising on its face: higher reported return and CAGR with a lower reported maximum drawdown than SPY. However, the strategy rules and test methodology are not included in the supplied summary. The result is therefore **unverified** and must remain a research record, not a live-trading recommendation.

## 6. Next required inputs

- Full CRT Weekly Upgraded source code.
- Exact backtest configuration and parameter file.
- Raw data files and their source/timeframe.
- Trade ledger and equity curve.
- Definition of each watchlist column.

The separate QuantLab module and automated tests now exist. Once the same raw data snapshot and run artifacts are available, reproduce the reported metrics and reconcile any differences without changing the preserved source rules.
