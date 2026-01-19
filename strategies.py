from collections import deque
from typing import List
import sys
from models import MarketDataPoint, NaiveMovingAverageStrategy, WindowedMovingAverageStrategy, get_size, data_objects
from data_loader import new_df
import time
from models import Strategy

# Annotate each strategy with theoretical time and space complexity.
# Include comments in code explaining why each operation has its complexity.
class NaiveMovingAverageStrategy(Strategy):
    """
    Naive Moving Average Strategy - Stores full history
    
    Time Complexity: O(n) per tick, where n is the number of ticks processed so far
    Space Complexity: O(n) - stores all historical prices
    
    WHY O(n) time: Each generate_signals() call sums the entire history list
    to calculate the average, which requires iterating through all n elements.
    
    WHY O(n) space: The history list grows with every new tick, storing all
    prices indefinitely. After processing m ticks, memory usage = m * price_size.
    """
    def __init__(self):
        # O(1) space initially - creates an empty list
        # This list will grow to O(n) as data is added
        self.history: List[float] = []

    def generate_signals(self, tick: MarketDataPoint) -> List[str]:
        # O(1) time - List append operation is amortized constant time
        # O(1) space per call - adds one float to the list
        # Overall space grows: after n calls, space = O(n)
        self.history.append(tick.price)
        
        # O(n) time - sum() must iterate through ALL n elements in history
        # This is the bottleneck: as history grows, this operation gets slower
        # For 1st tick: iterates 1 element, 100th tick: iterates 100 elements
        total_price = sum(self.history)
        
        # O(1) time - Simple division operation, constant regardless of history size
        # O(1) time - len() for lists is O(1) because Python caches the length
        average_price = total_price / len(self.history)

        # O(1) time - All comparison and return operations are constant time
        if tick.price < average_price:
            return ["BUY"]
        elif tick.price > average_price:
            return ["SELL"]
        return []
        
        # TOTAL PER CALL: O(1) + O(n) + O(1) + O(1) = O(n) time complexity
        # The sum() operation dominates, making the entire method O(n)

class WindowedMovingAverageStrategy(Strategy):
    """
    Windowed Moving Average Strategy - Maintains fixed-size sliding window
    
    Time Complexity: O(1) per tick - constant time operations
    Space Complexity: O(k) where k is window_size (default 50)
    
    WHY O(1) time: Uses a running sum that's updated with one addition and
    one subtraction per tick, regardless of how many ticks have been processed.
    
    WHY O(k) space: The deque maintains exactly k elements at all times.
    When full, adding a new element automatically removes the oldest,
    keeping memory usage constant.
    """
    def __init__(self, window_size: int):
        # O(1) time - Simple variable assignments
        self.window_size = window_size
        
        # O(1) space initially - creates empty deque
        # Maximum space: O(k) where k = window_size
        # Deque will never exceed window_size elements
        self.window = deque()
        
        # O(1) space - Single float variable to track running sum
        # KEY OPTIMIZATION: Avoids recalculating sum each time (which would be O(n))
        self.current_sum = 0.0

    def generate_signals(self, tick: MarketDataPoint) -> List[str]:
        # O(1) time - deque.append() is constant time (adds to right end)
        # O(1) space per call - adds one element, but total stays at O(k)
        self.window.append(tick.price)
        
        # O(1) time - Simple addition operation, independent of window size
        # This maintains our running sum without iterating through the window
        self.current_sum += tick.price
        
        # O(1) time - len() on deque is O(1) in Python (cached length)
        # This check happens every call but is constant time
        if len(self.window) > self.window_size:
            # O(1) time - deque.popleft() removes from left end in constant time
            # This is WHY we use deque instead of list (list.pop(0) would be O(n))
            removed_price = self.window.popleft()
            
            # O(1) time - Simple subtraction to maintain running sum
            # We remove the old price that just left the window
            self.current_sum -= removed_price
            
        # O(1) time - Division operation, constant regardless of window size
        # Using pre-calculated sum instead of sum(self.window) which would be O(k)
        average_price = self.current_sum / len(self.window)
        
        # O(1) time - All comparison and return operations are constant time
        if tick.price < average_price:
            return ["BUY"]
        elif tick.price > average_price:
            return ["SELL"]
        return []
        
        # TOTAL PER CALL: O(1) + O(1) + O(1) + O(1) + O(1) = O(1) time complexity
        # No operation depends on window size or total data processed!
        
        # SPACE ANALYSIS:
        # - self.window maxes out at k elements = O(k)
        # - self.current_sum is 1 float = O(1)
        # - Total space = O(k) regardless of how many ticks processed
        # After 1 million ticks, still only stores 50 prices!

