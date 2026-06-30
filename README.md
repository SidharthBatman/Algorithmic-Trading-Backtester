# Event-Driven Backtester

A modular, event-driven backtesting framework for trading strategies, built to
mirror how production trading systems are architected — not a single-notebook
vectorized backtest. The design enforces causality (no lookahead bias) and
models real trading frictions (commission, slippage).

## Why event-driven?

A vectorized backtest computes signals over the entire price history at once.
It's fast, but it makes it dangerously easy to "use the future" — e.g.
accidentally letting today's decision depend on tomorrow's close.

This engine instead processes data **one bar at a time** through an event queue.
A strategy can only ever see data up to the current bar, so lookahead bias is
*structurally impossible*. That correctness property is the core design point.

## Architecture

Components communicate only through a shared event queue — never by calling each
other directly. The main loop routes each event to the component that handles it.

```
MarketEvent ─▶ Strategy ─▶ SignalEvent ─▶ Portfolio ─▶ OrderEvent
                                                            │
                                                            ▼
                          Portfolio ◀─ FillEvent ◀─ ExecutionHandler
```

| Component             | Responsibility                                            |
|-----------------------|-----------------------------------------------------------|
| `DataHandler`         | Releases bars one at a time; enforces no lookahead        |
| `Strategy`            | Reads data, emits trade *intentions* (SignalEvents)       |
| `Portfolio`           | Sizes orders, tracks cash/positions, records equity curve |
| `ExecutionHandler`    | Simulates the broker: applies slippage + commission       |
| `Backtest`            | Owns the queue and runs the heartbeat/drain event loop    |
| `metrics`             | Sharpe, Sortino, max drawdown, CAGR, win rate             |

## Project layout

```
backtester/
├── engine/
│   ├── events.py        # the 4 event types + their cash semantics
│   ├── data.py          # HistoricCSVDataHandler (the anti-lookahead component)
│   ├── strategy.py      # Strategy ABC
│   ├── portfolio.py     # bookkeeping + position sizing
│   ├── execution.py     # simulated broker (slippage, commission)
│   ├── metrics.py       # hand-rolled performance stats
│   └── backtest.py      # the event loop
├── strategies/
│   ├── moving_average.py   # MA-crossover strategy
│   └── buy_and_hold.py     # benchmark
├── tests/
│   └── test_backtester.py  # metrics, fills, and a no-lookahead test
├── fetch_data.py        # yfinance fetch w/ synthetic fallback
├── run.py               # entry point: strategy vs benchmark + plot
└── requirements.txt
```

## Setup

```bash
pip install -r requirements.txt
```

## Usage

```bash
# 1. Get data (real via yfinance, or synthetic fallback if offline)
python fetch_data.py AAPL 2020-01-01 2023-12-31 data/AAPL.csv

# 2. Run the strategy against the buy-and-hold benchmark
python run.py data/AAPL.csv AAPL
```

This prints two metric tables and saves `results/equity_curve.png`.

## Testing

```bash
pytest -q
```

The suite includes a `test_no_lookahead` case that proves the DataHandler never
exposes future bars — the property the whole design hinges on.

## Extending it

Write a new strategy by subclassing `Strategy` and implementing
`calculate_signals()`. It receives MarketEvents and pushes SignalEvents; it never
touches cash or sizing, which keeps strategies pure and testable.

## Design notes / known limitations (talking points)

- **Single asset.** The Portfolio tracks one symbol. Multi-asset support means
  generalizing positions to a dict and routing events by symbol.
- **Fills at close.** Orders fill at the current bar's close ± slippage. A more
  realistic model fills at next bar's open to avoid same-bar information.
- **Fixed share sizing.** Position sizing is a fixed share count; real systems
  size by volatility, risk budget, or Kelly fraction.
- **Biases to defend in interviews:** lookahead (handled structurally here),
  survivorship (test on delisted names too), overfitting (always hold out
  out-of-sample data), and transaction costs (modeled, and they matter — many
  gross-profitable strategies are net-negative).

## Possible v2 (resume flexes)

- Rewrite the hot loop in **C++** with **pybind11** bindings; benchmark
  throughput and put latency numbers on the resume.
- Wrap as a **FastAPI** service with a **React** dashboard for configuring runs
  and viewing results live.
