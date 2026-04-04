import asyncio
import os
import logging
from typing import Optional, Dict
from dotenv import load_dotenv
from alpaca.data.live import CryptoDataStream


# This is for logging the market data streaming transactions
logger = logging.getLogger("Streamer")

# This handle the market data steam and important components like quate handling and price band
class MarketDataStreamer:
    def __init__(self, api_key: Optional[str] = None, secret_key: Optional[str] = None) -> None:
        load_dotenv()
        self.api_key = api_key or os.getenv("APCA_API_KEY_ID")
        self.secret_key = secret_key or os.getenv("APCA_API_SECRET_KEY")
        self.current_mid_price, self._temp_prices = None, []
        if not self.api_key or not self.secret_key:
            logger.error("Missing APCA API credentials; stream will not start.")
            self.stream = None
            return
        try:
            self.stream = CryptoDataStream(api_key=self.api_key, secret_key=self.secret_key)
            logger.info("Crypto Streamer Connected.")
        except Exception as e:
            logger.error(f"Stream Error: {e}"); self.stream = None

    async def handle_quote(self, data) -> None:
        try:
            bid, ask = getattr(data, 'bid_price', None), getattr(data, 'ask_price', None)
            if bid and ask:
                mid = (bid + ask) / 2.0
                self.current_mid_price = mid
                self._temp_prices.append(mid)
        except Exception as e: logger.error(f"Quote Error: {e}")

    def produce_bar(self) -> Optional[Dict[str, float]]:
        if not self._temp_prices:
            if self.current_mid_price:
                p = self.current_mid_price
                return {"open": p, "high": p, "low": p, "close": p}
            return None
        bar = {"open": self._temp_prices[0], "high": max(self._temp_prices), 
               "low": min(self._temp_prices), "close": self._temp_prices[-1]}
        self._temp_prices = []
        return bar

    async def start_stream(self, symbol: str) -> None:
        if not self.stream:
            logger.error("Cannot start stream: stream client is not initialized.")
            return
        try:
            self.stream.subscribe_quotes(self.handle_quote, symbol)
            await self.stream._run_forever()
        except Exception as e:
            logger.exception(f"Stream runtime error: {e}")

    async def close(self) -> None:
        if self.stream:
            try:
                self.stream.stop()
            except Exception as e:
                logger.warning(f"Error while stopping stream: {e}")