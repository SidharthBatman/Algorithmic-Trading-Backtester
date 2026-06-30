"""
moving_average.py
-----------------
Moving-average crossover — the canonical first strategy.

Idea: compare a short-window average to a long-window average of price.
  - short crosses ABOVE long  -> uptrend starting   -> go LONG
  - short crosses BELOW long  -> uptrend ending      -> EXIT

It's not meant to be profitable; it's meant to exercise the whole pipeline end
to end with logic you can reason about by hand.
"""

import numpy as np

from engine.strategy import Strategy
from engine.events import SignalEvent, MarketEvent


class MovingAverageCrossStrategy(Strategy):
    def __init__(self, data, events, short_window: int = 20, long_window: int = 50):
        super().__init__(data, events)
        self.short_window = short_window
        self.long_window = long_window
        self.invested = False   # tracks whether we currently hold a position

    def calculate_signals(self, event: MarketEvent):
        if event.type != "MARKET":
            return

        # Need at least long_window bars before we can compute the long MA.
        bars = self.data.get_latest_bars(self.long_window)
        if len(bars) < self.long_window:
            return

        closes = np.array([row["Close"] for _, row in bars])
        short_ma = closes[-self.short_window:].mean()
        long_ma = closes.mean()   # over the full long_window slice

        dt = self.data.get_latest_bar_datetime()
        symbol = self.data.symbol

        if short_ma > long_ma and not self.invested:
            self.events.put(SignalEvent(symbol, dt, "LONG"))
            self.invested = True
        elif short_ma < long_ma and self.invested:
            self.events.put(SignalEvent(symbol, dt, "EXIT"))
            self.invested = False
