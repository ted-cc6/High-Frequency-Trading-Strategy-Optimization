import time
import sys
import random
import tracemalloc
import cProfile
import pstats
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from abc import ABC, abstractmethod
from typing import List

# Compile everything together, because the terminal on my VS Code kept crushed when I try to import from previous files.
# Nothing new here, just combining all the class together in this file.
@dataclass(frozen=True)
class MarketDataPoint:
    timestamp: datetime
    symbol: str
    price: float

class Strategy(ABC):
    @abstractmethod
    def generate_signals(self, tick: MarketDataPoint) -> List[str]:
        pass

class NaiveMovingAverageStrategy(Strategy):
    def __init__(self):
        self.history: List[float] = []

    def generate_signals(self, tick: MarketDataPoint) -> List[str]:
        self.history.append(tick.price)
        # Bottleneck: sum() iterates over the entire history every time
        total_price = sum(self.history) 
        average_price = total_price / len(self.history)
        if tick.price < average_price: return ["BUY"]
        elif tick.price > average_price: return ["SELL"]
        return []

class WindowedMovingAverageStrategy(Strategy):
    def __init__(self, window_size: int):
        self.window_size = window_size
        self.window = deque()
        self.current_sum = 0.0

    def generate_signals(self, tick: MarketDataPoint) -> List[str]:
        self.window.append(tick.price)
        self.current_sum += tick.price
        if len(self.window) > self.window_size:
            removed = self.window.popleft()
            self.current_sum -= removed
        
        avg = self.current_sum / len(self.window)
        if tick.price < avg: return ["BUY"]
        elif tick.price > avg: return ["SELL"]
        return []

# Using sythetic data because the market data I found only has 5500 rows. I cannot get a larger one if I don't put my credit card out and get a "Pro" plan.
def generate_data(n_ticks):
    """Generates a list of random MarketDataPoints."""
    data = []
    base_time = datetime.now()
    for i in range(n_ticks):
        price = 100.0 + (random.random() - 0.5) * 10  # Random price 95-105
        data.append(MarketDataPoint(timestamp=base_time, symbol="GLD", price=price))
    return data

# This function runs the benchmark for both strategies
def run_benchmark(n_ticks):
    print(f"\n{'='*20} BENCHMARK: {n_ticks:,} TICKS {'='*20}")
    data = generate_data(n_ticks)
    
    # Profile Naive
    naive = NaiveMovingAverageStrategy()
    tracemalloc.start()
    start_time = time.time()
    
    # Using cProfile purely to count function calls for the largest set
    if n_ticks == 100000:
        pr = cProfile.Profile()
        pr.enable()
        
    for tick in data:
        naive.generate_signals(tick)
        
    if n_ticks == 100000:
        pr.disable()
        # Save or print stats
        print("\n--- cProfile Stats (Naive) ---")
        ps = pstats.Stats(pr).sort_stats('tottime')
        ps.print_stats(3) # Print top 3 time-consuming functions

    end_time = time.time()
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    naive_time = end_time - start_time
    naive_peak_mem = peak / 1024
    
    print(f"Naive Strategy:")
    print(f"  Runtime: {naive_time:.4f} seconds")
    print(f"  Peak Memory: {naive_peak_mem:.2f} KB")

    # Profile Windowed
    windowed = WindowedMovingAverageStrategy(window_size=50)
    tracemalloc.start()
    start_time = time.time()
    
    for tick in data:
        windowed.generate_signals(tick)
        
    end_time = time.time()
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    win_time = end_time - start_time
    win_peak_mem = peak / 1024
    
    print(f"Windowed Strategy:")
    print(f"  Runtime: {win_time:.4f} seconds")
    print(f"  Peak Memory: {win_peak_mem:.2f} KB")
    
    if win_time > 0:
        print(f"\nHow much faster for window strategy: {naive_time / win_time:.1f}x")

# Execution
if __name__ == "__main__":
    run_benchmark(1000)
    run_benchmark(10000)
    run_benchmark(100000)