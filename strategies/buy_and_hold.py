"""
buy_and_hold.py
---------------
The benchmark. Buys on the first bar and holds forever.

Every strategy must be compared against this. "My strategy made 8%" is
meaningless until you know buy-and-hold made 12% over the same window. This is
the honesty check that catches strategies that merely rode a bull market.
"""

from engine.strategy import Strategy
from engine.events import SignalEvent, MarketEvent


class BuyAndHoldStrategy(Strategy):
    def __init__(self, data, events):
        super().__init__(data, events)
        self.bought = False

    def calculate_signals(self, event: MarketEvent):
        if event.type != "MARKET":
            return
        if not self.bought and self.data.get_latest_bars(1):
            dt = self.data.get_latest_bar_datetime()
            self.events.put(SignalEvent(self.data.symbol, dt, "LONG"))
            self.bought = True
