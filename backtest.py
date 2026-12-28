from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import config as cfg
from strategy import signals


def run(stocks, nifty):
    sig = {s: signals(df, nifty) for s, df in stocks.items()}
    start = nifty.index[-1] - pd.DateOffset(years=cfg.YEARS)
    days = nifty.index[nifty.index >= start]
    market_ok = nifty > nifty.rolling(50).mean()
    cash, open_pos, pending, trades, curve = float(cfg.CAPITAL), {}, [], [], []

    def close_position(sym, day, price, reason):
        nonlocal cash
        p = open_pos.pop(sym)
        proceeds = p["qty"] * price * (1 - cfg.SLIPPAGE) * (1 - cfg.COST)
        cash += proceeds
        trades.append({"symbol": sym, "setup": p["setup"], "entry_date": p["date"],
                       "exit_date": day, "entry": p["entry"], "exit": price,
                       "qty": p["qty"], "pnl": proceeds - p["cost"], "reason": reason})

    for day in days:
        # 1. Buy yesterday's picks at today's open
        for sym, s in pending:
            df = stocks[sym]
            if day not in df.index or sym in open_pos:
                continue
            price = df.at[day, "Open"]
            fill = price * (1 + cfg.SLIPPAGE)
            qty = int(cfg.POSITION // (fill * (1 + cfg.COST)))
            cost = qty * fill * (1 + cfg.COST)
            if qty < 1 or cost > cash:
                continue
            risk = cfg.STOP_ATR * s["atr"]
            cash -= cost
            open_pos[sym] = {"date": day, "entry": price, "qty": qty, "cost": cost,
                             "stop": price - risk, "target": price + cfg.TARGET_R * risk,
                             "held": 0, "last": price, "setup": s["setup"]}
        # 2. Exits (if stop and target both hit in one day, assume stop first)
        for sym in list(open_pos):
            df, p = stocks[sym], open_pos[sym]
            if day not in df.index:
                if day > df.index[-1]:  # stopped trading: exit at last known price
                    close_position(sym, day, p["last"], "no data")
                continue
            bar = df.loc[day]
            p["held"] += 1
            p["last"] = bar["Close"]
            if bar["Low"] <= p["stop"]:
                close_position(sym, day, min(bar["Open"], p["stop"]), "stop")
            elif bar["High"] >= p["target"]:
                close_position(sym, day, max(bar["Open"], p["target"]), "target")
            elif p["held"] >= cfg.MAX_HOLD_DAYS:
                close_position(sym, day, bar["Close"], "time")
        # 3. Mark to market
        value = cash + sum(p["qty"] * p["last"] for p in open_pos.values())
        curve.append((day, value, len(open_pos)))
        # 4. Pick tomorrow's buys, best score first
        pending = []
        if not cfg.MARKET_FILTER or market_ok.loc[day]:
            picks = [(s, t.loc[day]) for s, t in sig.items()
                     if s not in open_pos and day in t.index and t.at[day, "signal"]]
            picks.sort(key=lambda x: x[1]["score"], reverse=True)
            pending = picks[:max(0, int(cfg.CAPITAL // cfg.POSITION) - len(open_pos))]

    cols = ["symbol", "setup", "entry_date", "exit_date", "entry", "exit", "qty", "pnl", "reason"]
    equity = pd.DataFrame(curve, columns=["date", "value", "positions"]).set_index("date")
    return equity, pd.DataFrame(trades, columns=cols), open_pos


def report(equity, trades, open_pos, nifty, out="results"):
    Path(out).mkdir(exist_ok=True)
    v = equity["value"]
    years = (v.index[-1] - v.index[0]).days / 365.25
    bench = nifty.loc[v.index] / nifty.loc[v.index[0]] * cfg.CAPITAL
    wins, losses = trades[trades.pnl > 0], trades[trades.pnl <= 0]
    lines = [
        f"Period: {v.index[0]:%d %b %Y} to {v.index[-1]:%d %b %Y}",
        f"Final value: Rs {v.iloc[-1]:,.0f}",
        f"CAGR: {((v.iloc[-1] / cfg.CAPITAL) ** (1 / years) - 1):.1%}",
        f"Nifty CAGR (price only): {((bench.iloc[-1] / cfg.CAPITAL) ** (1 / years) - 1):.1%}",
        f"Max drawdown: {(v / v.cummax().clip(lower=cfg.CAPITAL) - 1).min():.1%}",
        f"Closed trades: {len(trades)} (still open: {len(open_pos)})",
        f"Win rate: {len(wins) / max(len(trades), 1):.1%}",
        f"Profit factor: {wins.pnl.sum() / abs(losses.pnl.sum()) if losses.pnl.sum() else float('nan'):.2f}",
        f"Average positions held: {equity.positions.mean():.1f}",
    ]
    text = "\n".join(lines)
    print(text)
    Path(out, "summary.txt").write_text(text + "\n")
    trades.to_csv(Path(out, "trades.csv"), index=False)
    equity.to_csv(Path(out, "equity.csv"))
    plt.figure(figsize=(10, 5))
    plt.plot(v / 1e7, label="Strategy")
    plt.plot(bench / 1e7, label="Nifty 50")
    plt.ylabel("Rs crore")
    plt.legend()
    plt.savefig(Path(out, "equity.png"), dpi=120)
    plt.close()


if __name__ == "__main__":
    from data import load
    stocks, nifty = load()
    report(*run(stocks, nifty), nifty)
