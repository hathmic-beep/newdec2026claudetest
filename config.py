UNIVERSE_FILE = "universe.csv"  # your list, with a Symbol column
CAPITAL = 30_000_000        # Rs 3 crore
POSITION = 1_000_000        # Rs 10 lakh per stock (max 30 open)
YEARS = 3
MIN_TURNOVER = 10e7         # Rs 10 crore average daily traded value
MIN_SCORE = 60              # out of 100
STOP_ATR = 1.5
TARGET_R = 2.0              # target = 2 x risk
MAX_HOLD_DAYS = 30          # trading days
COST = 0.0015               # charges per side
SLIPPAGE = 0.001            # per side
MARKET_FILTER = True        # no new buys when Nifty < 50-day average
