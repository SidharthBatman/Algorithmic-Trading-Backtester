"""
run.py
------
Entry point. Runs a strategy AND the buy-and-hold benchmark on the same data,
prints both metric tables, and saves an equity-curve comparison plot.

Usage:
    python run.py data/AAPL.csv AAPL
"""

import sys
import matplotlib
matplotlib.use("Agg")               # headless backend, saves to file
import matplotlib.pyplot as plt

from engine.backtest import Backtest
from engine.metrics import summary
from strategies.moving_average import MovingAverageCrossStrategy
from strategies.buy_and_hold import BuyAndHoldStrategy


def print_table(name, stats):
    print(f"\n=== {name} ===")
    for k, v in stats.items():
        print(f"  {k:28s}: {v:>12.2f}")


def main():
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "data/SYNTH.csv"
    symbol = sys.argv[2] if len(sys.argv) > 2 else "SYNTH"

    # Strategy under test
    bt = Backtest(csv_path, symbol, MovingAverageCrossStrategy,
                  strategy_kwargs={"short_window": 20, "long_window": 50})
    strat_curve = bt.run()

    # Benchmark
    bench = Backtest(csv_path, symbol, BuyAndHoldStrategy)
    bench_curve = bench.run()

    strat_stats = summary(strat_curve)
    bench_stats = summary(bench_curve)
    print_table("Moving Average Crossover", strat_stats)
    print_table("Buy & Hold (benchmark)", bench_stats)

    # Plot equity curves together
    plt.figure(figsize=(11, 6))
    plt.plot(strat_curve.index, strat_curve["total"], label="MA Crossover")
    plt.plot(bench_curve.index, bench_curve["total"], label="Buy & Hold",
             alpha=0.7)
    plt.title(f"Equity Curve — {symbol}")
    plt.xlabel("Date")
    plt.ylabel("Portfolio Value ($)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig("results/equity_curve.png", dpi=120)
    print("\nSaved results/equity_curve.png")


if __name__ == "__main__":
    main()
