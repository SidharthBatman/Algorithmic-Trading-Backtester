"""
backtest.py
-----------
The heart of the system: the event loop.

It owns the shared queue and the four components, then runs two nested loops:

  OUTER loop (heartbeat): advance the DataHandler by one bar.
  INNER loop (drain):     process every event the bar generated, until the
                          queue is empty, before moving to the next bar.

Routing is by event.type. Each handler may push *new* events back onto the
queue (Signal -> Order -> Fill), and the inner loop keeps draining until the
chain is fully resolved. This ordering guarantees causality: all of bar N's
consequences settle before bar N+1 is ever released.
"""

from queue import Queue, Empty

from engine.data import HistoricCSVDataHandler
from engine.portfolio import Portfolio
from engine.execution import SimulatedExecutionHandler


class Backtest:
    def __init__(self, csv_path, symbol, strategy_class,
                 initial_capital=100_000.0, strategy_kwargs=None,
                 exec_kwargs=None):
        self.events = Queue()
        self.data = HistoricCSVDataHandler(self.events, csv_path, symbol)
        self.strategy = strategy_class(self.data, self.events,
                                       **(strategy_kwargs or {}))
        self.portfolio = Portfolio(self.data, self.events, initial_capital)
        self.execution = SimulatedExecutionHandler(self.data, self.events,
                                                   **(exec_kwargs or {}))

    def run(self):
        while True:
            # --- OUTER: heartbeat -------------------------------------
            if self.data.continue_backtest:
                self.data.update_bars()
            else:
                break

            # --- INNER: drain the queue for this bar ------------------
            while True:
                try:
                    event = self.events.get(block=False)
                except Empty:
                    break

                if event.type == "MARKET":
                    self.strategy.calculate_signals(event)
                elif event.type == "SIGNAL":
                    self.portfolio.update_signal(event)
                elif event.type == "ORDER":
                    self.execution.execute_order(event)
                elif event.type == "FILL":
                    self.portfolio.update_fill(event)

            # Mark-to-market once per bar, after all events settle.
            self.portfolio.update_timeindex()

        return self.portfolio.curve()
