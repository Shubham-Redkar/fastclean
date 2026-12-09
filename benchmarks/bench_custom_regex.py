"""Benchmark FastClean custom regex operations and pipeline integration.

Workloads:
    1. Single regex replacement against precompiled Python re.
    2. Multiple ordered custom regex transformations.
    3. Complete 15-filter pipeline with and without custom rules.
    4. Overhead of omitted, None and empty custom rule configurations.

Each method receives one untimed invocation with complete output
verification, followed by five timed repetitions. Median wall-clock
time is reported. Dataset generation, verification, explicit garbage
collection and returned result destruction are outside timed intervals.

Python reference patterns are precompiled at module initialization.
FastClean functional standalone calls compile per invocation, whereas
functional batch calls compile once per batch. These differences are
intentionally retained as part of the API-level comparison.

Rust replacement syntax uses ${1}; Python re uses backslash-g<1>.
Equivalent replacement behavior is verified for the supplied datasets,
not asserted for all possible regex patterns or Unicode inputs.

Standalone workloads are limited to 10,000 strings. Batch workloads
extend to 1,000,000 strings. Parallel-enabled batches below 1,024
strings use sequential processing.

Shared configurations and dataset generators are imported by the
reusable Cleaner benchmark. Run with a release build:

    python benchmarks/bench_custom_regex.py

Results depend on hardware, memory, runtime versions and system load.
"""

import gc
import platform
import re
import statistics
import time

import fastclean as fc

# Shared dataset sizes for the first three benchmark categories.
SIZES = [
    100,
    1_000,
    10_000,
    100_000,
    1_000_000,
]

# Number of timed invocations per method.
REPEATS = 5
# Bound the cost of repeated per-string regex compilation.
STANDALONE_LIMIT = 10_000


# ==========================================
# Regex configurations
# ==========================================


# Equivalent Rust and Python capture-group replacement configurations.
SINGLE_PATTERN = r"Order (\d+)"
SINGLE_REPLACEMENT = "ID-${1}"

# Compile Python patterns outside the timed workloads.
PYTHON_SINGLE_PATTERN = re.compile(SINGLE_PATTERN)
PYTHON_SINGLE_REPLACEMENT = r"ID-\g<1>"


# Ordered Rust regex rules, also used by bench_cleaner.py.
CUSTOM_RULES = [
    (r"Order (\d+)", "ID-${1}"),
    (r"Product [A-Z]+\d+", "Product ITEM"),
    (r"\s+", " "),
]


# Equivalent precompiled Python rules with Python replacement syntax.
PYTHON_RULES = [
    (re.compile(r"Order (\d+)"), r"ID-\g<1>"),
    (re.compile(r"Product [A-Z]+\d+"), "Product ITEM"),
    (re.compile(r"\s+"), " "),
]


# Seven original built-in filters.
CORE_OPTIONS = {
    "urls": True,
    "emails": True,
    "punctuation": True,
    "numbers": True,
    "whitespace": True,
    "unicode": True,
    "lowercase": True,
}


# Six additional Unicode and social-text filters.
ADVANCED_OPTIONS = {
    "accents": True,
    "control_chars": True,
    "mentions": True,
    "hashtags": True,
    "quotes": True,
    "dashes": True,
}


# HTML extraction and recognized emoji removal.
HTML_EMOJI_OPTIONS = {
    "html": True,
    "emojis": True,
}


# Complete 15-filter built-in configuration.
ALL_OPTIONS = {
    **CORE_OPTIONS,
    **ADVANCED_OPTIONS,
    **HTML_EMOJI_OPTIONS,
}


# Custom transformations applied before the final cleaning stages.
FULL_PIPELINE_RULES = [
    (r"Order \d+", "Purchase"),
    (r"Product [A-Z]+\d+", "Item"),
    (r"Contact", "Support"),
]


# ==========================================
# Dataset generation
# ==========================================


def make_regex_dataset(size):
    """Generate indexed strings for single-rule and multiple-rule workloads.

    Args:
        size (int): Number of strings to generate.

    Returns:
        list[str]: Order identifiers, redundant spaces, and product codes.

    The varying order identifier allows verification of output ordering.
    This dataset is also reused by the Cleaner benchmark.
    """
    return [f"Order {i}   Product ABC123" for i in range(size)]


