import sys
import time
import timeit
import tracemalloc
import cProfile
import pstats
import random
import matplotlib.pyplot as plt
from datetime import datetime
from typing import List

# --- Local Imports ---
# We wrap these in try-except blocks to provide helpful errors if files are missing
try:
    from data_loader import new_df, MarketDataPoint
except ImportError:
    print("Error: Could not import from 'data_loader.py'. Ensure the file exists and CSV is present.")
    sys.exit(1)

try:
    # Assuming the strategies are defined in strategies.py (or models.py)
    # Adjust imports based on where you saved the final refactored code
    from strategies import (
        NaiveMovingAverageStrategy, 
        WindowedMovingAverageStrategy,
        OptimizedGlobalAverageStrategy, # The O(1) refactored version
        OptimizedWindowedStrategy       # The O(1) deque version
    )
except ImportError:
    print("Warning: Could not import specific strategies. Make sure strategies.py is updated.")
    # Fallback/Placeholder definitions if needed for testing main.py without strategies.py
    pass

# ==========================================
# 1. DATA INGESTION (Task 1)
# ==========================================
def step_1_ingest_real_data():
    print(f"\n{'='*40}\nSTEP 1: DATA INGESTION (Real CSV)\n{'='*40}")
    
    # Convert the pandas DataFrame (loaded in data_loader.py) to a list of Objects
    # This simulates the "ingestion" phase where raw data becomes domain objects.
    real_data_objects = [
        MarketDataPoint(
            timestamp=row.timestamp,
            symbol=row.symbol,
            price=row.price
        )
        for row in new_df.itertuples(index=False)
    ]
    
    print(f"Successfully ingested {len(real_data_objects)} ticks from GLD_US_archive_EN.csv")
    print(f"Sample Data (First 3): {real_data_objects[:3]}")
    return real_data_objects

# ==========================================
# 2. STRATEGY EXECUTION (Task 2 & 5)
# ==========================================
def step_2_run_strategies_on_real_data(data: List[MarketDataPoint]):
    print(f"\n{'='*40}\nSTEP 2: STRATEGY EXECUTION (Functional Test)\n{'='*40}")
    
    # Instantiate strategies
    strategies = [
        ("Naive (History List)", NaiveMovingAverageStrategy()),
        ("Windowed (Size=50)", WindowedMovingAverageStrategy(window_size=50)),
        ("Optimized Global (O(1))", OptimizedGlobalAverageStrategy()),
        ("Optimized Windowed (Deque)", OptimizedWindowedStrategy(window_size=50))
    ]
    
    # Run a quick functional test on the first 100 ticks of real data
    subset = data[:100]
    print(f"Running strategies on first {len(subset)} ticks of real data...\n")
    
    for name, strategy in strategies:
        signals_generated = 0
        start_t = time.perf_counter()
        
        for tick in subset:
            sigs = strategy.generate_signals(tick)
            if sigs: signals_generated += 1
            
        end_t = time.perf_counter()
        print(f"Strategy: {name:<25} | Signals: {signals_generated} | Time: {(end_t-start_t)*1000:.4f}ms")

# ==========================================
# 3. PROFILING & BENCHMARKING (Task 4)
# ==========================================
def generate_synthetic_data(n_ticks):
    """Generates clean data for scalability testing (1k, 10k, 100k)."""
    data = []
    base_time = datetime.now()
    for _ in range(n_ticks):
        price = 100.0 + (random.random() - 0.5) * 10
        data.append(MarketDataPoint(timestamp=base_time, symbol="GLD", price=price))
    return data

def step_3_profiling_and_benchmarking():
    print(f"\n{'='*40}\nSTEP 3: PROFILING & BENCHMARKING (Scalability)\n{'='*40}")
    
    tick_counts = [1000, 10000, 25000, 50000, 75000, 100000] # Input sizes
    results = {
        "naive_time": [], "naive_mem": [],
        "window_time": [], "window_mem": []
    }
    
    print(f"Benchmarking Input Sizes: {tick_counts}")
    
    for n in tick_counts:
        print(f"Running for N = {n}...", end=" ", flush=True)
        data = generate_synthetic_data(n)
        
        # --- BENCHMARK NAIVE ---
        naive = NaiveMovingAverageStrategy()
        tracemalloc.start()
        start_t = timeit.default_timer()
        
        # cProfile usage for the largest run to show bottleneck
        if n == 100000:
            pr = cProfile.Profile()
            pr.enable()
            
        for tick in data:
            naive.generate_signals(tick)
            
        if n == 100000:
            pr.disable()
            print("\n\n>>> cProfile Analysis (Naive 100k):")
            ps = pstats.Stats(pr).sort_stats('tottime')
            ps.print_stats(3) # Top 3 slowest functions
            
        end_t = timeit.default_timer()
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        results["naive_time"].append(end_t - start_t)
        results["naive_mem"].append(peak / 1024) # KB

        # --- BENCHMARK WINDOWED (OPTIMIZED) ---
        windowed = OptimizedWindowedStrategy(window_size=50)
        tracemalloc.start()
        start_t = timeit.default_timer()
        for tick in data:
            windowed.generate_signals(tick)
        end_t = timeit.default_timer()
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        results["window_time"].append(end_t - start_t)
        results["window_mem"].append(peak / 1024) # KB
        print("Done.")

    return tick_counts, results

# ==========================================
# 4. VISUALIZATION (Task 6)
# ==========================================
def step_4_visualization(x_axis, metrics):
    print(f"\n{'='*40}\nSTEP 4: VISUALIZATION\n{'='*40}")
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

    # Runtime Plot
    ax1.plot(x_axis, metrics["naive_time"], 'o-', label='Naive (O(N^2))', color='red')
    ax1.plot(x_axis, metrics["window_time"], 's-', label='Windowed (O(N))', color='green')
    ax1.set_title('Runtime vs Input Size')
    ax1.set_xlabel('Number of Ticks')
    ax1.set_ylabel('Time (seconds)')
    ax1.legend()
    ax1.grid(True)

    # Memory Plot
    ax2.plot(x_axis, metrics["naive_mem"], 'o-', label='Naive (O(N))', color='red')
    ax2.plot(x_axis, metrics["window_mem"], 's-', label='Windowed (O(1))', color='green')
    ax2.set_title('Peak Memory Usage vs Input Size')
    ax2.set_xlabel('Number of Ticks')
    ax2.set_ylabel('Memory (KB)')
    ax2.legend()
    ax2.grid(True)

    plt.tight_layout()
    output_file = 'final_assignment_report.png'
    print("Assignment execution complete.")
    plt.show()

# ==========================================
# MAIN DRIVER
# ==========================================
if __name__ == "__main__":
    # 1. Ingest
    real_data = step_1_ingest_real_data()
    
    # 2. Execute (Functional Test)
    step_2_run_strategies_on_real_data(real_data)
    
    # 3. Profile
    ticks, benchmark_results = step_3_profiling_and_benchmarking()
    
    # 4. Report
    step_4_visualization(ticks, benchmark_results)