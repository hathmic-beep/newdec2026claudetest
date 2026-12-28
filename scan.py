"""Today's picks using the same rules as the backtest. Run after market close."""
from data import load
from strategy import signals
import config as cfg

stocks, nifty = load()
day = nifty.index[-1]
print("Signals for", day.date())
if cfg.MARKET_FILTER and nifty.iloc[-1] <= nifty.rolling(50).mean().iloc[-1]:
    raise SystemExit("Market filter is off: no new buys.")
picks = []
for sym, df in stocks.items():
    t = signals(df, nifty)
    if day in t.index and t.at[day, "signal"]:
        s = t.loc[day]
        risk = cfg.STOP_ATR * s["atr"]
        picks.append((s["score"], sym, s["setup"], s["close"], s["close"] - risk,
                      s["close"] + cfg.TARGET_R * risk))
for p in sorted(picks, reverse=True)[:10]:
    print("{1:12} {2:9} score {0:.0f}  close {3:.2f}  stop {4:.2f}  target {5:.2f}".format(*p))
if not picks:
    print("No setups.")