def make_full_dataset(size):
    """Generate HTML strings exercising all 15 built-in filters and custom rules.

    Args:
        size (int): Number of strings to generate.

    Returns:
        list[str]: HTML fragments containing accents, emojis, order
            identifiers, product codes, URLs, emails, mentions and hashtags.
    """
    return [
        f"<p>“CAFÉ” — Order {i} 🌍</p>"
        "<p>Product ABC123</p>"
        "<p>Visit https://example.com</p>"
        "<p>Contact user@example.com</p>"
        "<span>@john #python 🚀</span>"
        for i in range(size)
    ]


def make_plain_dataset(size):
    """Generate the shared ASCII built-in cleaning workload.

    Args:
        size (int): Number of strings to generate.

    Returns:
        list[str]: Strings containing mixed case, numbers, punctuation,
            URLs, emails and redundant whitespace.

    Used for empty-rule overhead screening and Cleaner comparisons.
    """
    return [
        f"  HELLO World! {i} Visit https://example.com Contact user@example.com  "
        for i in range(size)
    ]


# ==========================================
# Native Python implementations
# ==========================================


def python_single_regex(texts):
    """Apply the precompiled Python single-pattern replacement to each string.

    Args:
        texts (list[str]): Input strings.

    Returns:
        list[str]: Transformed strings in input order.

    Pattern compilation occurs at module initialization, outside timing.
    """
    return [
        PYTHON_SINGLE_PATTERN.sub(
            PYTHON_SINGLE_REPLACEMENT,
            text,
        )
        for text in texts
    ]


def python_multiple_rules(texts):
    """Apply the precompiled Python regex rules in their configured order.

    Args:
        texts (list[str]): Input strings.

    Returns:
        list[str]: Transformed strings in input order.

    Each rule receives the output of the preceding rule. Compilation is
    excluded from the measured Python workload.
    """
    results = []

    for text in texts:
        for pattern, replacement in PYTHON_RULES:
            text = pattern.sub(replacement, text)

        results.append(text)

    return results


# ==========================================
# Benchmark utilities
# ==========================================


def benchmark(function, verify):
    # Warm-up and verify the complete output.
    """Measure median wall-clock execution time after verifying output.

    Args:
        function (callable): Zero-argument workload.
        verify (callable): Validator accepting the complete returned result.

    Returns:
        float: Median elapsed time in seconds.

    Raises:
        AssertionError: If the supplied validator rejects the warm-up output.

    One untimed invocation is validated before REPEATS timed invocations.
    Explicit garbage collection occurs before timing. Returned results are
    released after recording elapsed time; internal temporary allocations
    and destruction remain part of the measured workload.
    Methods are timed in fixed order, not alternating order.
    """
    result = function()
    verify(result)
    del result

    gc.collect()

    timings = []

    for _ in range(REPEATS):
        start = time.perf_counter()

        result = function()

        elapsed = time.perf_counter() - start
        timings.append(elapsed)

        # Exclude result destruction from timing.
        del result

    return statistics.median(timings)


def print_result(name, elapsed, size):
    """Print a method's elapsed time and throughput.

    Args:
        name (str): Method label.
        elapsed (float): Median time in seconds.
        size (int): Number of strings processed.

    Throughput is calculated as size divided by elapsed time.
    """
    throughput = size / elapsed

    print(f"{name:<38}{elapsed:>12.6f} s{throughput:>16,.0f} strings/s")


def print_speedup(label, baseline, optimized):
    """Print the ratio of baseline time to comparison time.

    Args:
        label (str): Comparison label.
        baseline (float): Reference execution time in seconds.
        optimized (float): Comparison execution time in seconds.

    Ratios greater than one indicate reduced execution time.
    """
    print(f"{label:<38}{baseline / optimized:>12.2f}x")


def print_overhead(label, baseline, updated):
    """Print percentage execution time change relative to a baseline.

    Args:
        label (str): Comparison label.
        baseline (float): Reference execution time in seconds.
        updated (float): Comparison execution time in seconds.

    Positive values indicate increased time; negative values indicate
    reduced time. Small differences may reflect measurement variability.
    """
    overhead = ((updated - baseline) / baseline) * 100

    print(f"{label:<38}{overhead:>+11.2f}%")


