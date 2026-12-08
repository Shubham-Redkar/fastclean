import re
import unicodedata
from statistics import median
from time import perf_counter

import fastclean as fc

URL_REGEX = re.compile(
    r"\b(?:https?://|www\.)[^\s<>]+",
    re.IGNORECASE,
)

EMAIL_REGEX = re.compile(
    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
    re.IGNORECASE,
)

OPTIONS = {
    "urls": True,
    "emails": True,
    "punctuation": True,
    "numbers": True,
    "lowercase": True,
    "whitespace": True,
    "unicode": True,
}


def python_clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = URL_REGEX.sub("", text)
    text = EMAIL_REGEX.sub("", text)

    text = "".join(
        c
        for c in text
        if not unicodedata.category(c).startswith("P") and not c.isnumeric()
    )

    text = text.lower()
    text = " ".join(text.split())

    return text


def benchmark(func, repeats=5):
    func()

    times = []

    for _ in range(repeats):
        start = perf_counter()
        result = func()
        elapsed = perf_counter() - start

        times.append(elapsed)
        del result

    return median(times)


def run(size):
    texts = [
        f"  HELLO World! {i} Visit https://example.com Contact user@example.com  "
        for i in range(size)
    ]

    methods = {
        "Native Python": lambda: [python_clean(t) for t in texts],
        "FastClean individual": lambda: [fc.clean(t, **OPTIONS) for t in texts],
        "FastClean sequential": lambda: fc.clean_batch(
            texts, parallel=False, **OPTIONS
        ),
        "FastClean parallel": lambda: fc.clean_batch(texts, parallel=True, **OPTIONS),
    }

    # Verify equivalent output before benchmarking.
    expected = methods["Native Python"]()

    for name, func in methods.items():
        assert func() == expected, f"Output mismatch: {name}"

    del expected

    results = {name: benchmark(func) for name, func in methods.items()}

    baseline = results["Native Python"]

    print(f"\nDataset: {size:,} strings")
    print("-" * 72)

    print(f"{'Method':<25}{'Time (s)':>12}{'Speedup':>12}{'Strings/sec':>18}")

    print("-" * 72)

    for name, elapsed in results.items():
        print(
            f"{name:<25}"
            f"{elapsed:>12.6f}"
            f"{baseline / elapsed:>11.2f}x"
            f"{size / elapsed:>18,.0f}"
        )


if __name__ == "__main__":
    for size in [
        100,
        1_000,
        10_000,
        100_000,
        1_000_000,
    ]:
        run(size)
