"""
test_backtester.py
------------------
Unit tests covering the parts most likely to hide bugs:
  - metrics math
  - fill accounting (cash/commission)
  - the no-lookahead guarantee (the correctness property worth defending)

Run from the project root:
    pytest -q
"""

import numpy as np
import pandas as pd
from queue import Queue

from engine.events import FillEvent
from engine.metrics import sharpe_ratio, max_drawdown, cagr
from engine.data import HistoricCSVDataHandler


# ---- metrics --------------------------------------------------------------
def test_sharpe_zero_when_no_volatility():
    r = pd.Series([0.0, 0.0, 0.0])
    assert sharpe_ratio(r) == 0.0


def test_sharpe_positive_for_steady_gains():
    r = pd.Series([0.01, 0.012, 0.009, 0.011])
    assert sharpe_ratio(r) > 0


def test_max_drawdown_basic():
    equity = pd.Series([100, 120, 90, 130])   # peak 120 -> trough 90 = -25%
    dd, _ = max_drawdown(equity)
    assert abs(dd - (-0.25)) < 1e-9


def test_cagr_doubling_in_one_year():
    equity = pd.Series(np.linspace(100, 200, 252))
    assert abs(cagr(equity) - 1.0) < 0.05    # ~100% growth


# ---- fill accounting ------------------------------------------------------
def test_fill_cost_buy_includes_commission():
    f = FillEvent("2020-01-01", "X", 100, "BUY", fill_price=10.0, commission=1.0)
    # 100 shares * $10 + $1 commission = $1001 cash out
    assert abs(f.cost - 1001.0) < 1e-9


def test_fill_cost_sell_is_negative_cash_out():
    f = FillEvent("2020-01-01", "X", 100, "SELL", fill_price=10.0, commission=1.0)
    # selling brings cash IN: -100*10 + 1 = -999  (negative cost = cash gained)
    assert abs(f.cost - (-999.0)) < 1e-9


# ---- the no-lookahead guarantee ------------------------------------------
def test_no_lookahead(tmp_path):
    """After releasing k bars, the handler must expose exactly k bars and the
    last one must be row k-1 — never anything from the future."""
    df = pd.DataFrame({
        "Date": pd.bdate_range("2020-01-01", periods=10),
        "Open": range(10), "High": range(10), "Low": range(10),
        "Close": range(10), "Volume": range(10),
    })
    csv = tmp_path / "t.csv"
    df.to_csv(csv, index=False)

    q = Queue()
    dh = HistoricCSVDataHandler(q, str(csv), "T")
    for k in range(1, 6):
        dh.update_bars()
        bars = dh.get_latest_bars(100)         # ask for more than exist
        assert len(bars) == k                  # only k released
        assert bars[-1][1]["Close"] == k - 1   # newest is the k-th row
