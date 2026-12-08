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

ALL_OPTIONS = {
    **CORE_OPTIONS,
    **ADVANCED_OPTIONS,
}

SIZES = [100, 1_000, 10_000, 100_000, 1_000_000]
REPEATS = 5


def generate_dataset(size):
    return [
        f"  “CAFÉ” — Hello\x00 World! {i} "
        "Visit https://example.com "
        "Contact user@example.com "
        "@john #python #rust  "
        for i in range(size)
    ]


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


def run_benchmark(size):
    texts = generate_dataset(size)

    # Verify correctness before benchmarking.
    expected = ["cafe hello world visit contact"] * size

    assert fc.clean_batch(texts, **ALL_OPTIONS, parallel=False) == expected

    assert fc.clean_batch(texts, **ALL_OPTIONS, parallel=True) == expected

    del expected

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

    print(f"\nDataset: {size:,} strings")
    print("-" * 70)

    print(f"{'Method':<28}{'Time (s)':>12}{'Strings/sec':>20}")

    print("-" * 70)

    results = {}

    for name, func in methods.items():
        elapsed = benchmark(func)
        results[name] = elapsed
        throughput = size / elapsed

        print(f"{name:<28}{elapsed:>12.6f}{throughput:>20,.0f}")

    speedup = results["All filters sequential"] / results["All filters parallel"]

    overhead = (results["All filters parallel"] / results["Core parallel"] - 1) * 100

    print(f"\nAll filters parallel speedup: {speedup:.2f}x")
    print(f"Additional processing cost: {overhead:.2f}%")


def main():
    print("FastClean Advanced Filter Benchmark")
    print(f"Repetitions: {REPEATS}")
    print("Measurement: Median execution time")

    for size in SIZES:
        run_benchmark(size)


if __name__ == "__main__":
    main()
