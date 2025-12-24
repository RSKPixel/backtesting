import pandas as pd
from backtesting import Strategy
import json
import numpy as np


with open("data/nifty.json", "r") as f:
    raw = json.load(f)

df = pd.DataFrame(raw["data"])

# Optional but recommended
df["time"] = pd.to_datetime(df["time"])
df.rename(columns={"time": "Datetime", "open": "Open",
          "high": "High", "low": "Low", "close": "Close"}, inplace=True)
df.sort_values("Datetime", inplace=True)
df = df[["Datetime", "Open", "High", "Low", "Close"]]

print(df.head())

# Statergy
# if df.iloc[i-2]["low"] > df.iloc[i-1]["open"] then sell at open(if open is < df.iloc[i-1]["low"]) of the day i
# if df.iloc[i-2]["high"] < df.iloc[i-1]["open"] then buy at open(if open is > df.iloc[i-1]["high"]) of the day i
# book profit or loss at i+3 open
# sl is 1%
# only one trade at a time


def SMA_full(arr, period):
    out = np.full(len(arr), np.nan)
    if len(arr) >= period:
        out[period-1:] = np.convolve(
            arr, np.ones(period)/period, mode="valid"
        )
    return out


class GapStrategy(Strategy):
    sl_pct = 0.01
    hold_bars = 3
    sma_period = 50
    min_gap_pct = 0.001   # 0.10%

    def init(self):
        self.entry_bar = None
        self.entry_price = None
        self.sma = self.I(SMA_full, self.data.Close, self.sma_period)

    def next(self):
        i = len(self.data) - 1
        if i < max(2, self.sma_period):
            return

        o = self.data.Open
        h = self.data.High
        l = self.data.Low
        c = self.data.Close

        trend_up = c[i-1] > self.sma[i-1]
        trend_down = c[i-1] < self.sma[i-1]

        # =====================
        # ENTRY
        # =====================
        if not self.position:

            # -------- SELL --------
            sell_gap_ok = (
                o[i] <= l[i-1]
                and (l[i-1] - o[i]) / l[i-1] >= self.min_gap_pct
            )

            if (
                trend_down
                and l[i-2] > o[i-1]
                and sell_gap_ok
            ):
                self.sell()
                self.entry_bar = i
                self.entry_price = l[i-1]

            # -------- BUY --------
            buy_gap_ok = (
                o[i] >= h[i-1]
                and (o[i] - h[i-1]) / h[i-1] >= self.min_gap_pct
            )

            if (
                trend_up
                and h[i-2] < o[i-1]
                and buy_gap_ok
            ):
                self.buy()
                self.entry_bar = i
                self.entry_price = h[i-1]

        # =====================
        # EXIT
        # =====================
        if self.position and self.entry_bar is not None:

            # Stop-loss
            if self.position.is_long:
                if l[i] <= self.entry_price * (1 - self.sl_pct):
                    self.position.close()
                    self.entry_bar = None
                    return

            if self.position.is_short:
                if h[i] >= self.entry_price * (1 + self.sl_pct):
                    self.position.close()
                    self.entry_bar = None
                    return

            # Time exit at d+3 open
            if i - self.entry_bar >= self.hold_bars:
                self.position.close()
                self.entry_bar = None


if __name__ == "__main__":
    from backtesting import Backtest

    bt = Backtest(df, GapStrategy, cash=100000, commission=0.002)
    stats = bt.run()
    print(stats)
    bt.plot()
