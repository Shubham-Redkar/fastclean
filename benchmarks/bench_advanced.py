"""Benchmark FastClean's core and advanced text cleaning filters.

This benchmark evaluates the performance of three filter
configurations using sequential and parallel batch processing:

    1. Core text cleaning filters.
    2. Advanced text cleaning filters.
    3. Combined core and advanced filters.

Six processing configurations are measured for each dataset size.

Benchmark methodology:
    - Deterministic datasets containing mixed text features.
    - Correctness verification for the combined filter pipeline.
    - One untimed warm-up invocation per configuration.
    - Five timed repetitions per configuration.
    - Median wall-clock execution time.
    - Dataset generation excluded from timing.
    - Returned result destruction excluded from timing.

Reported metrics:
    - Median execution time in seconds.
    - Processing throughput in strings per second.
    - Combined-filter parallel speedup.
    - Additional processing cost relative to core parallel cleaning.

Dataset sizes range from 100 to 1,000,000 strings.

The combined configuration contains seven core filters and six
advanced filters. HTML and emoji removal are not included.

The original ALL_OPTIONS constant and "All filters" output labels
are retained for historical benchmark compatibility.

Results depend on hardware, CPU scheduling, available memory,
thread configuration, Python version, and system workload.

Run this benchmark using a release build of FastClean.
"""

import statistics
import time

import fastclean as fc

# ==========================================
# Core filter configuration
# ==========================================

# Enable the seven original core text cleaning transformations.
#
# These filters handle URLs, email addresses, Unicode punctuation,
# numeric characters, whitespace, Unicode normalization, and
# lowercase conversion.
CORE_OPTIONS = {
    "urls": True,
    "emails": True,
    "punctuation": True,
    "numbers": True,
    "whitespace": True,
    "unicode": True,
    "lowercase": True,
}


# ==========================================
# Advanced filter configuration
# ==========================================

# Enable six additional text cleaning transformations.
#
# These filters handle combining marks, control characters,
# social media mentions, hashtags, typographic quotation marks,
# and Unicode dash characters.
ADVANCED_OPTIONS = {
    "accents": True,
    "control_chars": True,
    "mentions": True,
    "hashtags": True,
    "quotes": True,
    "dashes": True,
}


# ==========================================
# Combined filter configuration
# ==========================================

# Combine the original core and advanced filter configurations.
#
# This configuration enables 13 built-in filters. HTML removal,
# emoji removal, and custom regex transformations remain disabled.
#
# The original constant name is preserved for compatibility
# with the existing benchmark methodology.
ALL_OPTIONS = {
    **CORE_OPTIONS,
    **ADVANCED_OPTIONS,
}


# ==========================================
# Benchmark configuration
# ==========================================

# Dataset sizes used to evaluate performance across progressively
# larger text processing workloads.
SIZES = [100, 1_000, 10_000, 100_000, 1_000_000]

# Number of timed repetitions for each processing configuration.
REPEATS = 5


# ==========================================
# Dataset generation
# ==========================================


def generate_dataset(size):
    """Generate a deterministic mixed-feature text dataset.

    Each generated string contains text features designed to
    exercise both core and advanced cleaning transformations.

    Dataset features:
        - Uppercase and mixed-case text.
        - Accented Unicode characters.
        - Typographic quotation marks.
        - Unicode dash characters.
        - Embedded null control characters.
        - Punctuation.
        - Numeric identifiers.
        - HTTP or HTTPS URLs.
        - Email addresses.
        - Social media mentions.
        - Hashtags.
        - Redundant whitespace.

    Args:
        size (int): Number of strings to generate.

    Returns:
        list[str]: Generated input strings.

    Notes:
        Each string contains a numeric identifier derived from
        its position in the dataset.

        The dataset is generated before benchmarking so that
        input construction does not contribute to measured
        cleaning execution times.

        The same generated dataset is reused across all
        processing configurations for a given size.
    """
    return [
        f"  “CAFÉ” — Hello\x00 World! {i} "
        "Visit https://example.com "
        "Contact user@example.com "
        "@john #python #rust  "
        for i in range(size)
    ]


# ==========================================
# Benchmark timing utility
# ==========================================


def benchmark(func):
    """Measure the median execution time of a callable.

    Performs one untimed warm-up invocation followed by
    REPEATS timed invocations.

    Args:
        func (callable): Zero-argument callable to benchmark.

    Returns:
        float: Median execution time in seconds.

    Notes:
        Uses time.perf_counter() for high-resolution wall-clock
        timing.

        The warm-up invocation is excluded from timing.

        Each returned result is retained until the elapsed
        execution time has been recorded. Its destruction is
        therefore excluded from the measured interval.

        Temporary allocations and object destruction occurring
        inside the callable remain part of the measured workload.

        Median timing reduces sensitivity to individual
        outliers but does not eliminate system-level variability.

        This function does not explicitly invoke garbage
        collection or alternate benchmark execution order.
    """
    # Warm up the implementation before collecting measurements.
    func()

    timings = []

    for _ in range(REPEATS):
        start = time.perf_counter()

        result = func()

        elapsed = time.perf_counter() - start

        timings.append(elapsed)

        # Release the returned result outside the timed interval.
        del result

    return statistics.median(timings)


