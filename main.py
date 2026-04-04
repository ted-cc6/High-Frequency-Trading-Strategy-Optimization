import asyncio
import os
import logging
import pandas as pd
from dotenv import load_dotenv
from alpaca.trading.client import TradingClient
from market_data_streamer import MarketDataStreamer
from execution_engine import ExecutionEngine

# Set logging info and get things ready
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("Main")

# Initiate the connection, produce a streaming loop and implement the funtions in the execution engines and market data streamer files

async def main():
    load_dotenv()
    api_key = os.getenv("APCA_API_KEY_ID")
    secret_key = os.getenv("APCA_API_SECRET_KEY")
    symbol = os.getenv("TRADE_SYMBOL", "BTC/USD")

    if not api_key or not secret_key:
        raise ValueError("Missing APCA_API_KEY_ID/APCA_API_SECRET_KEY in environment.")
    
    trading_client = TradingClient(api_key, secret_key, paper=True)
    streamer = MarketDataStreamer(api_key=api_key, secret_key=secret_key)
    engine = ExecutionEngine(trading_client, symbol, api_key, secret_key)
    
    engine.seed_history()
    logger.info(f"Bot started | Symbol: {symbol} | Interval: 60s")

    async def bot_loop():
        while True:
            await asyncio.sleep(60) 
            bar = streamer.produce_bar()
            if bar:
                engine.history = pd.concat([engine.history, pd.DataFrame([bar])], ignore_index=True).iloc[-100:]
                try:
                    await engine.execute_trade()
                except Exception as e:
                    logger.exception(f"Trade loop error: {e}")
            else:
                logger.info("Pulse | Action: NONE | Reason: No quote data collected for this interval")

    try:
        await asyncio.gather(streamer.start_stream(symbol), bot_loop())
    except KeyboardInterrupt: pass
    finally: await streamer.close()

if __name__ == "__main__": asyncio.run(main())