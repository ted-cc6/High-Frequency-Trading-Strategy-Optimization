import pandas as pd
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class MarketDataPoint:
    timestamp: datetime
    symbol: str
    price: float

df = pd.read_csv('GLD_US_archive_EN.csv')
df['timestamp'] = pd.to_datetime(df['Date'])
df['symbol'] = 'GLD'
df.columns = df.columns.str.strip()
df['price'] = pd.to_numeric(df['GLD Close'], errors='coerce')
new_df = df[['timestamp', 'symbol', 'price']]

print(new_df.head())