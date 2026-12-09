"""Benchmark FastClean's reusable Cleaner against its functional API.

This benchmark evaluates the performance benefits of retaining an
immutable cleaning configuration and precompiled custom regex rules
across multiple cleaning operations.

Benchmark categories:
    1. Cleaner construction cost.
    2. Individual built-in text cleaning.
    3. Individual single-regex cleaning.
    4. Individual multiple-regex cleaning.
    5. Repeated small regex batches.
    6. Large sequential regex batches.
    7. Large parallel regex batches.
    8. Built-in parallel batch regression screening.

Benchmark methodology:
    - Five timed repetitions per workload.
    - Median wall-clock execution time.
    - Untimed warm-up and output equivalence verification.
    - Alternating execution order between the two APIs.
    - Dataset generation excluded from timing.
    - Cleaner construction excluded from reuse measurements.
    - Returned result destruction excluded from reuse measurements.
    - Explicit garbage collection outside timed intervals.

The constructor benchmark measures object construction and immediate
destruction separately from reusable cleaning performance.

Historical performance thresholds are included as screening tools.
A failed screening indicates that further investigation may be
necessary, rather than proving a source-level performance regression.

Results depend on hardware, CPU scheduling, available memory,
thread configuration, Python version, and system workload.

Run this benchmark using a release build of FastClean:

    python benchmarks/bench_cleaner.py
"""

import gc
import platform
from statistics import median
from time import perf_counter

import fastclean as fc
from bench_batch import OPTIONS
from bench_custom_regex import (
    CUSTOM_RULES,
    SINGLE_PATTERN,
    SINGLE_REPLACEMENT,
    make_plain_dataset,
    make_regex_dataset,
)

# ==========================================
# Benchmark configuration
# ==========================================

# Number of timed repetitions for each measured workload.
REPEATS = 5

# Single-rule configuration reused from the existing custom
# regex benchmark to maintain consistent workloads.
SINGLE_RULE = [
    (SINGLE_PATTERN, SINGLE_REPLACEMENT),
]

# Previously recorded Phase 8 built-in parallel batch time
# for a dataset containing 1,000,000 strings.
PHASE8_BASELINE = 0.434268

# Historical performance limit retained from earlier phases.
HISTORICAL_LIMIT = 0.44003295

# Maximum permitted relative regression for the Phase 8
# baseline screening calculation.
REGRESSION_TOLERANCE = 0.05


# ==========================================
# Benchmark utilities
# ==========================================


def measure(function):
    """Measure one invocation of a benchmark callable.

    Args:
        function (callable): Zero-argument callable to measure.

    Returns:
        float: Elapsed execution time in seconds.

    Notes:
        Uses time.perf_counter() for high-resolution wall-clock
        timing.

        The returned result is retained until after the elapsed
        time has been recorded. Its destruction is therefore
        excluded from the measured interval.

        Temporary objects created and destroyed inside the
        callable remain part of the measured workload.

        Warm-up, garbage collection, and repeated measurements
        are managed by the calling benchmark function.
    """
    start = perf_counter()

    result = function()

    elapsed = perf_counter() - start

    # Release the returned result outside the timed interval.
    del result

    return elapsed