# ==========================================
# Dataset benchmark runner
# ==========================================


def run_benchmark(size):
    """Benchmark core, advanced, and combined cleaning configurations.

    Generates a shared dataset and evaluates six processing
    configurations:

        1. Core filters with sequential execution.
        2. Core filters with parallel execution.
        3. Advanced filters with sequential execution.
        4. Advanced filters with parallel execution.
        5. Combined filters with sequential execution.
        6. Combined filters with parallel execution.

    Args:
        size (int): Number of input strings to process.

    Returns:
        None: Benchmark results are printed to standard output.

    Raises:
        AssertionError: If sequential or parallel execution of
            the combined filter pipeline produces unexpected output.

    Correctness verification:
        Both combined-filter execution modes are checked against
        the expected cleaned string:

            cafe hello world visit contact

        Correctness verification occurs before timed measurements.

        The core-only and advanced-only configurations are not
        independently checked against reference outputs by this
        benchmark.

    Notes:
        Core-only, advanced-only, and combined configurations
        perform different sets of transformations. Their outputs
        are therefore not expected to be identical.

        All configurations use the same input dataset.

        Parallel execution is requested explicitly but is used
        internally only when the batch contains at least 1,024
        strings. Smaller batches are processed sequentially.

        The original "All filters" labels refer to the combined
        13-filter configuration, not every filter currently
        available in FastClean.

    Reported metrics:
        Execution time:
            Median wall-clock execution time in seconds.

        Throughput:
            Number of input strings divided by execution time.

        Parallel speedup:
            Combined sequential execution time divided by
            combined parallel execution time.

        Additional processing cost:
            Percentage difference between combined parallel
            execution time and core-only parallel execution time.

            Positive values indicate increased execution time.

            This is a workload-level comparison rather than an
            isolated measurement of individual advanced filters.
    """
    # Generate the shared dataset outside the timed intervals.
    texts = generate_dataset(size)

    # Construct the expected output for the combined pipeline.
    expected = ["cafe hello world visit contact"] * size

    # Verify combined-filter correctness in sequential mode.
    assert fc.clean_batch(texts, **ALL_OPTIONS, parallel=False) == expected

    # Verify combined-filter correctness in parallel mode.
    assert fc.clean_batch(texts, **ALL_OPTIONS, parallel=True) == expected

    # Release the reference output before collecting timings.
    del expected

    # Define all six benchmark configurations using the same
    # generated dataset.
    methods = {
        "Core sequential": lambda: fc.clean_batch(
            texts, **CORE_OPTIONS, parallel=False
        ),
        "Core parallel": lambda: fc.clean_batch(texts, **CORE_OPTIONS, parallel=True),
        "Advanced sequential": lambda: fc.clean_batch(
            texts, **ADVANCED_OPTIONS, parallel=False
        ),
        "Advanced parallel": lambda: fc.clean_batch(
            texts, **ADVANCED_OPTIONS, parallel=True
        ),
        "All filters sequential": lambda: fc.clean_batch(
            texts, **ALL_OPTIONS, parallel=False
        ),
        "All filters parallel": lambda: fc.clean_batch(
            texts, **ALL_OPTIONS, parallel=True
        ),
    }

    # Print the dataset size and benchmark table header.
    print(f"\nDataset: {size:,} strings")
    print("-" * 70)

    print(f"{'Method':<28}{'Time (s)':>12}{'Strings/sec':>20}")

    print("-" * 70)

    # Store median execution times for subsequent comparisons.
    results = {}

    for name, func in methods.items():
        elapsed = benchmark(func)
        results[name] = elapsed

        # Calculate processing throughput in strings per second.
        throughput = size / elapsed

        print(f"{name:<28}{elapsed:>12.6f}{throughput:>20,.0f}")

    # Compare sequential and parallel execution of the same
    # combined filter configuration.
    speedup = results["All filters sequential"] / results["All filters parallel"]

    # Calculate the relative execution time difference between
    # combined-filter and core-only parallel processing.
    overhead = (results["All filters parallel"] / results["Core parallel"] - 1) * 100

    print(f"\nAll filters parallel speedup: {speedup:.2f}x")
    print(f"Additional processing cost: {overhead:.2f}%")


# ==========================================
# Main benchmark runner
# ==========================================


def main():
    """Execute the complete advanced filter benchmark suite.

    Prints benchmark configuration information and evaluates
    every dataset size defined in SIZES.

    Returns:
        None: Benchmark results are printed to standard output.

    Notes:
        Smaller datasets help expose invocation, batching,
        and scheduling overhead.

        Larger datasets demonstrate sustained processing
        throughput and the potential benefits of parallel
        execution.

        The benchmark uses the existing FastClean thread
        configuration without modifying Rayon settings.

        The largest datasets may require substantial memory
        for input strings and temporary result collections.
    """
    print("FastClean Advanced Filter Benchmark")
    print(f"Repetitions: {REPEATS}")
    print("Measurement: Median execution time")

    # Evaluate each configured dataset size independently.
    for size in SIZES:
        run_benchmark(size)


if __name__ == "__main__":
    # Allow benchmark utilities and configurations to be
    # imported without automatically executing the suite.
    main()
