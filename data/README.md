# Data directory

Place locally obtained historical OHLCV files here. Do not commit licensed, private, or broker-restricted market data.

Expected CSV columns: `timestamp,open,high,low,close,volume`. Parse timestamp as the index before calling validation helpers. Record source, timezone, timeframe, adjustment method, and retrieval date in each experiment.
