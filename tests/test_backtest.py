import numpy as np
import pandas as pd
import config as cfg
from backtest import run, report


def fake(seed, idx):
    r = np.random.default_rng(seed)
    c = 500 * np.exp(np.cumsum(r.normal(0.001, 0.018, len(idx))))
    o = c * (1 + r.normal(0, 0.005, len(idx)))
    return pd.DataFrame({"Open": o, "High": np.maximum(o, c) * 1.01,
                         "Low": np.minimum(o, c) * 0.99, "Close": c,
                         "Volume": r.lognormal(13.5, 0.6, len(idx))}, index=idx)


def test_accounting(tmp_path):
    idx = pd.bdate_range("2021-01-01", periods=1300)
    stocks = {f"S{i}": fake(i, idx) for i in range(60)}
    nifty = fake(999, idx)["Close"]
    equity, trades, open_pos = run(stocks, nifty)
    assert len(trades) > 0
    assert equity.positions.max() <= cfg.CAPITAL // cfg.POSITION
    held = sum(p["qty"] * p["last"] - p["cost"] for p in open_pos.values())
    assert np.isclose(equity.value.iloc[-1], cfg.CAPITAL + trades.pnl.sum() + held)
    report(equity, trades, open_pos, nifty, out=tmp_path)
