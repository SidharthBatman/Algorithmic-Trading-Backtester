"""
strategy.py
-----------
Abstract base class for all strategies.

A Strategy listens for MarketEvents and decides whether to emit a SignalEvent.
It NEVER touches cash, position sizes, or orders — that's the Portfolio's job.
This separation keeps strategies pure: they express *what* to do, not *how much*.

To write a new strategy, subclass Strategy and implement calculate_signals().
"""

from abc import ABC, abstractmethod
from queue import Queue

from engine.data import HistoricCSVDataHandler


class Strategy(ABC):
    def __init__(self, data: HistoricCSVDataHandler, events: Queue):
        self.data = data
        self.events = events

    @abstractmethod
    def calculate_signals(self, event):
        """Called on every MarketEvent. Inspect self.data and optionally
        push a SignalEvent onto self.events."""
        raise NotImplementedError