def verify_indexed(result, size, expected):
    """Verify result length and every index-dependent expected value.

    Args:
        result (list[str]): Actual output.
        size (int): Expected output length.
        expected (callable): Function mapping an index to expected text.

    Raises:
        AssertionError: If the length or any indexed value differs.

    Distinct expected values also verify preservation of input ordering.
    """
    assert len(result) == size

    for index, text in enumerate(result):
        assert text == expected(index), f"Incorrect result at index {index}: {text!r}"


def verify_constant(result, size, expected):
    """Verify result length and a shared expected value for every string.

    Args:
        result (list[str]): Actual output.
        size (int): Expected output length.
        expected (str): Expected value of every output string.

    Raises:
        AssertionError: If the length or any output value differs.

    Identical expected values do not independently establish ordering.
    """
    assert len(result) == size
    assert all(text == expected for text in result)


# ==========================================
# Benchmark 1: Single regex replacement
# ==========================================


def benchmark_single_regex(size):
    """Compare single-pattern replacement across Python and FastClean APIs.

    Args:
        size (int): Number of strings to process.

    Python uses a precompiled pattern. FastClean standalone replacement
    compiles the pattern per string; batch replacement compiles once per
    invocation. Standalone timing is skipped above STANDALONE_LIMIT.

    Sequential and parallel-enabled batch results are compared against
    the same index-dependent expected output. Parallel execution occurs
    only for batches of at least 1,024 strings.

    Prints median times, throughput and relative speedups.
    """
    texts = make_regex_dataset(size)

    def verify(result):
        """Validate the complete output against this workload’s expected values."""
        verify_indexed(
            result,
            size,
            lambda i: f"ID-{i}   Product ABC123",
        )

    print(f"\nDataset size: {size:,}")
    print("-" * 78)

    python_time = benchmark(
        lambda: python_single_regex(texts),
        verify,
    )

    print_result(
        "Python compiled re",
        python_time,
        size,
    )

    standalone_time = None

    if size <= STANDALONE_LIMIT:
        standalone_time = benchmark(
            lambda: [
                fc.replace_regex(
                    text,
                    SINGLE_PATTERN,
                    SINGLE_REPLACEMENT,
                )
                for text in texts
            ],
            verify,
        )

        print_result(
            "FastClean standalone regex",
            standalone_time,
            size,
        )
    else:
        print("FastClean standalone regex: skipped")

    sequential_time = benchmark(
        lambda: fc.replace_regex_batch(
            texts,
            SINGLE_PATTERN,
            SINGLE_REPLACEMENT,
            parallel=False,
        ),
        verify,
    )

    print_result(
        "FastClean sequential regex batch",
        sequential_time,
        size,
    )

    parallel_time = benchmark(
        lambda: fc.replace_regex_batch(
            texts,
            SINGLE_PATTERN,
            SINGLE_REPLACEMENT,
            parallel=True,
        ),
        verify,
    )

    print_result(
        "FastClean parallel-enabled regex batch",
        parallel_time,
        size,
    )

    print()

    print_speedup(
        "Sequential batch vs Python",
        python_time,
        sequential_time,
    )

    print_speedup(
        "Parallel-enabled batch vs Python",
        python_time,
        parallel_time,
    )

    print_speedup(
        "Parallel-enabled vs sequential",
        sequential_time,
        parallel_time,
    )

    if standalone_time is not None:
        print_speedup(
            "Sequential batch vs standalone",
            standalone_time,
            sequential_time,
        )


# ==========================================
# Benchmark 2: Multiple custom regex rules
# ==========================================


