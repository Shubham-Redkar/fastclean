import statistics
import time

import fastclean as fc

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

PREVIOUS_OPTIONS = {
    **CORE_OPTIONS,
    **ADVANCED_OPTIONS,
}

ALL_OPTIONS = {
    **PREVIOUS_OPTIONS,
    **HTML_EMOJI_OPTIONS,
}

SIZES = [
    100,
    1_000,
    10_000,
    100_000,
    1_000_000,
]

REPEATS = 5


# ==========================================
# Dataset generation
# ==========================================


def generate_dataset(size):
    return [
        f"<div><p>“CAFÉ” — Hello 🌍 World! {i}</p>"
        "<p>Visit https://example.com</p>"
        "<p>Contact user@example.com</p>"
        "<span>@john #python #rust 🚀</span>"
        "<script>ignored()</script></div>"
        for i in range(size)
    ]


def generate_plain_dataset(size):
    return [
        f"  HELLO World! {i} Visit https://example.com Contact user@example.com  "
        for i in range(size)
    ]


# ==========================================
# Benchmark utility
# ==========================================


def benchmark(func):
    # Warm-up
    func()

    timings = []

    for _ in range(REPEATS):
        start = time.perf_counter()

        result = func()

        elapsed = time.perf_counter() - start
        timings.append(elapsed)

        del result

    return statistics.median(timings)


def print_results(methods, size):
    print("-" * 76)

    print(f"{'Method':<34}{'Time (s)':>14}{'Strings/sec':>20}")

    print("-" * 76)

    results = {}

    for name, func in methods.items():
        elapsed = benchmark(func)
        results[name] = elapsed

        throughput = size / elapsed

        print(f"{name:<34}{elapsed:>14.6f}{throughput:>20,.0f}")

    return results


# ==========================================
# HTML and emoji benchmark
# ==========================================


def run_benchmark(size):
    texts = generate_dataset(size)

    # Validate complete pipeline correctness.
    expected = ["cafe hello world visit contact"] * size

    assert (
        fc.clean_batch(
            texts,
            **ALL_OPTIONS,
            parallel=False,
        )
        == expected
    )

    assert (
        fc.clean_batch(
            texts,
            **ALL_OPTIONS,
            parallel=True,
        )
        == expected
    )

    del expected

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

    results = print_results(methods, size)

    html_speedup = results["HTML sequential"] / results["HTML parallel"]

    emoji_speedup = results["Emoji sequential"] / results["Emoji parallel"]

    combined_speedup = (
        results["HTML + emoji sequential"] / results["HTML + emoji parallel"]
    )

    full_speedup = results["15 filters sequential"] / results["15 filters parallel"]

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
    texts = generate_plain_dataset(size)

    previous = fc.clean_batch(
        texts,
        **PREVIOUS_OPTIONS,
        parallel=True,
    )

    current = fc.clean_batch(
        texts,
        **ALL_OPTIONS,
        parallel=True,
    )

    assert previous == current

    del previous, current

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

    sequential_overhead = (
        results["15 filters sequential"] / results["13 filters sequential"] - 1
    ) * 100

    parallel_overhead = (
        results["15 filters parallel"] / results["13 filters parallel"] - 1
    ) * 100

    print(f"\nSequential fast-path overhead: {sequential_overhead:+.2f}%")

    print(f"Parallel fast-path overhead:   {parallel_overhead:+.2f}%")


# ==========================================
# Entry point
# ==========================================


def main():
    print("FastClean HTML and Emoji Benchmark")
    print(f"Repetitions: {REPEATS}")
    print("Measurement: Median execution time")

    for size in SIZES:
        run_benchmark(size)

    for size in [100_000, 1_000_000]:
        run_fast_path_benchmark(size)


if __name__ == "__main__":
    main()
