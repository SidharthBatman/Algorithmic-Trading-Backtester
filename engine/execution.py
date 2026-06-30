"""
execution.py
------------
The ExecutionHandler is the simulated broker.

It receives OrderEvents and produces FillEvents. The realism lives here: a real
order doesn't fill at the last printed price for free. We model two frictions:

  - Commission: what the broker charges. We use a simple per-share + minimum.
  - Slippage:   the gap between the price you wanted and the price you got,
                because your order moves the market / crosses the spread.

These frictions are why many "profitable" strategies die in production. Modeling
them is what makes a backtest honest.
"""

from queue import Queue

from engine.events import OrderEvent, FillEvent
from engine.data import HistoricCSVDataHandler


class SimulatedExecutionHandler:
    def __init__(self, data: HistoricCSVDataHandler, events: Queue,
                 commission_per_share: float = 0.005,
                 min_commission: float = 1.0,
                 slippage_bps: float = 5.0):
        """
        commission_per_share: dollars charged per share
        min_commission:       floor per order
        slippage_bps:         slippage in basis points (5 bps = 0.05%)
        """
        self.data = data
        self.events = events
        self.commission_per_share = commission_per_share
        self.min_commission = min_commission
        self.slippage_bps = slippage_bps

    def execute_order(self, event: OrderEvent):
        """Fill the order at the current close, adjusted for slippage, and
        charge commission. Emits a FillEvent."""
        price = self.data.get_latest_bar_value("Close")
        dt = self.data.get_latest_bar_datetime()

        # Slippage works against you: buys fill higher, sells fill lower.
        slip = self.slippage_bps / 10_000.0
        if event.direction == "BUY":
            fill_price = price * (1 + slip)
        else:
            fill_price = price * (1 - slip)

        commission = max(self.min_commission,
                         self.commission_per_share * event.quantity)

        self.events.put(FillEvent(
            timeindex=dt,
            symbol=event.symbol,
            quantity=event.quantity,
            direction=event.direction,
            fill_price=fill_price,
            commission=commission,
        ))
