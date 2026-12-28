from pathlib import Path
import pandas as pd
import yfinance as yf
import config as cfg


def symbols():
    path = Path(cfg.UNIVERSE_FILE)
    if not path.exists():
        raise SystemExit(f"Put your stock list in {path}")
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip().str.lower()
    if "symbol" not in df.columns:
        raise SystemExit("The list needs a column named Symbol (NSE symbols)")
    names = df["symbol"].dropna().astype(str).str.strip().str.upper()
    return names.str.removesuffix(".NS").drop_duplicates().tolist()


def load():
    nifty = yf.download("^NSEI", period="5y", auto_adjust=True,
                        progress=False, multi_level_index=False)["Close"].dropna()
    tickers = [s + ".NS" for s in symbols()]
    raw = yf.download(tickers, period="5y", auto_adjust=True,
                      group_by="ticker", progress=False)
    stocks = {}
    for t in raw.columns.get_level_values(0).unique():
        df = raw[t].dropna()
        if len(df) >= 220:
            stocks[t[:-3]] = df
    missing = [t[:-3] for t in tickers if t[:-3] not in stocks]
    Path("results").mkdir(exist_ok=True)
    Path("results/missing.txt").write_text("\n".join(missing))
    if missing:
        print(f"Skipped {len(missing)} (no or short data), see results/missing.txt")
    if nifty.empty or not stocks:
        raise SystemExit("No price data downloaded. Try again later.")
    print(f"Loaded {len(stocks)} of {len(tickers)} stocks")
    return stocks, nifty
