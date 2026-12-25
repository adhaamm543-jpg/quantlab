# CRT Weekly — execution-timed research model

This model is intentionally separate from the source-faithful port.

## Execution convention

- Weekly signals are still calculated with the original CRT formulas. The
  signal for week *t* uses the previous weekly close and reference data from
  two weekly bars earlier, so it is known before week *t* begins.
- Entries and exits occur at the first available weekly open for week *t*.
- A position then earns the open-to-open return from week *t* to week *t+1*.
- The portfolio uses fixed equal-weight slots across the stock universe.
  Inactive slots remain cash; active slots are not levered or reweighted.
- A fee is charged for each slot activation or deactivation, including
  initial active slots. SPY is bought at the first weekly open and held.

## Why two results are required

The original Colab calculation applies a signal to a close-to-close return
that begins before the signal could be executed. It remains preserved in
`crt_weekly.py` for exact comparison with the supplied source. This module
provides a more conservative, executable timing convention without silently
rewriting the original.

## Limitations

This is still a simplified portfolio simulation, not broker-grade execution.
It uses weekly OHLC bars, assumes fills at the first weekly open, does not model
spread, slippage, partial fills, market impact, taxes, or symbol-specific
corporate-action handling. The same adjusted OHLC data source must be used for
all fields. Historical universe selection and survivorship bias remain open
research issues.
