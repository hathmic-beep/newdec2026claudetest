"""Analyst-style rules: hard filters, then a 0-100 score. Uses only data up to each day."""
import pandas as pd
import config as cfg


def signals(df, nifty_close):
    o, h, l, c, v = (df[k] for k in ["Open", "High", "Low", "Close", "Volume"])
    sma50, sma200 = c.rolling(50).mean(), c.rolling(200).mean()
    ema20 = c.ewm(span=20, adjust=False).mean()
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    down = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = 100 - 100 / (1 + up / down)
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
    vol_x = v / v.shift().rolling(20).mean()
    nifty = nifty_close.reindex(c.index).ffill()
    rel = c.pct_change(63) - nifty.pct_change(63)

    liquid = (c * v).rolling(20).mean() > cfg.MIN_TURNOVER
    trend = (c > sma50) & (sma50 > sma200) & (rel > 0)
    breakout = (c > h.shift().rolling(20).max()) & (vol_x > 1.5) & rsi.between(55, 75)
    pullback = (l <= ema20 * 1.01) & (c > ema20) & (c > h.shift()) & rsi.between(45, 65)

    score = (
        (rel.clip(0, 0.3) / 0.3) * 40                 # relative strength
        + (vol_x.clip(0, 3) / 3) * 25                 # volume conviction
        + (sma200.pct_change(20).clip(0, 0.05) / 0.05) * 20  # long-term trend
        + (1 - (c / ema20 - 1).clip(0, 0.1) / 0.1) * 15      # not over-extended
    )
    ok = liquid & trend & (breakout | pullback) & (score >= cfg.MIN_SCORE)
    return pd.DataFrame({"signal": ok, "score": score, "atr": atr, "close": c,
                         "setup": breakout.map({True: "Breakout", False: "Pullback"})})
