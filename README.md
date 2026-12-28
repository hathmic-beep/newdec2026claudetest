# NSE swing backtest

3-year backtest of a rule-based "analyst" swing strategy on your own stock list.
Capital Rs 3 crore, Rs 10 lakh per stock, at most 30 positions.

## Run
    pip install -r requirements.txt
    pytest -q
    python backtest.py   # results/ gets summary.txt, trades.csv, equity.csv, equity.png
    python scan.py       # today's picks

On GitHub: Actions > backtest > Run workflow, then download the `results` artifact.

Before running, save your stock list as `universe.csv` (column `Symbol`) in this folder.

## Rules
- Filters: liquid, close > 50DMA > 200DMA, beating Nifty over 3 months
- Setups: volume breakout, or pullback to the 20-day EMA
- Score: relative strength 40, volume 25, long-term trend 20, not over-extended 15
- Entry next day's open; stop 1.5 ATR; target 2R; exit after 30 trading days
- Settings are in `config.py`

## Limitations
- Use a list dated at or before the backtest start. Stocks missing from Yahoo (delisted, renamed)
  are skipped and listed in `results/missing.txt`, which can flatter returns.
- Technical rules only; no fundamentals or news.
- Costs are estimates; taxes and dividends on Nifty are not modelled. Idle cash earns nothing.
- Yahoo data can have gaps or errors.
- For personal research, not investment advice.
