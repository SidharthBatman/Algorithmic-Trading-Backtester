"""
fetch_data.py
-------------
Fetches historical OHLCV data to a CSV the backtester can read.

Primary path: yfinance (real market data). If that's unavailable (no network,
no package), it generates a synthetic geometric-Brownian-motion price series so
the backtester is always runnable. Synthetic data is for plumbing tests only —
never report metrics from it as if they were real.

Usage:
    python fetch_data.py AAPL 2020-01-01 2023-12-31 data/AAPL.csv
"""

import sys
import numpy as np
import pandas as pd


def fetch_real(symbol, start, end):
    import yfinance as yf
    df = yf.download(symbol, start=start, end=end, progress=False)
    df = df.reset_index()[["Date", "Open", "High", "Low", "Close", "Volume"]]
    df.columns = ["Date", "Open", "High", "Low", "Close", "Volume"]
    return df


def fetch_synthetic(start, end, seed=42):
    """Geometric Brownian motion — a standard toy model for prices.
    daily return ~ drift + volatility * normal noise; price compounds it."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start=start, end=end)
    n = len(dates)
    mu, sigma = 0.0003, 0.02          # ~7.5% drift, ~32% annual vol
    rets = rng.normal(mu, sigma, n)
    close = 100 * np.exp(np.cumsum(rets))
    open_ = close * (1 + rng.normal(0, 0.002, n))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.003, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.003, n)))
    vol = rng.integers(1_000_000, 5_000_000, n)
    return pd.DataFrame({"Date": dates, "Open": open_, "High": high,
                         "Low": low, "Close": close, "Volume": vol})


def main():
    symbol = sys.argv[1] if len(sys.argv) > 1 else "SYNTH"
    start = sys.argv[2] if len(sys.argv) > 2 else "2020-01-01"
    end = sys.argv[3] if len(sys.argv) > 3 else "2023-12-31"
    out = sys.argv[4] if len(sys.argv) > 4 else f"data/{symbol}.csv"

    try:
        df = fetch_real(symbol, start, end)
        print(f"Fetched {len(df)} real bars for {symbol}")
    except Exception as e:
        print(f"yfinance unavailable ({e}); generating synthetic data.")
        df = fetch_synthetic(start, end)
        print(f"Generated {len(df)} synthetic bars")

    df.to_csv(out, index=False)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
