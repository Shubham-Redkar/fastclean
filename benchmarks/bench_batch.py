from statistics import median
from time import perf_counter

import fastclean as fc

OPTIONS = {
    "urls": True,
    "emails": True,
    "punctuation": True,
    "numbers": True,
    "lowercase": True,
    "whitespace": True,
    "unicode": True,
}


def benchmark(func, repeats=5):
    # Warm up
    func()

    times = []

    for _ in range(repeats):
        start = perf_counter()
        func()
        times.append(perf_counter() - start)

    return median(times)


def run(size):
    texts = [
        f"  HELLO World! {i} Visit https://example.com Contact user@example.com  "
        for i in range(size)
    ]

    individual = benchmark(lambda: [fc.clean(t, **OPTIONS) for t in texts])

    sequential = benchmark(lambda: fc.clean_batch(texts, parallel=False, **OPTIONS))

    parallel = benchmark(lambda: fc.clean_batch(texts, parallel=True, **OPTIONS))

    print(f"\nDataset: {size:,} strings")
    print("-" * 45)
    print(f"Individual:  {individual:.6f} s")
    print(f"Sequential:  {sequential:.6f} s")
    print(f"Parallel:    {parallel:.6f} s")

    print(f"Parallel speedup: {sequential / parallel:.2f}x")

    print(f"Overall speedup: {individual / parallel:.2f}x")

    print(f"Throughput: {size / parallel:,.0f} strings/sec")


if __name__ == "__main__":
    for size in [100, 1_000, 10_000, 100_000, 1_000_000]:
        run(size)
