"""
events.py
---------
Defines the four event types that flow through the backtester's queue.

The entire system is event-driven: components don't call each other directly.
Instead they push events onto a shared queue, and the main loop routes each
event to the component that knows how to handle it. This decoupling is what
makes the architecture realistic and testable.

Event flow:
    MarketEvent  -> Strategy reacts
    SignalEvent  -> Portfolio reacts
    OrderEvent   -> ExecutionHandler reacts
    FillEvent    -> Portfolio reacts (updates positions/cash)
"""

from dataclasses import dataclass
from datetime import datetime


class Event:
    """Base class. `type` lets the main loop route without isinstance chains."""
    type: str


@dataclass
class MarketEvent(Event):
    """
    Emitted by the DataHandler when a new bar of market data becomes available.
    It carries no payload because handlers read the 'current' bar from the
    DataHandler itself — the event is just a 'wake up, new data' signal.
    """
    type: str = "MARKET"


@dataclass
class SignalEvent(Event):
    """
    Emitted by a Strategy. Expresses an *intention* ("I think we should be long
    AAPL"), NOT an order. The Portfolio decides how many shares to actually buy.

    direction: "LONG", "SHORT", or "EXIT"
    strength:  optional conviction value a Portfolio could use for sizing.
    """
    symbol: str
    datetime: datetime
    direction: str
    strength: float = 1.0
    type: str = "SIGNAL"


@dataclass
class OrderEvent(Event):
    """
    Emitted by the Portfolio. A concrete order to send to the (simulated) broker.

    order_type: "MKT" (market) or "LMT" (limit)
    quantity:   always positive; `direction` carries the sign.
    direction:  "BUY" or "SELL"
    """
    symbol: str
    order_type: str
    quantity: int
    direction: str
    type: str = "ORDER"

    def __post_init__(self):
        assert self.quantity >= 0, "quantity must be non-negative"


@dataclass
class FillEvent(Event):
    """
    Emitted by the ExecutionHandler after an order is 'filled' by the simulated
    broker. Carries the actual fill price (after slippage) and commission so the
    Portfolio can update cash accurately.
    """
    timeindex: datetime
    symbol: str
    quantity: int
    direction: str
    fill_price: float
    commission: float
    type: str = "FILL"

    @property
    def cost(self) -> float:
        """Signed cash impact of the fill, including commission.
        BUY reduces cash; SELL increases it."""
        sign = 1 if self.direction == "BUY" else -1
        return sign * self.fill_price * self.quantity + self.commission
