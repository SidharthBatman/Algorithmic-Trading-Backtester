"""
metrics.py
----------
Performance statistics computed from the equity curve.

These are hand-rolled (not pulled from a library) on purpose: in an interview
you want to explain exactly how a Sharpe ratio or a max drawdown is computed,
not point at a black box.
"""

import numpy as np
import pandas as pd


def sharpe_ratio(returns: pd.Series, periods: int = 252) -> float:
    """
    Annualized Sharpe ratio (risk-free rate assumed 0 for simplicity).

    Sharpe = mean(returns) / std(returns), scaled by sqrt(periods) to annualize.
    `periods` is bars per year: 252 for daily data, 12 for monthly, etc.
    A higher Sharpe means more return per unit of volatility.
    """
    if returns.std() == 0:
        return 0.0
    return np.sqrt(periods) * returns.mean() / returns.std()


def sortino_ratio(returns: pd.Series, periods: int = 252) -> float:
    """Like Sharpe but only penalizes *downside* volatility — upside swings
    shouldn't count as 'risk'. Uses std of negative returns only."""
    downside = returns[returns < 0]
    if downside.std() == 0:
        return 0.0
    return np.sqrt(periods) * returns.mean() / downside.std()


def max_drawdown(equity: pd.Series):
    """
    Largest peak-to-trough decline in the equity curve.

    Running max = the highest equity seen so far. Drawdown at each point is
    how far below that peak we currently are. Max drawdown is the worst such gap.
    Returns (max_drawdown_pct, duration_in_bars).
    """
    running_max = equity.cummax()
    drawdown = (equity - running_max) / running_max
    max_dd = drawdown.min()

    # Duration: longest stretch spent below a prior peak.
    duration, max_duration = 0, 0
    for dd in drawdown:
        duration = duration + 1 if dd < 0 else 0
        max_duration = max(max_duration, duration)
    return max_dd, max_duration


def cagr(equity: pd.Series, periods: int = 252) -> float:
    """Compound Annual Growth Rate. Smooths total return into a yearly rate."""
    n_periods = len(equity)
    if n_periods < 2 or equity.iloc[0] <= 0:
        return 0.0
    total_return = equity.iloc[-1] / equity.iloc[0]
    years = n_periods / periods
    return total_return ** (1 / years) - 1


def summary(curve: pd.DataFrame, periods: int = 252) -> dict:
    """Bundle all metrics into a dict for printing/reporting."""
    equity = curve["total"]
    returns = curve["returns"]
    max_dd, dd_dur = max_drawdown(equity)
    wins = (returns > 0).sum()
    losses = (returns < 0).sum()
    return {
        "Total Return %": (equity.iloc[-1] / equity.iloc[0] - 1) * 100,
        "CAGR %": cagr(equity, periods) * 100,
        "Sharpe": sharpe_ratio(returns, periods),
        "Sortino": sortino_ratio(returns, periods),
        "Max Drawdown %": max_dd * 100,
        "Drawdown Duration (bars)": dd_dur,
        "Win Rate %": 100 * wins / (wins + losses) if (wins + losses) else 0,
        "Final Equity": equity.iloc[-1],
    }
