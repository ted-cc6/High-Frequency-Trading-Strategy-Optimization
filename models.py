import pandas as pd
from dataclasses import dataclass
from datetime import datetime
import sys
from data_loader import new_df
from abc import ABC, abstractmethod
from collections import deque
from typing import List

# MarketDataPoint
@dataclass(frozen=True)
class MarketDataPoint:
    timestamp: datetime
    symbol: str
    price: float

data_objects = [
    MarketDataPoint(
        timestamp=row.timestamp,
        symbol=row.symbol,
        price=row.price
    )
    for row in new_df.itertuples(index=False)
]

print(data_objects)
len(data_objects)

def get_size(obj, seen=None):
    size = sys.getsizeof(obj)
    if seen is None: seen = set()
    obj_id = id(obj)
    if obj_id in seen: return 0
    seen.add(obj_id)
    if isinstance(obj, dict):
        size += sum([get_size(v, seen) for v in obj.values()])
        size += sum([get_size(k, seen) for k in obj.keys()])
    elif hasattr(obj, '__dict__'):
        size += get_size(obj.__dict__, seen)
    elif hasattr(obj, '__iter__') and not isinstance(obj, (str, bytes, bytearray)):
        size += sum([get_size(i, seen) for i in obj])
    return size

df_size = sys.getsizeof(new_df)
list_size = get_size(data_objects)

print(f"\nMemory Usage:")
print(f"Pandas DataFrame: {df_size / 1024:.2f} KB")
print(f"List of Objects:  {list_size / 1024:.2f} KB")
print(f"Overhead Factor:  {list_size / df_size:.1f}x larger")

# Strategy base class
class Strategy(ABC):
    @abstractmethod
    def generate_signals(self, tick: MarketDataPoint) -> List[str]:
        pass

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

