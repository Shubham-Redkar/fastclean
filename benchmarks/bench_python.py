"""Benchmark FastClean against an equivalent native Python pipeline.

This benchmark compares four text cleaning approaches:

    1. Native Python using standard library operations.
    2. FastClean individual string processing.
    3. FastClean sequential batch processing.
    4. FastClean parallel batch processing.

All implementations use equivalent cleaning configurations and
process the same generated dataset.

Output equivalence is verified before timing to ensure that
performance comparisons are based on equivalent results.

Benchmark methodology:
    - One untimed warm-up invocation per method.
    - Five timed invocations by default.
    - Median execution time reported.
    - Dataset generation excluded from timing.
    - Result destruction excluded from timing.
    - Speedup calculated relative to native Python.
    - Throughput reported in strings per second.

Dataset sizes range from 100 to 1,000,000 strings.

Results depend on hardware, available memory, CPU scheduling,
Python version, Rust build configuration, and system workload.

Run this benchmark using a release build of FastClean.
"""

import re
import unicodedata
from statistics import median
from time import perf_counter

import fastclean as fc

# ==========================================
# Native Python regex configuration
# ==========================================

# Match HTTP, HTTPS, and www-prefixed URLs.
# Compile once to avoid repeated pattern compilation during timing.
URL_REGEX = re.compile(
    r"\b(?:https?://|www\.)[^\s<>]+",
    re.IGNORECASE,
)

# Match common email address formats using a pattern equivalent
# to the built-in FastClean email removal expression.
EMAIL_REGEX = re.compile(
    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
    re.IGNORECASE,
)


# ==========================================
# Shared cleaning configuration
# ==========================================

# Enable the same seven built-in transformations for every
# FastClean implementation.
#
# All other filters remain disabled by default.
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
# Native Python reference implementation
# ==========================================


def python_clean(text: str) -> str:
    """Clean a string using Python standard library operations.

    Implements a reference cleaning pipeline corresponding to
    the selected FastClean configuration.

    Transformations execute in the following order:

        1. NFC Unicode normalization.
        2. URL removal.
        3. Email address removal.
        4. Unicode punctuation and numeric character removal.
        5. Lowercase conversion.
        6. Whitespace normalization.

    Args:
        text (str): Input string to clean.

    Returns:
        str: Text after all configured transformations.

    Notes:
        Regular expressions are compiled at module initialization
        and reused across subsequent function calls.

        Punctuation and numeric character removal are combined
        into a single character traversal.

        This implementation serves as the native Python
        performance baseline. Output equivalence is checked
        against FastClean for each generated benchmark dataset.

        Differences between Python and Rust Unicode or regex
        implementations may exist for inputs outside these
        benchmark datasets.
    """
    # Normalize canonically equivalent Unicode representations.
    text = unicodedata.normalize("NFC", text)

    # Remove recognized URLs and email addresses using
    # previously compiled regular expressions.
    text = URL_REGEX.sub("", text)
    text = EMAIL_REGEX.sub("", text)

    # Remove Unicode punctuation and numeric characters
    # in a single traversal.
    text = "".join(
        c
        for c in text
        if not unicodedata.category(c).startswith("P") and not c.isnumeric()
    )

    # Apply Unicode-aware lowercase conversion.
    text = text.lower()

    # Collapse consecutive whitespace into single spaces
    # and remove leading and trailing whitespace.
    text = " ".join(text.split())

    return text


# ==========================================
# Benchmark timing utility
# ==========================================


def benchmark(func, repeats=5):
    """Measure the median execution time of a callable.

    Performs one untimed warm-up invocation followed by the
    requested number of timed invocations.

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

        Each result is retained until the elapsed time has
        been recorded, excluding result destruction from
        the measured interval.

        Median timing reduces sensitivity to individual
        unusually slow or fast measurements but does not
        eliminate system-level performance variability.
    """
    # Warm up the implementation before collecting measurements.
    func()

    times = []

    for _ in range(repeats):
        start = perf_counter()

        result = func()

        elapsed = perf_counter() - start

        times.append(elapsed)

        # Release the result outside the measured interval.
        del result

    return median(times)


# ==========================================
# Dataset benchmark runner
# ==========================================


def run(size):
    """Benchmark all cleaning implementations for one dataset size.

    Generates a deterministic collection of strings containing
    uppercase text, punctuation, numeric identifiers, URLs,
    email addresses, and redundant whitespace.

    Args:
        size (int): Number of input strings to generate.

    Returns:
        None: Benchmark results are printed to standard output.

    Raises:
        AssertionError: If any implementation produces output
            different from the native Python reference.

    Notes:
        All implementations process the same input collection.

        Dataset generation and correctness verification are
        performed outside the measured execution intervals.

        Reported metrics include:

        - Median execution time in seconds.
        - Speedup relative to the native Python implementation.
        - Processing throughput in strings per second.

        FastClean parallel processing is requested explicitly.
        Batches below FastClean's internal parallel threshold
        are processed sequentially.
    """
    # Generate the dataset before timing any implementation.
    texts = [
        f"  HELLO World! {i} Visit https://example.com Contact user@example.com  "
        for i in range(size)
    ]

    # Define equivalent processing methods using the same
    # input dataset and cleaning configuration.
    methods = {
        "Native Python": lambda: [python_clean(t) for t in texts],
        "FastClean individual": lambda: [fc.clean(t, **OPTIONS) for t in texts],
        "FastClean sequential": lambda: fc.clean_batch(
            texts, parallel=False, **OPTIONS
        ),
        "FastClean parallel": lambda: fc.clean_batch(texts, parallel=True, **OPTIONS),
    }

    # Generate the native Python reference output.
    expected = methods["Native Python"]()

    # Verify complete output equivalence before benchmarking.
    # This also checks that batch operations preserve input order.
    for name, func in methods.items():
        assert func() == expected, f"Output mismatch: {name}"

    # Release the reference output before collecting timings
    # to avoid retaining an unnecessary large result collection.
    del expected

    # Measure the median execution time of each implementation.
    results = {name: benchmark(func) for name, func in methods.items()}

    # Use native Python as the speedup reference.
    baseline = results["Native Python"]

    # Print the dataset size and formatted benchmark table.
    print(f"\nDataset: {size:,} strings")
    print("-" * 72)

    print(f"{'Method':<25}{'Time (s)':>12}{'Speedup':>12}{'Strings/sec':>18}")

    print("-" * 72)

    for name, elapsed in results.items():
        # Speedup = baseline execution time / method execution time.
        # Throughput = number of strings / execution time.
        print(
            f"{name:<25}"
            f"{elapsed:>12.6f}"
            f"{baseline / elapsed:>11.2f}x"
            f"{size / elapsed:>18,.0f}"
        )


# ==========================================
# Benchmark entry point
# ==========================================

if __name__ == "__main__":
    # Evaluate performance across progressively larger workloads.
    #
    # Smaller datasets expose invocation and scheduling overhead,
    # while larger datasets demonstrate sustained batch throughput.
    #
    # The main guard allows benchmark utilities to be imported
    # without automatically executing the full benchmark suite.
    for size in [
        100,
        1_000,
        10_000,
        100_000,
        1_000_000,
    ]:
        run(size)
