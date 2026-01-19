# High-Frequency Trading Strategy Optimization

This repository contains the solution for the **Algorithmic Trading Optimization** assignment. It analyzes, benchmarks, and optimizes a moving average crossover strategy, demonstrating the critical impact of algorithmic complexity on high-frequency market data processing.

---

## Project Structure & Task Mapping

Below is the breakdown of the files in this repository and the specific assignment tasks they address:

### 1. `main.py` (The Driver)
**Role:** The central entry point that orchestrates the entire workflow.
* **Task 1 (Ingestion):** Calls the data loader to read `GLD_US_archive_EN.csv` and convert it into domain objects.
* **Task 4 (Profiling):** Runs the scalability benchmarks for 1k, 10k, and 100k ticks using `timeit` and `memory_profiler` logic.
* **Task 6 (Reporting Support):** Uses `matplotlib` to generate the performance comparison plots (Runtime vs. Input Size).

### 2. `strategies.py` (The Logic)
**Role:** Contains the core trading algorithms and their optimized versions.
* **Task 2 (Implementations):** Defines the `Strategy` abstract base class, `NaiveMovingAverageStrategy`, and `WindowedMovingAverageStrategy`.
* **Task 3 (Annotations):** Includes detailed Big-O comments explaining the time/space complexity of each method. I must admit that my dataset only has 5500 record, to test different strategies with more data, I have to generate a simulated dataset for this step.
* **Task 5 (Optimization):** Implements the `OptimizedWindowedStrategy` using `collections.deque` for $O(1)$ sliding window operations.

### 3. `models.py` & `data_loader.py` (The Data)
**Role:** Defines the data structures and parsing logic.
* **Task 1 (Data Structure):** Defines the immutable `MarketDataPoint` dataclass.
* **Task 1 (Ingestion):** Handles CSV parsing and data cleaning to ensure robust input for the strategies.

### 4. `tests.ipynb.` (The Validation)
**Role:** Automated testing suite for correctness and performance constraints.
* **Unit Tests:** Verifies mathematical accuracy of Buy/Sell signals on controlled datasets.
* **Task 5 (Constraints):** Automated performance assertions to ensure the optimized strategy runs in **<1.0s** and uses **<100MB RAM** for 100,000 ticks.

### 5. `complexity_report.md` (The Analysis)
**Role:** The final written report.
* **Task 6 (Reporting):** A comprehensive summary including executive takeaways, Big-O theoretical analysis, empirical results, and performance graphs.