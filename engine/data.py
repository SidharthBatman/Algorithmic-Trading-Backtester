"""
data.py
-------
The DataHandler feeds market data into the system ONE BAR AT A TIME.

This is the single most important component for correctness. By only ever
exposing data up to the current bar, it makes lookahead bias structurally
impossible: a strategy literally cannot see tomorrow's price because the
DataHandler hasn't released it yet.

It reads a CSV of OHLCV data and, on each call to update_bars(), advances an
internal cursor by one row and pushes a MarketEvent onto the queue.
"""

from queue import Queue
import pandas as pd

from engine.events import MarketEvent


class HistoricCSVDataHandler:
    def __init__(self, events: Queue, csv_path: str, symbol: str):
        """
        events:   the shared event queue
        csv_path: path to a CSV with columns Date,Open,High,Low,Close,Volume
        symbol:   ticker label used in events
        """
        self.events = events
        self.symbol = symbol

        # Load the full series ONCE into memory. The cursor is what enforces
        # causality — we have all the data, but we hand it out one row at a time.
        df = pd.read_csv(csv_path, parse_dates=["Date"]).sort_values("Date")
        df = df.set_index("Date")
        self._bars = df
        self._dates = list(df.index)

        self._cursor = -1            # points at the latest *released* bar
        self.continue_backtest = True

        # Rolling window of bars released so far, for strategies that need history
        # (e.g. moving averages). Strategies read from here, never from self._bars.
        self.latest_bars = []

    def update_bars(self):
        """Advance one bar. Releases the next row and emits a MarketEvent.
        Called once per iteration of the main loop."""
        self._cursor += 1
        if self._cursor >= len(self._dates):
            # No more data — signal the main loop to stop.
            self.continue_backtest = False
            return

        date = self._dates[self._cursor]
        row = self._bars.loc[date]
        self.latest_bars.append((date, row))
        self.events.put(MarketEvent())

    def get_latest_bars(self, n: int = 1):
        """Return the last n released bars as a list of (date, row) tuples.
        Strategies call this. If fewer than n exist, returns what's available."""
        return self.latest_bars[-n:]

    def get_latest_bar_value(self, field: str = "Close"):
        """Convenience: the value of `field` on the most recent released bar."""
        if not self.latest_bars:
            return None
        _, row = self.latest_bars[-1]
        return row[field]

    def get_latest_bar_datetime(self):
        if not self.latest_bars:
            return None
        return self.latest_bars[-1][0]
