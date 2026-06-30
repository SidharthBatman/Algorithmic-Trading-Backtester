"""
portfolio.py
------------
The Portfolio is the bookkeeper and the risk manager.

Two responsibilities:
1. On a SignalEvent: decide position size and emit an OrderEvent.
   (This is where sizing / risk limits live.)
2. On a FillEvent: update positions and cash with the *actual* fill price.

It also records the equity curve — the account's total value over time — which
is the raw material for every performance metric.
"""

from queue import Queue
import pandas as pd

from engine.events import OrderEvent, FillEvent, SignalEvent
from engine.data import HistoricCSVDataHandler


class Portfolio:
    def __init__(self, data: HistoricCSVDataHandler, events: Queue,
                 initial_capital: float = 100_000.0, order_size: int = 100):
        """
        initial_capital: starting cash
        order_size:      fixed number of shares per trade (simple sizing for v1)
        """
        self.data = data
        self.events = events
        self.symbol = data.symbol
        self.initial_capital = initial_capital
        self.order_size = order_size

        # Current state
        self.position = 0          # shares held (negative = short)
        self.cash = initial_capital

        # History for the equity curve: list of dicts, one per bar.
        self.history = []

    # ---- Signal -> Order ------------------------------------------------
    def update_signal(self, event: SignalEvent):
        """Translate a strategy's intention into a concrete order.
        v1 logic: go to a fixed long position, or flatten on EXIT."""
        if event.direction == "LONG" and self.position <= 0:
            # Buy enough to flip from current (possibly short/flat) to +order_size
            qty = self.order_size - self.position
            self.events.put(OrderEvent(self.symbol, "MKT", qty, "BUY"))

        elif event.direction == "SHORT" and self.position >= 0:
            qty = self.order_size + self.position
            self.events.put(OrderEvent(self.symbol, "MKT", qty, "SELL"))

        elif event.direction == "EXIT" and self.position != 0:
            qty = abs(self.position)
            direction = "SELL" if self.position > 0 else "BUY"
            self.events.put(OrderEvent(self.symbol, "MKT", qty, direction))

    # ---- Fill -> updated books -----------------------------------------
    def update_fill(self, event: FillEvent):
        """Apply a fill: adjust share count and cash."""
        signed_qty = event.quantity if event.direction == "BUY" else -event.quantity
        self.position += signed_qty
        self.cash -= event.cost   # cost is signed and includes commission

    # ---- Mark-to-market each bar ---------------------------------------
    def update_timeindex(self):
        """Called once per bar (after handlers run). Records current equity =
        cash + market value of the position at the current close."""
        price = self.data.get_latest_bar_value("Close")
        dt = self.data.get_latest_bar_datetime()
        if price is None:
            return
        holdings_value = self.position * price
        total = self.cash + holdings_value
        self.history.append({
            "datetime": dt,
            "cash": self.cash,
            "position": self.position,
            "price": price,
            "holdings": holdings_value,
            "total": total,
        })

    def curve(self) -> pd.DataFrame:
        """Return the equity curve as a DataFrame indexed by datetime, with a
        'returns' column (per-bar pct change of total equity)."""
        df = pd.DataFrame(self.history).set_index("datetime")
        df["returns"] = df["total"].pct_change().fillna(0.0)
        return df
