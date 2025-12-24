import pandas as pd
from backtesting import Strategy
import json

with open("data/nifty.json", "r") as f:
    raw = json.load(f)

df = pd.DataFrame(raw["data"])

# Optional but recommended
df["time"] = pd.to_datetime(df["time"])
df.rename(columns={"time": "date"}, inplace=True)

# Statergy 
# if df.iloc[i-2]["low"] > df.iloc[i-1]["open"] then sell at open of the day i
# if df.iloc[i-2]["high"] < df.iloc[i-1]["open"] then buy at open of the day i
# book profit or loss at i+3 open
# only one trade at a time
