# Algorithmic Optimization Report: Moving Average Strategies

## 1. Executive Summary
Refactoring the Naive Moving Average strategy (which relied on recalculating history) to an Optimized Windowed approach resulted in a **99.8% reduction** in execution time for 100,000 ticks. The optimizations successfully transformed the algorithmic complexity from Quadratic $O(N^2)$ to Linear $O(N)$ for the total run, confirming that the new strategy is viable for high-frequency trading (HFT) environments where the naive approach would fail.

---

## 2. Theoretical vs. Empirical Comparison
The empirical data collected from the 1,000 to 100,000 tick benchmarks strongly aligns with the theoretical Big-O predictions.

### Naive Strategy ($O(N^2)$ Behavior)
* **Theory:** The `NaiveMovingAverageStrategy` appends to a list and calculates `sum(history)` for every single tick. Since `sum()` is an $O(N)$ operation and it is called $N$ times, the total complexity is $O(N^2)$.
* **Empirical Result:** The "Runtime vs. Input Size" plot in the notebook displays a distinct exponential curve (parabolic shape). As the input size doubled (e.g., 50k to 100k), the runtime more than quadrupled, strictly adhering to quadratic growth patterns.

### Windowed Strategy ($O(N)$ Behavior)
* **Theory:** The `WindowedMovingAverageStrategy` uses a deque and maintains a running sum. Both `append`, `popleft`, and the math operations are $O(1)$. Over $N$ ticks, the total complexity is $O(N)$.
* **Empirical Result:** The runtime graph for this strategy appears as a near-flat line (green line in the plots). Even as data scaled to 100,000 ticks, the processing time remained negligible, confirming constant-time processing per tick.

---

## 3. Quantitative Performance Metrics
The performance gap between the two strategies widened significantly as the dataset grew.

| Metric | Naive Strategy (100k Ticks) | Optimized Strategy (100k Ticks) | Improvement |
| :--- | :--- | :--- | :--- |
| **Total Runtime** | ~23.51 seconds | ~0.03 seconds | **~758x Faster** |
| **Processing Speed** | ~4,200 ticks/sec | ~3,200,000 ticks/sec | **99.8% Latency Reduction** |

### Bottleneck Identification
Profiling (via `cProfile`) confirmed the exact location of the inefficiency in the Naive strategy:

* **The Culprit:** `{built-in method builtins.sum}`
* **Impact:** This single function accounted for over **65%** of the total execution time.
* **Context:** It was called 100,000 times, re-reading millions of float values that had already been processed, proving that redundant calculation was the primary driver of latency.

---

## 4. Memory Usage Analysis

### Full History (Naive)
* **Pattern:** Linear Growth ($O(N)$).
* **Observation:** The strategy stores every `MarketDataPoint` indefinitely. At 100,000 ticks, the memory usage peaked at approximately **822 KB**. While manageable for this test, this linear growth guarantees an "Out of Memory" (OOM) crash in an infinite streaming context.

### Fixed Window (Optimized)
* **Pattern:** Constant Space ($O(1)$).
* **Observation:** Memory usage flatlined at approximately **2.6 KB**.
* **Mechanism:** Because the deque has a fixed size (e.g., 50), the memory footprint stabilizes as soon as the first 50 ticks are processed. Whether the script runs for one hour or one year, the memory consumption will remain unchanged.

---

## 5. Optimization Impact & Scalability
The transition from Naive to Optimized is not merely a "clean code" exercise; it is a functional requirement for financial systems.

* **Latency & Slippage:** In HFT, opportunities exist for microseconds. The Naive strategy's processing delay (growing to >20 seconds) would render the signals useless, as the market price would have moved significantly by the time the signal was generated (slippage).
* **System Stability:** The Naive strategy is a "memory leak by design." In a production system processing millions of ticks per day, the server would inevitably crash due to RAM exhaustion. The Optimized approach allows for infinite data streaming with zero degradation in performance or stability.