def compare(label, functional, reusable, size):
    """Compare functional and reusable cleaning implementations.

    Verifies complete output equivalence before collecting
    performance measurements.

    Args:
        label (str): Descriptive benchmark workload name.
        functional (callable): Zero-argument callable using
            FastClean's functional API.
        reusable (callable): Zero-argument callable using
            a previously constructed Cleaner instance.
        size (int): Total number of strings processed by
            each callable invocation.

    Returns:
        tuple[float, float]: Median execution times in seconds,
            ordered as (functional_time, reusable_time).

    Raises:
        AssertionError: If the two implementations produce
            different outputs during correctness verification.

    Notes:
        Both implementations receive an untimed warm-up.

        Execution order alternates between repetitions to
        reduce systematic measurement bias.

        Cleaner construction must occur outside the supplied
        reusable callable when measuring configuration reuse.

        Garbage collection occurs before timed repetitions,
        rather than inside the measured intervals.

    Reported metrics:
        Speedup:
            Functional execution time divided by reusable
            Cleaner execution time.

        Time change:
            Percentage difference relative to the functional API.
            Negative values indicate reduced execution time.

        Cleaner throughput:
            Total strings processed divided by the median
            Cleaner execution time.
    """
    # Warm up both APIs and verify complete output equivalence.
    expected = functional()
    actual = reusable()

    assert expected == actual, f"Output mismatch: {label}"

    # Release correctness verification results before timing.
    del expected, actual
    gc.collect()

    functional_times = []
    reusable_times = []

    # Alternate execution order to reduce timing bias.
    for index in range(REPEATS):
        if index % 2 == 0:
            functional_times.append(measure(functional))
            reusable_times.append(measure(reusable))
        else:
            reusable_times.append(measure(reusable))
            functional_times.append(measure(functional))

    # Use median timings to reduce sensitivity to outliers.
    functional_time = median(functional_times)
    reusable_time = median(reusable_times)

    # Calculate relative speedup and percentage time change.
    speedup = functional_time / reusable_time
    change = ((reusable_time - functional_time) / functional_time) * 100

    print(f"\n{label}")
    print("-" * 65)
    print(f"Strings processed: {size:,}")
    print(f"Functional API:    {functional_time:.6f} s")
    print(f"Reusable Cleaner:  {reusable_time:.6f} s")
    print(f"Speedup:           {speedup:.2f}x")
    print(f"Time change:       {change:+.2f}%")
    print(f"Cleaner throughput: {size / reusable_time:,.0f} strings/s")
    print("Output equivalence: PASS")

    return functional_time, reusable_time


# ==========================================
# Constructor cost
# ==========================================


def benchmark_constructor():
    """Measure Cleaner construction costs for three configurations.

    Evaluates the cost of constructing Cleaner instances with:

        1. Built-in filters only.
        2. A single custom regex rule.
        3. Multiple custom regex rules.

    Each timed invocation constructs 1,000 Cleaner instances.

    Returns:
        None: Median per-object costs are printed in microseconds.

    Notes:
        Regex compilation occurs during Cleaner construction.

        Instances are not retained, so immediate object destruction
        is included in the measured constructor workload under
        CPython's reference-counting behavior.

        The measurement also includes Python loop overhead,
        keyword argument handling, and object allocation.

        These measurements are reported separately from cleaning
        benchmarks to distinguish initialization cost from
        repeated configuration reuse.
    """
    print("\n=== CONSTRUCTOR COST ===")

    configurations = [
        ("Built-in filters", OPTIONS),
        ("Single regex", {"custom_regex": SINGLE_RULE}),
        ("Multiple regex", {"custom_regex": CUSTOM_RULES}),
    ]

    iterations = 1000

    for label, options in configurations:

        def construct():
            """Construct and discard a fixed number of Cleaner instances."""
            for _ in range(iterations):
                fc.Cleaner(**options)

        # Warm up constructor execution before measuring.
        construct()

        elapsed = median(measure(construct) for _ in range(REPEATS))

        # Convert total execution time into microseconds per object.
        microseconds = elapsed / iterations * 1_000_000

        print(f"{label:<22}: {microseconds:.2f} us/object")


# ==========================================
# Individual string cleaning
# ==========================================


def benchmark_individual():
    """Compare repeated single-string cleaning operations.

    Evaluates three workloads:

        - Built-in filters across 100,000 strings.
        - A single custom regex rule across 10,000 strings.
        - Multiple custom regex rules across 10,000 strings.

    Returns:
        None: Comparison results are printed to standard output.

    Notes:
        The functional API constructs its cleaning configuration
        for every individual invocation.

        When custom regex rules are supplied, the functional API
        also compiles those rules for each invocation.

        The reusable Cleaner constructs its configuration and
        compiles custom regex rules once before timing.

        Both implementations still perform one Python-facing
        cleaning call per input string.

        These workloads demonstrate the potential benefits of
        configuration reuse and avoiding repeated regex compilation.
    """
    # Benchmark repeated individual cleaning with built-in filters.
    texts = make_plain_dataset(100_000)

    # Construct the reusable Cleaner outside the timed workload.
    cleaner = fc.Cleaner(**OPTIONS)

    compare(
        "Built-in individual cleaning",
        lambda: [fc.clean(t, **OPTIONS) for t in texts],
        lambda: [cleaner.clean(t) for t in texts],
        len(texts),
    )

    # Release the larger built-in dataset before regex workloads.
    del texts
    gc.collect()

    texts = make_regex_dataset(10_000)

    # Compare repeated compilation against precompiled rule reuse
    # for both single-rule and multiple-rule configurations.
    for label, rules in [
        ("Single regex individual cleaning", SINGLE_RULE),
        ("Multiple regex individual cleaning", CUSTOM_RULES),
    ]:
        cleaner = fc.Cleaner(custom_regex=rules)

        compare(
            label,
            lambda: [fc.clean(t, custom_regex=rules) for t in texts],
            lambda: [cleaner.clean(t) for t in texts],
            len(texts),
        )


