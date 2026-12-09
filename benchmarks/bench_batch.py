"""Benchmark individual, sequential, and parallel text cleaning.

This benchmark evaluates FastClean's built-in cleaning pipeline
across progressively larger datasets.

Three processing approaches are compared:

    1. Individual cleaning using repeated clean() calls.
    2. Sequential batch cleaning using clean_batch().
    3. Parallel batch cleaning using clean_batch().

All approaches use the same input dataset and cleaning options.

Benchmark methodology:
    - One untimed warm-up invocation per approach.
    - Five timed invocations by default.
    - Median execution time reported.
    - Dataset generation excluded from timing.
    - Result destruction included in the measured interval.

Reported metrics:
    - Individual processing time.
    - Sequential batch processing time.
    - Parallel batch processing time.
    - Parallel speedup relative to sequential processing.
    - Overall speedup relative to individual processing.
    - Parallel processing throughput in strings per second.

Dataset sizes range from 100 to 1,000,000 strings.

Results depend on hardware, CPU scheduling, available memory,
thread configuration, and system workload.

Run this benchmark using a release build of FastClean.

The original timing methodology is intentionally preserved
to maintain comparability with historical benchmark results.
"""

from statistics import median
from time import perf_counter

import fastclean as fc

# ==========================================
# Shared cleaning configuration
# ==========================================

# Enable seven built-in transformations for every benchmarked
# processing approach.
#
# All remaining filters are disabled by default.
#
# This configuration is also reused by the Cleaner benchmark
# to maintain consistent built-in cleaning workloads.
OPTIONS = {
    "urls": True,
    "emails": True,
    "punctuation": True,
    "numbers": True,
    "lowercase": True,
    "whitespace": True,
    "unicode": True,
}


# ==========================================
# Benchmark timing utility
# ==========================================


def benchmark(func, repeats=5):
    """Measure the median execution time of a callable.

    Executes one untimed warm-up invocation before collecting
    the requested number of timing measurements.

    Args:
        func (callable): Zero-argument callable to benchmark.
        repeats (int): Number of timed invocations.
            Defaults to 5. Must be positive.

    Returns:
        float: Median execution time in seconds.

    Notes:
        Uses time.perf_counter() for high-resolution elapsed
        time measurement.

        The warm-up invocation is excluded from timing.

        Returned results are not retained. Their immediate
        destruction is therefore included in the measured
        interval under CPython's reference-counting behavior.

        This differs from benchmarks that explicitly retain
        results until after elapsed time has been recorded.

        The timing methodology is intentionally preserved
        for historical performance comparisons.

        Median timing reduces sensitivity to individual
        outliers but does not eliminate system variability.
    """
    # Warm up the implementation before collecting measurements.
    func()

    times = []

    for _ in range(repeats):
        # Start measuring immediately before invoking the callable.
        start = perf_counter()

        # Execute the workload without retaining its result.
        func()

        # Record elapsed time after the callable has returned
        # and its unretained result has been released.
        times.append(perf_counter() - start)

    return median(times)


# ==========================================
# Dataset benchmark runner
# ==========================================


def run(size):
    """Benchmark three cleaning approaches for one dataset size.

    Generates a deterministic collection of strings containing
    uppercase text, punctuation, numeric identifiers, URLs,
    email addresses, and redundant whitespace.

    Args:
        size (int): Number of input strings to generate.

    Returns:
        None: Benchmark results are printed to standard output.

    Processing approaches:
        Individual:
            Calls FastClean's clean() function separately for
            every string using a Python list comprehension.

        Sequential:
            Calls clean_batch() once for the complete dataset
            with parallel processing explicitly disabled.

        Parallel:
            Calls clean_batch() once for the complete dataset
            with parallel processing enabled.

    Notes:
        All approaches use the same dataset and cleaning options.

        Dataset generation occurs outside the measured intervals.

        Parallel execution is used when requested and the batch
        contains at least 1,024 strings. Smaller batches use
        sequential processing internally.

        The benchmark measures end-to-end Python-facing API
        execution rather than isolated Rust pipeline execution.

        This includes Python invocation overhead, input conversion,
        Rust processing, output conversion, and immediate result
        destruction.

        This script measures performance only. Output correctness
        is covered separately by the project's test suite.

    Reported metrics:
        Parallel speedup:
            Sequential execution time divided by parallel
            execution time.

        Overall speedup:
            Individual execution time divided by parallel
            execution time.

        Throughput:
            Number of input strings divided by parallel
            execution time.
    """
    # Generate the shared dataset outside the timed intervals.
    texts = [
        f"  HELLO World! {i} Visit https://example.com Contact user@example.com  "
        for i in range(size)
    ]

    # Measure repeated individual Python-to-Rust function calls.
    individual = benchmark(lambda: [fc.clean(t, **OPTIONS) for t in texts])

    # Measure batch processing with parallel execution disabled.
    sequential = benchmark(lambda: fc.clean_batch(texts, parallel=False, **OPTIONS))

    # Measure batch processing with parallel execution enabled.
    #
    # FastClean automatically uses sequential processing when
    # the batch is smaller than its internal parallel threshold.
    parallel = benchmark(lambda: fc.clean_batch(texts, parallel=True, **OPTIONS))

    # Display the dataset size and median execution times.
    print(f"\nDataset: {size:,} strings")
    print("-" * 45)
    print(f"Individual:  {individual:.6f} s")
    print(f"Sequential:  {sequential:.6f} s")
    print(f"Parallel:    {parallel:.6f} s")

    # Compare parallel processing against sequential batching.
    print(f"Parallel speedup: {sequential / parallel:.2f}x")

    # Compare parallel batching against individual function calls.
    print(f"Overall speedup: {individual / parallel:.2f}x")

    # Report parallel processing throughput in strings per second.
    print(f"Throughput: {size / parallel:,.0f} strings/sec")


# ==========================================
# Benchmark entry point
# ==========================================

if __name__ == "__main__":
    # Evaluate processing performance across increasing dataset sizes.
    #
    # Smaller datasets expose invocation and batching overhead.
    # Larger datasets demonstrate sustained processing throughput
    # and the potential benefits of parallel execution.
    #
    # The main guard allows OPTIONS and benchmark() to be imported
    # by other benchmark scripts without executing this benchmark.
    for size in [100, 1_000, 10_000, 100_000, 1_000_000]:
        run(size)