def benchmark_multiple_rules(size):
    """Compare ordered custom regex pipelines across Python and FastClean.

    Args:
        size (int): Number of strings to process.

    Python reuses three precompiled rules. FastClean individual cleaning
    compiles rules per call, while batch cleaning compiles once per batch.
    Individual timing is skipped above STANDALONE_LIMIT.

    All measured methods are verified against the same indexed output.
    Prints median times, throughput and relative speedups.
    """
    texts = make_regex_dataset(size)

    def verify(result):
        """Validate the complete output against this workload’s expected values."""
        verify_indexed(
            result,
            size,
            lambda i: f"ID-{i} Product ITEM",
        )

    print(f"\nDataset size: {size:,}")
    print("-" * 78)

    python_time = benchmark(
        lambda: python_multiple_rules(texts),
        verify,
    )

    print_result(
        "Python compiled regex pipeline",
        python_time,
        size,
    )

    standalone_time = None

    if size <= STANDALONE_LIMIT:
        standalone_time = benchmark(
            lambda: [
                fc.clean(
                    text,
                    custom_regex=CUSTOM_RULES,
                )
                for text in texts
            ],
            verify,
        )

        print_result(
            "FastClean individual clean",
            standalone_time,
            size,
        )
    else:
        print("FastClean individual clean: skipped")

    sequential_time = benchmark(
        lambda: fc.clean_batch(
            texts,
            custom_regex=CUSTOM_RULES,
            parallel=False,
        ),
        verify,
    )

    print_result(
        "FastClean sequential pipeline",
        sequential_time,
        size,
    )

    parallel_time = benchmark(
        lambda: fc.clean_batch(
            texts,
            custom_regex=CUSTOM_RULES,
            parallel=True,
        ),
        verify,
    )

    print_result(
        "FastClean parallel-enabled pipeline",
        parallel_time,
        size,
    )

    print()

    print_speedup(
        "Sequential pipeline vs Python",
        python_time,
        sequential_time,
    )

    print_speedup(
        "Parallel-enabled pipeline vs Python",
        python_time,
        parallel_time,
    )

    print_speedup(
        "Parallel-enabled vs sequential",
        sequential_time,
        parallel_time,
    )

    if standalone_time is not None:
        print_speedup(
            "Sequential batch vs individual",
            standalone_time,
            sequential_time,
        )


# ==========================================
# Benchmark 3: Complete cleaning pipeline
# ==========================================


def benchmark_full_pipeline(size):
    """Compare the 15-filter pipeline with and without three custom rules.

    Args:
        size (int): Number of HTML strings to process.

    Both configurations are measured in sequential and parallel-enabled
    modes. Each configuration has its own expected output because custom
    rules change the text before punctuation, number removal, lowercase
    conversion and whitespace normalization.

    Reported additional cost is a net pipeline time difference, not an
    isolated regex execution cost. Custom rules can change the workload
    of subsequent filters.
    """
    texts = make_full_dataset(size)

    def verify_builtin(result):
        """Validate the expected output of the built-in-only pipeline."""
        verify_constant(
            result,
            size,
            "cafe order product abc visit contact",
        )

    def verify_custom(result):
        """Validate the expected output of the custom-rule pipeline."""
        verify_constant(
            result,
            size,
            "cafe purchase item visit support",
        )

    print(f"\nDataset size: {size:,}")
    print("-" * 78)

    builtin_sequential = benchmark(
        lambda: fc.clean_batch(
            texts,
            parallel=False,
            **ALL_OPTIONS,
        ),
        verify_builtin,
    )

    print_result(
        "15 built-in filters sequential",
        builtin_sequential,
        size,
    )

    builtin_parallel = benchmark(
        lambda: fc.clean_batch(
            texts,
            parallel=True,
            **ALL_OPTIONS,
        ),
        verify_builtin,
    )

    print_result(
        "15 built-in filters parallel-enabled",
        builtin_parallel,
        size,
    )

    custom_sequential = benchmark(
        lambda: fc.clean_batch(
            texts,
            custom_regex=FULL_PIPELINE_RULES,
            parallel=False,
            **ALL_OPTIONS,
        ),
        verify_custom,
    )

    print_result(
        "15 filters + 3 rules sequential",
        custom_sequential,
        size,
    )

    custom_parallel = benchmark(
        lambda: fc.clean_batch(
            texts,
            custom_regex=FULL_PIPELINE_RULES,
            parallel=True,
            **ALL_OPTIONS,
        ),
        verify_custom,
    )

    print_result(
        "15 filters + 3 rules parallel-enabled",
        custom_parallel,
        size,
    )

    print()

    print_speedup(
        "Built-in parallel vs sequential",
        builtin_sequential,
        builtin_parallel,
    )

    print_speedup(
        "Custom parallel vs sequential",
        custom_sequential,
        custom_parallel,
    )

    print_overhead(
        "Net additional sequential cost",
        builtin_sequential,
        custom_sequential,
    )

    print_overhead(
        "Net additional parallel-enabled cost",
        builtin_parallel,
        custom_parallel,
    )