# ==========================================
# Repeated small batches
# ==========================================


def benchmark_small_batches():
    """Compare repeated small-batch custom regex processing.

    Generates 10,000 strings and divides them into 100 batches
    containing 100 strings each.

    Returns:
        None: Comparison results are printed to standard output.

    Notes:
        Both APIs process the same batches sequentially.

        The functional API compiles custom regex rules once
        for each batch invocation.

        The reusable Cleaner compiles its rules once during
        construction and reuses them across every batch.

        This workload represents applications that repeatedly
        receive small collections of text requiring the same
        transformation configuration.

        Batch creation and Cleaner construction are excluded
        from timed measurements.
    """
    texts = make_regex_dataset(10_000)

    # Divide the dataset into fixed-size batches before timing.
    batches = [texts[index : index + 100] for index in range(0, len(texts), 100)]

    # Reuse one compiled configuration across all batches.
    cleaner = fc.Cleaner(custom_regex=CUSTOM_RULES)

    compare(
        "Repeated small regex batches (100 x 100)",
        lambda: [
            fc.clean_batch(
                batch,
                custom_regex=CUSTOM_RULES,
                parallel=False,
            )
            for batch in batches
        ],
        lambda: [cleaner.clean_batch(batch, parallel=False) for batch in batches],
        len(texts),
    )


# ==========================================
# Large regex batches
# ==========================================


def benchmark_large_batches():
    """Compare large sequential and parallel regex batches.

    Processes a dataset containing 100,000 strings using the
    same multiple-regex configuration.

    Returns:
        None: Sequential and parallel comparison results are
            printed to standard output.

    Notes:
        Both APIs reuse compiled regex rules across all strings
        within a single batch invocation.

        The functional API compiles its rules once per batch,
        while the reusable Cleaner retains previously compiled
        rules across multiple invocations.

        Consequently, the relative benefit of avoiding regex
        compilation may be smaller for large batches than for
        repeated individual calls or small batches.

        Both execution modes use the same input dataset and
        transformation rules.

        Parallel processing uses FastClean's existing Rayon-based
        batch implementation.
    """
    texts = make_regex_dataset(100_000)

    # Construct one reusable Cleaner for both execution modes.
    cleaner = fc.Cleaner(custom_regex=CUSTOM_RULES)

    for parallel in [False, True]:
        mode = "Parallel" if parallel else "Sequential"

        compare(
            f"Large regex batch - {mode}",
            lambda: fc.clean_batch(
                texts,
                custom_regex=CUSTOM_RULES,
                parallel=parallel,
            ),
            lambda: cleaner.clean_batch(
                texts,
                parallel=parallel,
            ),
            len(texts),
        )


# ==========================================
# Built-in regression screening
# ==========================================


