"""Benchmark FastClean's HTML and emoji cleaning capabilities.

This benchmark evaluates standalone HTML and emoji removal,
sequential and parallel batch processing, and the performance
of the complete 15-filter cleaning pipeline.

Benchmark categories:
    1. Standalone HTML removal.
    2. Standalone emoji removal.
    3. Sequential and parallel HTML removal.
    4. Sequential and parallel emoji removal.
    5. Combined HTML and emoji processing.
    6. Previous 13-filter cleaning pipeline.
    7. Complete 15-filter cleaning pipeline.
    8. Plain-text fast-path performance.

Benchmark methodology:
    - Deterministic input datasets.
    - Correctness verification before timed measurements.
    - One untimed warm-up invocation per configuration.
    - Five timed repetitions per configuration.
    - Median wall-clock execution time.
    - Dataset generation excluded from timing.
    - Returned result destruction excluded from timing.

Reported metrics:
    - Median execution time in seconds.
    - Processing throughput in strings per second.
    - Sequential-to-parallel speedup.
    - Net processing cost of enabling HTML and emoji filters.
    - Additional plain-text fast-path overhead.

HTML dataset sizes range from 100 to 1,000,000 strings.
Plain-text fast-path benchmarks use 100,000 and 1,000,000 strings.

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

# Enable six additional text cleaning transformations covering
# accents, control characters, mentions, hashtags, quotes,
# and Unicode dashes.
ADVANCED_OPTIONS = {
    "accents": True,
    "control_chars": True,
    "mentions": True,
    "hashtags": True,
    "quotes": True,
    "dashes": True,
}


# ==========================================
# HTML and emoji filter configuration
# ==========================================

# Enable parser-based HTML text extraction and recognized
# Unicode emoji grapheme cluster removal.
HTML_EMOJI_OPTIONS = {
    "html": True,
    "emojis": True,
}


# ==========================================
# Combined pipeline configurations
# ==========================================

# Represent the previous 13-filter pipeline before HTML
# and emoji removal were included.
PREVIOUS_OPTIONS = {
    **CORE_OPTIONS,
    **ADVANCED_OPTIONS,
}

# Enable all 15 built-in text cleaning filters.
#
# Custom regex transformations remain disabled.
ALL_OPTIONS = {
    **PREVIOUS_OPTIONS,
    **HTML_EMOJI_OPTIONS,
}


# ==========================================
# Benchmark configuration
# ==========================================

# Evaluate HTML and emoji processing across progressively
# larger datasets.
SIZES = [
    100,
    1_000,
    10_000,
    100_000,
    1_000_000,
]

# Number of timed repetitions per processing configuration.
REPEATS = 5


# ==========================================
# Dataset generation
# ==========================================


def generate_dataset(size):
    """Generate a deterministic HTML and emoji text dataset.

    Each generated string contains structured HTML markup
    together with text features that exercise the built-in
    cleaning pipeline.

    Dataset features:
        - Nested HTML elements.
        - Paragraph and inline elements.
        - Script elements containing excluded text.
        - Accented Unicode characters.
        - Typographic quotation marks.
        - Unicode dash characters.
        - Uppercase and mixed-case text.
        - Unicode emojis.
        - Numeric identifiers.
        - URLs and email addresses.
        - Social media mentions and hashtags.

    Args:
        size (int): Number of HTML strings to generate.

    Returns:
        list[str]: Generated HTML input strings.

    Notes:
        Each string contains a numeric identifier derived from
        its position in the dataset.

        The dataset is designed to exercise HTML extraction,
        emoji removal, and their interaction with the other
        built-in text cleaning filters.

        It is not intended to represent every possible HTML
        structure or Unicode emoji sequence.

        Dataset generation occurs outside timed measurements.
    """
    return [
        f"<div><p>“CAFÉ” — Hello 🌍 World! {i}</p>"
        "<p>Visit https://example.com</p>"
        "<p>Contact user@example.com</p>"
        "<span>@john #python #rust 🚀</span>"
        "<script>ignored()</script></div>"
        for i in range(size)
    ]


def generate_plain_dataset(size):
    """Generate an ASCII plain-text dataset without HTML or emojis.

    Produces strings containing uppercase text, punctuation,
    numeric identifiers, URLs, email addresses, and redundant
    whitespace.

    Args:
        size (int): Number of plain-text strings to generate.

    Returns:
        list[str]: Generated ASCII input strings.

    Notes:
        The generated strings contain neither HTML markup
        indicators nor Unicode emoji sequences.

        This allows the benchmark to evaluate FastClean's
        HTML and emoji fast paths when those transformations
        are enabled but unnecessary.

        The dataset follows the same general structure as
        the original built-in batch benchmark.
    """
    return [
        f"  HELLO World! {i} Visit https://example.com Contact user@example.com  "
        for i in range(size)
    ]


# ==========================================
# Benchmark utility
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

        Each returned result is retained until elapsed time
        has been recorded. Its destruction is therefore
        excluded from the measured interval.

        Temporary allocations and object destruction occurring
        inside the callable remain part of the measured workload.

        Median timing reduces sensitivity to individual
        outliers but does not eliminate system-level variability.

        This utility does not explicitly invoke garbage
        collection or alternate execution order.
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


def print_results(methods, size):
    """Benchmark processing methods and print a performance table.

    Args:
        methods (dict): Mapping of descriptive method names
            to zero-argument benchmark callables.
        size (int): Number of input strings processed by
            each callable invocation.

    Returns:
        dict: Mapping of method names to their median execution
            times in seconds.

    Notes:
        Methods are benchmarked in dictionary insertion order.

        Each method receives its own warm-up invocation and
        timed repetitions through benchmark().

        Throughput is calculated by dividing the number of
        processed strings by the median execution time.

        Returned timing measurements are reused by the caller
        to calculate speedup and relative processing cost.
    """
    # Print the formatted benchmark table header.
    print("-" * 76)

    print(f"{'Method':<34}{'Time (s)':>14}{'Strings/sec':>20}")

    print("-" * 76)

    results = {}

    for name, func in methods.items():
        # Measure and retain the median execution time.
        elapsed = benchmark(func)
        results[name] = elapsed

        # Calculate processing throughput in strings per second.
        throughput = size / elapsed

        print(f"{name:<34}{elapsed:>14.6f}{throughput:>20,.0f}")

    return results


# ==========================================
# HTML and emoji benchmark
# ==========================================


def run_benchmark(size):
    """Benchmark HTML, emoji, and complete pipeline processing.

    Generates a shared HTML dataset and evaluates twelve
    processing configurations.

    Processing categories:
        - Standalone HTML removal.
        - Standalone emoji removal.
        - Sequential and parallel HTML batch removal.
        - Sequential and parallel emoji batch removal.
        - Sequential and parallel combined HTML and emoji removal.
        - Sequential and parallel 13-filter cleaning.
        - Sequential and parallel 15-filter cleaning.

    Args:
        size (int): Number of HTML strings to process.

    Returns:
        None: Benchmark results and performance summaries
            are printed to standard output.

    Raises:
        AssertionError: If the complete 15-filter pipeline
            produces unexpected output in either sequential
            or parallel execution mode.

    Correctness verification:
        Both execution modes of the complete pipeline are
        checked against the expected cleaned string:

            cafe hello world visit contact

        This validates the interaction of HTML extraction,
        emoji removal, and the remaining built-in filters
        for the generated dataset.

        Individual filter configurations are not independently
        checked against reference outputs by this function.

    Notes:
        All configurations process the same input dataset.

        Standalone methods invoke the corresponding Python
        function separately for every input string.

        Batch methods invoke clean_batch() once per workload.

        Parallel processing is used when requested and the
        batch contains at least 1,024 strings.

        Different filter configurations perform different
        transformations and are not expected to produce
        identical outputs.

    Performance summary:
        Parallel speedup:
            Sequential execution time divided by parallel
            execution time for the same filter configuration.

        Net processing cost change:
            Percentage difference between the 15-filter
            parallel pipeline and the 13-filter parallel
            pipeline.

            Positive values indicate increased execution time.
            Negative values indicate reduced execution time.

            This is a complete workload comparison rather
            than an isolated measurement of HTML parsing and
            emoji removal costs.

            HTML extraction can change the amount and structure
            of text processed by subsequent filters.
    """
    # Generate the shared HTML dataset outside timed intervals.
    texts = generate_dataset(size)

    # Construct the expected output of the complete pipeline.
    expected = ["cafe hello world visit contact"] * size

    # Validate complete pipeline correctness in sequential mode.
    assert (
        fc.clean_batch(
            texts,
            **ALL_OPTIONS,
            parallel=False,
        )
        == expected
    )

    # Validate complete pipeline correctness in parallel mode.
    assert (
        fc.clean_batch(
            texts,
            **ALL_OPTIONS,
            parallel=True,
        )
        == expected
    )

    # Release the reference output before collecting timings.
    del expected

    # Define standalone, individual-filter, combined-filter,
    # and complete pipeline benchmark configurations.
    methods = {
        "HTML standalone": lambda: [fc.remove_html(text) for text in texts],
        "Emoji standalone": lambda: [fc.remove_emojis(text) for text in texts],
        "HTML sequential": lambda: fc.clean_batch(
            texts,
            html=True,
            parallel=False,
        ),
        "HTML parallel": lambda: fc.clean_batch(
            texts,
            html=True,
            parallel=True,
        ),
        "Emoji sequential": lambda: fc.clean_batch(
            texts,
            emojis=True,
            parallel=False,
        ),
        "Emoji parallel": lambda: fc.clean_batch(
            texts,
            emojis=True,
            parallel=True,
        ),
        "HTML + emoji sequential": lambda: fc.clean_batch(
            texts,
            **HTML_EMOJI_OPTIONS,
            parallel=False,
        ),
        "HTML + emoji parallel": lambda: fc.clean_batch(
            texts,
            **HTML_EMOJI_OPTIONS,
            parallel=True,
        ),
        "13 filters sequential": lambda: fc.clean_batch(
            texts,
            **PREVIOUS_OPTIONS,
            parallel=False,
        ),
        "13 filters parallel": lambda: fc.clean_batch(
            texts,
            **PREVIOUS_OPTIONS,
            parallel=True,
        ),
        "15 filters sequential": lambda: fc.clean_batch(
            texts,
            **ALL_OPTIONS,
            parallel=False,
        ),
        "15 filters parallel": lambda: fc.clean_batch(
            texts,
            **ALL_OPTIONS,
            parallel=True,
        ),
    }

    print(f"\nDataset: {size:,} HTML strings")

    # Execute all configured methods and retain their timings.
    results = print_results(methods, size)

    # Calculate HTML-only parallel speedup.
    html_speedup = results["HTML sequential"] / results["HTML parallel"]

    # Calculate emoji-only parallel speedup.
    emoji_speedup = results["Emoji sequential"] / results["Emoji parallel"]

    # Calculate combined HTML and emoji parallel speedup.
    combined_speedup = (
        results["HTML + emoji sequential"] / results["HTML + emoji parallel"]
    )

    # Calculate parallel speedup for the complete pipeline.
    full_speedup = results["15 filters sequential"] / results["15 filters parallel"]

    # Calculate the relative execution time change after enabling
    # HTML and emoji removal in the existing 13-filter pipeline.
    processing_cost = (
        results["15 filters parallel"] / results["13 filters parallel"] - 1
    ) * 100

    print("\nPerformance summary:")

    print(f"HTML parallel speedup:       {html_speedup:.2f}x")

    print(f"Emoji parallel speedup:      {emoji_speedup:.2f}x")

    print(f"HTML + emoji speedup:        {combined_speedup:.2f}x")

    print(f"All 15 filters speedup:      {full_speedup:.2f}x")

    print(f"Net processing cost change:  {processing_cost:+.2f}%")


# ==========================================
# Plain-text fast-path benchmark
# ==========================================


def run_fast_path_benchmark(size):
    """Measure HTML and emoji fast-path overhead on plain text.

    Compares the previous 13-filter pipeline with the complete
    15-filter pipeline using ASCII input that contains neither
    HTML markup indicators nor Unicode emojis.

    Args:
        size (int): Number of plain-text strings to process.

    Returns:
        None: Benchmark results and relative fast-path overhead
            are printed to standard output.

    Raises:
        AssertionError: If enabling HTML and emoji removal
            changes the parallel pipeline output for the
            generated plain-text dataset.

    Correctness verification:
        The 13-filter and 15-filter parallel pipelines must
        produce identical outputs for the generated dataset.

        Sequential execution modes are benchmarked but are
        not independently compared during this verification.

    Notes:
        FastClean avoids HTML parsing when the input contains
        neither a less-than sign nor an ampersand.

        FastClean also avoids emoji grapheme segmentation and
        lookup for ASCII-only input.

        These optimizations allow HTML and emoji filters to
        be enabled without always performing their more
        expensive transformations.

        The benchmark measures the net end-to-end processing
        cost of enabling these filters when they are unnecessary.

        It does not isolate the execution cost of individual
        fast-path checks.

    Reported metrics:
        Sequential fast-path overhead:
            Percentage execution time difference between
            the 15-filter and 13-filter sequential pipelines.

        Parallel fast-path overhead:
            Percentage execution time difference between
            the 15-filter and 13-filter parallel pipelines.

        Positive values indicate increased execution time.
        Negative values indicate reduced execution time.

        Small differences may reflect measurement variability
        rather than a meaningful performance change.
    """
    # Generate ASCII input without HTML or emoji content.
    texts = generate_plain_dataset(size)

    # Obtain the output of the previous 13-filter pipeline.
    previous = fc.clean_batch(
        texts,
        **PREVIOUS_OPTIONS,
        parallel=True,
    )

    # Obtain the output with HTML and emoji removal enabled.
    current = fc.clean_batch(
        texts,
        **ALL_OPTIONS,
        parallel=True,
    )

    # Verify that enabling the additional filters does not
    # change the output for this plain-text dataset.
    assert previous == current

    # Release verification results before collecting timings.
    del previous, current

    # Compare both filter configurations in sequential
    # and parallel execution modes.
    methods = {
        "13 filters sequential": lambda: fc.clean_batch(
            texts,
            **PREVIOUS_OPTIONS,
            parallel=False,
        ),
        "15 filters sequential": lambda: fc.clean_batch(
            texts,
            **ALL_OPTIONS,
            parallel=False,
        ),
        "13 filters parallel": lambda: fc.clean_batch(
            texts,
            **PREVIOUS_OPTIONS,
            parallel=True,
        ),
        "15 filters parallel": lambda: fc.clean_batch(
            texts,
            **ALL_OPTIONS,
            parallel=True,
        ),
    }

    print(f"\nPlain-text fast-path benchmark: {size:,} strings")

    results = print_results(methods, size)

    # Calculate the relative sequential processing cost
    # of enabling the two additional filters.
    sequential_overhead = (
        results["15 filters sequential"] / results["13 filters sequential"] - 1
    ) * 100

    # Calculate the relative parallel processing cost
    # of enabling the two additional filters.
    parallel_overhead = (
        results["15 filters parallel"] / results["13 filters parallel"] - 1
    ) * 100

    print(f"\nSequential fast-path overhead: {sequential_overhead:+.2f}%")

    print(f"Parallel fast-path overhead:   {parallel_overhead:+.2f}%")


# ==========================================
# Entry point
# ==========================================


def main():
    """Execute the complete HTML and emoji benchmark suite.

    Prints benchmark configuration information before running
    HTML processing and plain-text fast-path workloads.

    Execution order:
        1. HTML and emoji benchmarks for every size in SIZES.
        2. Plain-text fast-path benchmark for 100,000 strings.
        3. Plain-text fast-path benchmark for 1,000,000 strings.

    Returns:
        None: Benchmark results are printed to standard output.

    Notes:
        Smaller datasets expose invocation, batching, and
        scheduling overhead.

        Larger datasets demonstrate sustained processing
        throughput and the potential benefits of parallel
        execution.

        The benchmark uses the existing FastClean thread
        configuration without modifying Rayon settings.

        Large HTML datasets may require substantial memory
        and execution time because multiple parsing and
        cleaning configurations are measured repeatedly.
    """
    print("FastClean HTML and Emoji Benchmark")
    print(f"Repetitions: {REPEATS}")
    print("Measurement: Median execution time")

    # Evaluate HTML and emoji processing across all
    # configured dataset sizes.
    for size in SIZES:
        run_benchmark(size)

    # Evaluate fast-path overhead on larger plain-text datasets.
    for size in [100_000, 1_000_000]:
        run_fast_path_benchmark(size)


if __name__ == "__main__":
    # Allow benchmark utilities to be imported without
    # automatically executing the complete benchmark suite.
    main()
