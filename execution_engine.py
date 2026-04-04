import pandas as pd
import logging
import asyncio
from datetime import datetime, timedelta, timezone
from alpaca.trading.client import TradingClient
from alpaca.data.historical.crypto import CryptoHistoricalDataClient
from alpaca.data.requests import CryptoBarsRequest
from alpaca.data.timeframe import TimeFrame
from alpaca.trading.requests import MarketOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce

logger = logging.getLogger("execution_engine")

# This is our Strategy Functions (bollinger_bands, donchian_channels and our favourite, RSI)
def bollinger_bands(df):
    df = df.copy()
    df['moving_average'] = df['close'].rolling(window=10).mean()
    df['std_dev'] = df['close'].rolling(window=10).std()
    df['upper_band'] = df['moving_average'] + df['std_dev'] * 2
    df['lower_band'] = df['moving_average'] - df['std_dev'] * 2
    return df

def rsi(df):
    df = df.copy()
    delta = df['close'].diff()
    gain, loss = delta.clip(lower=0), -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, 1e-10)
    df['rsi'] = 100 - (100 / (1 + rs))
    return df

def donchian_channels(df):
    df = df.copy()
    df['upper_channel'] = df['high'].rolling(window=20).max()
    df['lower_channel'] = df['low'].rolling(window=20).min()
    return df

def generate_signal(df):
    if len(df) < 20: return "HOLD"
    prev, curr = df.iloc[-2], df.iloc[-1]
    if (prev['close'] < prev['lower_band'] * 1.002 and curr['close'] > prev['close'] and 
        curr['rsi'] > prev['rsi'] and curr['rsi'] < 70 and curr['close'] > curr['lower_channel']):
        return "BUY"
    elif (prev['close'] > prev['upper_band'] * 0.998 and curr['close'] < prev['close'] and 
          curr['rsi'] < prev['rsi'] and curr['rsi'] > 30 and curr['close'] < curr['upper_channel']): 
        return "SELL"
    return "HOLD"

class ExecutionEngine:
    def __init__(self, trading_client, symbol, api_key, secret_key):
        self.trading_client = trading_client
        self.symbol = symbol
        self.history = pd.DataFrame(columns=['open', 'high', 'low', 'close'])
        self.hist_client = CryptoHistoricalDataClient(api_key, secret_key)
        # SHADOW TRACKER: Remembers position even if API lags
        self.shadow_qty = 0.0

    def _get_position_qty(self) -> float:
        """Fetch open qty with symbol fallbacks because Alpaca may return crypto symbols without '/'."""
        symbol_variants = [self.symbol]
        compact_symbol = self.symbol.replace("/", "")
        if compact_symbol not in symbol_variants:
            symbol_variants.append(compact_symbol)

        for symbol in symbol_variants:
            try:
                pos = self.trading_client.get_open_position(symbol)
                return float(pos.qty)
            except Exception:
                continue

        # Final fallback: scan all open positions for either symbol variant.
        try:
            open_positions = self.trading_client.get_all_positions()
            valid_symbols = set(symbol_variants)
            for pos in open_positions:
                if getattr(pos, "symbol", "") in valid_symbols:
                    return float(pos.qty)
        except Exception as e:
            logger.warning(f"Position scan fallback failed: {e}")

        return 0.0

    def seed_history(self):
        try:
            request_params = CryptoBarsRequest(symbol_or_symbols=[self.symbol], timeframe=TimeFrame.Minute, 
                                               start=datetime.now(timezone.utc) - timedelta(minutes=120))
            bars = self.hist_client.get_crypto_bars(request_params).df
            if not bars.empty:
                self.history = bars.xs(self.symbol)[['open', 'high', 'low', 'close']].tail(100)
                logger.info("History seeded.")
        except Exception as e:
            logger.error(f"Seed error: {e}")

    async def execute_trade(self):
        df = donchian_channels(rsi(bollinger_bands(self.history)))
        signal = generate_signal(df)
        
        # Fresh API Position Check
        try:
            api_qty = self._get_position_qty()
            # Sync shadow with reality if reality has caught up
            self.shadow_qty = api_qty
        except Exception as e:
            api_qty = 0.0
            # If API says 0, we trust our shadow_qty for a few minutes
            logger.warning(f"Position check failed: {e}")
        
        # Logic: Use the higher of the two values to ensure we can always sell
        current_holding = max(api_qty, self.shadow_qty)
        close_price = self.history['close'].iloc[-1]

        if signal == "BUY":
            qty = round((float(self.trading_client.get_account().cash) * 0.05) / close_price, 6)
            if qty > 0.0001: 
                logger.info(f"*** ORDER: BUY {qty} BTC @ ${close_price:.2f} ***")
                self.trading_client.submit_order(MarketOrderRequest(
                    symbol=self.symbol, qty=qty, side=OrderSide.BUY, time_in_force=TimeInForce.GTC
                ))
                self.shadow_qty += qty # Update shadow immediately

        elif signal == "SELL" and current_holding > 0:
            logger.info(f"*** ORDER: SELL {current_holding} BTC @ ${close_price:.2f} ***")
            self.trading_client.submit_order(MarketOrderRequest(
                symbol=self.symbol, qty=current_holding, side=OrderSide.SELL, time_in_force=TimeInForce.GTC
            ))
            self.shadow_qty = 0.0 # Reset shadow immediately
        
        else:
            if signal == "SELL" and current_holding <= 0:
                logger.info(
                    f"Pulse | Signal: SELL | Action: NONE (no BTC to sell) | BTC Held: {current_holding} | "
                    f"Price: ${close_price:.2f}"
                )
            else:
                logger.info(f"Pulse | Signal: {signal} | Action: NONE | BTC Held: {current_holding} | Price: ${close_price:.2f}")