def benchmark_builtin_regression():
    """Screen built-in parallel batch performance for regressions.

    Compares the functional API and reusable Cleaner using
    1,000,000 strings and the shared built-in filter configuration.

    No custom regex rules are enabled for this workload.

    Returns:
        None: Performance comparisons and historical screening
            results are printed to standard output.

    Screening thresholds:
        Phase 8 limit:
            Previously recorded Phase 8 baseline increased by
            REGRESSION_TOLERANCE.

        Historical limit:
            Fixed performance threshold retained from earlier
            development phases.

    Notes:
        Both historical screening checks evaluate the current
        functional API execution time.

        Cleaner performance relative to the functional API is
        reported separately by compare().

        A failed screening prints REVIEW REQUIRED rather than
        raising an exception or terminating the benchmark.

    Limitations:
        Historical timings may have been collected under different
        system conditions or with different timing boundaries.

        This benchmark excludes returned result destruction,
        whereas the original bench_batch.py timing utility includes
        immediate result destruction under CPython.

        Historical comparisons should therefore be treated as
        screening indicators rather than definitive evidence of
        a source-level regression.

        Controlled comparisons against an unchanged baseline build
        may be necessary to distinguish implementation changes
        from environmental performance variability.
    """
    # Generate the built-in workload without custom regex rules.
    texts = make_plain_dataset(1_000_000)

    cleaner = fc.Cleaner(**OPTIONS)

    functional_time, reusable_time = compare(
        "Built-in parallel batch - regression screening",
        lambda: fc.clean_batch(
            texts,
            parallel=True,
            **OPTIONS,
        ),
        lambda: cleaner.clean_batch(
            texts,
            parallel=True,
        ),
        len(texts),
    )

    # Calculate the maximum permitted Phase 8 screening time.
    phase8_limit = PHASE8_BASELINE * (1 + REGRESSION_TOLERANCE)

    # Calculate the functional API's percentage time change
    # relative to the recorded Phase 8 baseline.
    regression = ((functional_time - PHASE8_BASELINE) / PHASE8_BASELINE) * 100

    print("\n=== REGRESSION SCREENING ===")
    print(f"Phase 8 baseline:       {PHASE8_BASELINE:.6f} s")
    print(f"Phase 8 +5% limit:      {phase8_limit:.6f} s")
    print(f"Historical limit:       {HISTORICAL_LIMIT:.8f} s")
    print(f"Phase 9 functional API: {functional_time:.6f} s")
    print(f"Phase 9 Cleaner:        {reusable_time:.6f} s")
    print(f"Functional time change: {regression:+.2f}%")

    # Evaluate the current functional API against the Phase 8
    # baseline plus the configured regression tolerance.
    print(
        "Phase 8 screening:      "
        + ("PASS" if functional_time <= phase8_limit else "REVIEW REQUIRED")
    )

    # Evaluate the current functional API against the fixed
    # historical performance threshold.
    print(
        "Historical screening:   "
        + ("PASS" if functional_time <= HISTORICAL_LIMIT else "REVIEW REQUIRED")
    )


# ==========================================
# Main benchmark runner
# ==========================================


def main():
    """Execute the complete reusable Cleaner benchmark suite.

    Prints basic runtime environment information and benchmark
    methodology before executing each workload category.

    Execution order:
        1. Constructor cost.
        2. Individual string cleaning.
        3. Repeated small batches.
        4. Large sequential and parallel regex batches.
        5. Built-in parallel batch regression screening.

    Returns:
        None: Benchmark results are printed to standard output.

    Notes:
        Explicit garbage collection is performed between benchmark
        categories to reduce retained temporary objects and cyclic
        garbage from preceding workloads.

        Garbage collection occurs outside timed intervals.

        This does not guarantee that all previously allocated
        memory is returned to the operating system.

        The benchmark does not modify Rayon thread configuration
        or other system performance settings.
    """
    print("=" * 65)
    print("FASTCLEAN REUSABLE CLEANER BENCHMARK")
    print("=" * 65)

    # Record runtime information to provide context for results.
    print(f"Python: {platform.python_version()}")
    print(f"Platform: {platform.platform()}")
    print(f"Repetitions: {REPEATS}")
    print("Timing: median wall-clock time")
    print("Execution order: alternating")
    print("Output equivalence: enabled")
    print("Cleaner construction: excluded from reuse timings")
    print("Result destruction: excluded from reuse timings")

    # Measure initialization cost separately from reuse performance.
    benchmark_constructor()
    gc.collect()

    # Measure repeated single-string cleaning.
    benchmark_individual()
    gc.collect()

    # Measure repeated small-batch configuration reuse.
    benchmark_small_batches()
    gc.collect()

    # Measure large sequential and parallel batch performance.
    benchmark_large_batches()
    gc.collect()

    # Screen built-in performance against historical thresholds.
    benchmark_builtin_regression()
    gc.collect()

    print("\n=== ALL BENCHMARKS COMPLETED ===")


if __name__ == "__main__":
    # Allow benchmark functions to be imported without executing
    # the complete benchmark suite automatically.
    main()
