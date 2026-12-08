import gc
import platform
import re
import statistics
import time

import fastclean as fc

SIZES = [
    100,
    1_000,
    10_000,
    100_000,
    1_000_000,
]

REPEATS = 5
STANDALONE_LIMIT = 10_000


# ==========================================
# Regex configurations
# ==========================================


SINGLE_PATTERN = r"Order (\d+)"
SINGLE_REPLACEMENT = "ID-${1}"

PYTHON_SINGLE_PATTERN = re.compile(SINGLE_PATTERN)
PYTHON_SINGLE_REPLACEMENT = r"ID-\g<1>"


CUSTOM_RULES = [
    (r"Order (\d+)", "ID-${1}"),
    (r"Product [A-Z]+\d+", "Product ITEM"),
    (r"\s+", " "),
]


PYTHON_RULES = [
    (re.compile(r"Order (\d+)"), r"ID-\g<1>"),
    (re.compile(r"Product [A-Z]+\d+"), "Product ITEM"),
    (re.compile(r"\s+"), " "),
]


CORE_OPTIONS = {
    "urls": True,
    "emails": True,
    "punctuation": True,
    "numbers": True,
    "whitespace": True,
    "unicode": True,
    "lowercase": True,
}


ADVANCED_OPTIONS = {
    "accents": True,
    "control_chars": True,
    "mentions": True,
    "hashtags": True,
    "quotes": True,
    "dashes": True,
}


HTML_EMOJI_OPTIONS = {
    "html": True,
    "emojis": True,
}


ALL_OPTIONS = {
    **CORE_OPTIONS,
    **ADVANCED_OPTIONS,
    **HTML_EMOJI_OPTIONS,
}


FULL_PIPELINE_RULES = [
    (r"Order \d+", "Purchase"),
    (r"Product [A-Z]+\d+", "Item"),
    (r"Contact", "Support"),
]


# ==========================================
# Dataset generation
# ==========================================


def make_regex_dataset(size):
    return [f"Order {i}   Product ABC123" for i in range(size)]


def make_full_dataset(size):
    return [
        f"<p>“CAFÉ” — Order {i} 🌍</p>"
        "<p>Product ABC123</p>"
        "<p>Visit https://example.com</p>"
        "<p>Contact user@example.com</p>"
        "<span>@john #python 🚀</span>"
        for i in range(size)
    ]


def make_plain_dataset(size):
    return [
        f"  HELLO World! {i} Visit https://example.com Contact user@example.com  "
        for i in range(size)
    ]


# ==========================================
# Native Python implementations
# ==========================================


def python_single_regex(texts):
    return [
        PYTHON_SINGLE_PATTERN.sub(
            PYTHON_SINGLE_REPLACEMENT,
            text,
        )
        for text in texts
    ]


def python_multiple_rules(texts):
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
    throughput = size / elapsed

    print(f"{name:<38}{elapsed:>12.6f} s{throughput:>16,.0f} strings/s")


def print_speedup(label, baseline, optimized):
    print(f"{label:<38}{baseline / optimized:>12.2f}x")


def print_overhead(label, baseline, updated):
    overhead = ((updated - baseline) / baseline) * 100

    print(f"{label:<38}{overhead:>+11.2f}%")


def verify_indexed(result, size, expected):
    assert len(result) == size

    for index, text in enumerate(result):
        assert text == expected(index), f"Incorrect result at index {index}: {text!r}"


def verify_constant(result, size, expected):
    assert len(result) == size
    assert all(text == expected for text in result)


# ==========================================
# Benchmark 1: Single regex replacement
# ==========================================


def benchmark_single_regex(size):
    texts = make_regex_dataset(size)

    def verify(result):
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
    texts = make_regex_dataset(size)

    def verify(result):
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
    texts = make_full_dataset(size)

    def verify_builtin(result):
        verify_constant(
            result,
            size,
            "cafe order product abc visit contact",
        )

    def verify_custom(result):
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
    texts = make_plain_dataset(size)

    def verify(result):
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
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def main():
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