# Compare memory usage of full-history vs. windowed approaches.
if __name__ == "__main__":
    print(f"\n--- Running Strategy Simulation with {len(data_objects)} items ---")
    
    # 1. Measure Time for Naive Strategy
    naive_strat = NaiveMovingAverageStrategy()
    start_time_naive = time.time()
    
    for tick in data_objects:
        naive_strat.generate_signals(tick)
        
    end_time_naive = time.time()
    naive_duration = end_time_naive - start_time_naive

    # 2. Measure Time for Windowed Strategy
    window_strat = WindowedMovingAverageStrategy(window_size=50)
    start_time_window = time.time()
    
    for tick in data_objects:
        window_strat.generate_signals(tick)
        
    end_time_window = time.time()
    window_duration = end_time_window - start_time_window

    # For Naive Strategy Complexity, every time a new data point arrives, the strategy calculates the average by summing the entire history of prices from scratch.
    # This results in a time complexity of O(n) for each tick, where n is the number of data points processed so far. Therefore, as more data points are processed, the time taken to compute the average increases linearly, and more space needed to store the results.
    # In contrast, the Windowed Strategy maintains a fixed-size window of the most recent prices. This allows it to update the average in constant time O(1) for each new tick by adding the new price and removing the oldest price from the sum.
    # This results in a significant performance improvement, especially as the number of data points increases, while using a fixed amount of memory for the window.
    # --- Time Comparison ---
    
    print(f"\nTime Performance:")
    print(f"Naive Strategy:   {naive_duration:.6f} seconds")
    print(f"Window Strategy:  {window_duration:.6f} seconds")
    if window_duration > 0:
        speedup = naive_duration / window_duration
        print(f"Speedup Factor:   The Windowed approach is {speedup:.1f}x faster.")

    # --- Memory Comparison ---
    
    naive_mem = get_size(naive_strat.history)
    window_mem = get_size(window_strat.window)

    print(f"\nMemory Usage:")
    print(f"Naive Strategy:   {naive_mem} bytes")
    print(f"Window Strategy:  {window_mem} bytes")
    
    if window_mem > 0:
        savings = naive_mem / window_mem
        print(f"Efficiency Factor: The Naive approach uses {savings:.1f}x more memory.")



# ----------------------------------------------------------------------------------------------------------
# Task 5: Optimization Challenges
import random
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from abc import ABC, abstractmethod
from typing import List, Iterator
from data_loader import MarketDataPoint
from models import Strategy

class OptimizedGlobalAverageStrategy(Strategy):
    """
    Calculates the average of ALL historical prices efficiently.
    
    Refactoring Details:
    - Removed `self.history` list (Saves O(N) memory).
    - Removed `sum()` calculation (Saves O(N) time per tick).
    - Uses `self.total_sum` and `self.count` for O(1) complexity.
    """
    def __init__(self):
        self.count = 0
        self.total_sum = 0.0

    def generate_signals(self, tick: MarketDataPoint) -> List[str]:
        self.count += 1
        self.total_sum += tick.price
        
        average_price = self.total_sum / self.count
        
        if tick.price < average_price:
            return ["BUY"]
        elif tick.price > average_price:
            return ["SELL"]
        return []


class OptimizedWindowedStrategy(Strategy):
    """
    Calculates the average of the last N prices efficiently.
    
    Refactoring Details:
    - Uses `collections.deque` with `maxlen`.
    - `deque.append` and `deque.popleft` are O(1) operations.
    - Maintains a running window sum to avoid re-summing the window loop.
    """
    def __init__(self, window_size: int):
        self.window_size = window_size
        self.window = deque(maxlen=window_size)
        self.current_sum = 0.0

    def generate_signals(self, tick: MarketDataPoint) -> List[str]:
        if len(self.window) == self.window_size:
            self.current_sum -= self.window[0] 
            
        self.window.append(tick.price)
        self.current_sum += tick.price
        
        avg = self.current_sum / len(self.window)
        
        if tick.price < avg: return ["BUY"]
        elif tick.price > avg: return ["SELL"]
        return []

def market_data_stream(n_ticks: int) -> Iterator[MarketDataPoint]:
    """
    Yields MarketDataPoints one by one.
    This prevents loading the entire dataset into RAM at once.
    """
    base_time = datetime.now()
    for _ in range(n_ticks):
        price = 100.0 + (random.random() - 0.5) * 10
        yield MarketDataPoint(timestamp=base_time, symbol="GLD", price=price)

if __name__ == "__main__":
    print("--- Optimized Global Strategy (Running Sum) ---")
    strategy_global = OptimizedGlobalAverageStrategy()
    
    for i, tick in enumerate(market_data_stream(5)):
        signals = strategy_global.generate_signals(tick)
        print(f"Tick {i+1}: Price={tick.price:.2f}, GlobalAvg={strategy_global.total_sum/strategy_global.count:.2f}, Signals={signals}")

    print("\n--- Optimized Windowed Strategy (Deque) ---")
    strategy_window = OptimizedWindowedStrategy(window_size=3)
    
    for i, tick in enumerate(market_data_stream(5)):
        signals = strategy_window.generate_signals(tick)
        win_vals = [round(x, 2) for x in strategy_window.window]
        print(f"Tick {i+1}: Price={tick.price:.2f}, Window={win_vals}, Signals={signals}")