# ==========================================
# Benchmark 4: Empty custom rule overhead
# ==========================================


def benchmark_empty_rules(size):
    """Measure overhead of omitted, None and empty custom regex options.

    Args:
        size (int): Number of plain-text strings to process.

    All three configurations enable the same seven core filters and must
    produce the same expected output. Both sequential and parallel-enabled
    modes are measured.

    These comparisons exercise the no-custom-rules pipeline path.
    Reported overhead is relative to omitting custom_regex and includes
    Python argument handling and Rust-side configuration construction.
    """
    texts = make_plain_dataset(size)

    def verify(result):
        """Validate the complete output against this workload’s expected values."""
        verify_constant(
            result,
            size,
            "hello world visit contact",
        )

    print(f"\nDataset size: {size:,}")
    print("-" * 78)

    for parallel in [False, True]:
        mode = "Parallel-enabled" if parallel else "Sequential"

        print(f"\n{mode}:")

        omitted_time = benchmark(
            lambda: fc.clean_batch(
                texts,
                parallel=parallel,
                **CORE_OPTIONS,
            ),
            verify,
        )

        none_time = benchmark(
            lambda: fc.clean_batch(
                texts,
                custom_regex=None,
                parallel=parallel,
                **CORE_OPTIONS,
            ),
            verify,
        )

        empty_time = benchmark(
            lambda: fc.clean_batch(
                texts,
                custom_regex=[],
                parallel=parallel,
                **CORE_OPTIONS,
            ),
            verify,
        )

        print_result(
            "Custom regex omitted",
            omitted_time,
            size,
        )

        print_result(
            "Custom regex None",
            none_time,
            size,
        )

        print_result(
            "Custom regex empty list",
            empty_time,
            size,
        )

        print_overhead(
            "None vs omitted",
            omitted_time,
            none_time,
        )

        print_overhead(
            "Empty list vs omitted",
            omitted_time,
            empty_time,
        )


# ==========================================
# Main benchmark runner
# ==========================================


def print_section(title):
    """Print a section heading surrounded by separator lines.

    Args:
        title (str): Heading to display.
    """
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def main():
    """Run all four benchmark categories and print environment information.

    The first three categories use every size in SIZES. Empty-rule
    screening uses 100,000 and 1,000,000 strings. Explicit garbage
    collection runs after each dataset benchmark.

    The existing Rayon thread configuration is preserved. Large
    datasets can require substantial memory and execution time.
    """
    print_section("FASTCLEAN CUSTOM REGEX BENCHMARK")

    print(f"Python: {platform.python_version()}")
    print(f"Platform: {platform.platform()}")
    print(f"Repetitions: {REPEATS}")
    print("Timing: median wall-clock time")
    print("Warm-up and output verification: enabled")
    print(f"Standalone limit: {STANDALONE_LIMIT:,}")

    print_section("BENCHMARK 1: SINGLE REGEX REPLACEMENT")

    for size in SIZES:
        benchmark_single_regex(size)
        gc.collect()

    print_section("BENCHMARK 2: MULTIPLE CUSTOM REGEX RULES")

    for size in SIZES:
        benchmark_multiple_rules(size)
        gc.collect()

    print_section("BENCHMARK 3: COMPLETE CLEANING PIPELINE")

    for size in SIZES:
        benchmark_full_pipeline(size)
        gc.collect()

    print_section("BENCHMARK 4: EMPTY CUSTOM RULE OVERHEAD")

    for size in [100_000, 1_000_000]:
        benchmark_empty_rules(size)
        gc.collect()

    print_section("ALL BENCHMARKS COMPLETED")


if __name__ == "__main__":
    main()
