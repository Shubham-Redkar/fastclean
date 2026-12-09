# FastClean

FastClean is a Rust-powered Python library for efficient
text cleaning, normalization, and custom regex transformations.

It provides individual text filters, configurable cleaning
pipelines, parallel batch processing, and a reusable Cleaner
class for repeated cleaning workloads.

Current version: **0.1.0**

## Features

- 15 built-in text cleaning filters.
- Configurable single-string cleaning pipelines.
- Sequential and parallel batch processing.
- Unicode normalization and accent stripping.
- HTML and emoji removal.
- Custom regex removal and replacement.
- Ordered custom regex transformations.
- Reusable Cleaner with precompiled regex rules.
- Input ordering preserved during batch processing.
- Python GIL released during batch processing.

## Installation

Install FastClean from PyPI using pip:

```bash
pip install fastclean-rs
```

Or add it to a project using uv:

```bash
uv add fastclean-rs
```

The distribution name is `fastclean-rs`, while the Python
import name remains `fastclean`:

```python
import fastclean as fc
```

FastClean has no Python runtime dependencies.
Rust is not required when installing a precompiled wheel.

## Development installation

FastClean uses Rust, PyO3, and Maturin.

Install Rust 1.88.0 or newer and CPython 3.12 before
following the development instructions below.

CPython 3.12 is the primary development interpreter.
Rust is required when building FastClean from source,
but is not required when installing a precompiled wheel.

To build and install FastClean from the project directory:

```bash
python3.12 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade "pip>=25.1"
python -m pip install "maturin>=1.16,<2.0" "pytest>=8.3.5"

maturin develop --release --locked
```

## Compatibility

FastClean v0.1.0 targets standard CPython 3.10 through 3.14.
The package metadata requires Python 3.10 or newer.

### Python compatibility

All 627 regression tests passed independently under each
of the following Python versions on Linux x86_64
(Ubuntu under WSL2).

| Python version | Regression tests | Status |
|---|---|---|
| CPython 3.10.20 | 627/627 | Verified |
| CPython 3.11.15 | 627/627 | Verified |
| CPython 3.12.13 | 627/627 | Verified |
| CPython 3.13.14 | 627/627 | Verified |
| CPython 3.14.6 | 627/627 | Verified |

Python 3.10 compatibility is retained for existing
environments despite its upstream end-of-life status.
Users are encouraged to use a Python version that
continues to receive upstream security updates.

Python versions newer than 3.14 have not been verified.

### Rust compatibility

The minimum supported Rust version (MSRV) is 1.88.0
for the current locked dependency graph.

Rust 1.88.0 successfully completed a locked compilation
check, release wheel build, and all 627 regression tests
under CPython 3.12 on Linux x86_64.

Rust 1.85.0 is insufficient because the scraper dependency
uses let chains, which were stabilized in Rust 1.88.0.

Development and historical performance validation use
the stable Rust toolchain.

Release wheel builds are configured to use Rust 1.99.1
to match the bundled Rust standard library notices.
Regular CI continues to test stable Rust and the MSRV.

### Platform compatibility

| Platform | Architecture | Validation status |
|---|---|---|
| Linux | x86_64 | Verified |
| Windows | x86_64 | Verified |
| macOS | ARM64 | Verified |
| macOS | x86_64 | Verified |

Cross-platform CI passed for all 20 combinations of
the four supported platforms and CPython 3.10 through 3.14.

Distribution builds target manylinux_2_28_x86_64,
Windows x86_64, macOS ARM64, and macOS x86_64.

Local Linux compatibility wheels target
manylinux_2_34_x86_64.

The distribution build workflow has successfully produced
20 platform-specific wheels and one source distribution.
Final release artifacts remain subject to validation.

PyPy, GraalPy, free-threaded CPython, and additional
architectures have not yet been independently verified.

FastClean currently uses version-specific Python wheels
rather than the stable Python ABI (abi3).

## Quick start

```python
import fastclean as fc

result = fc.clean(
    "  HELLO World! 123  ",
    lowercase=True,
    punctuation=True,
    numbers=True,
    whitespace=True,
)

print(result)
# hello world
```

All built-in filters are disabled by default.
Enable only the transformations required by your application.

## Individual text filters

Each function accepts a string and returns a cleaned string.

| Function | Description |
| --- | --- |
| `remove_urls(text)` | Remove URLs |
| `remove_emails(text)` | Remove email addresses |
| `remove_punctuation(text)` | Remove punctuation |
| `remove_numbers(text)` | Remove numeric characters |
| `normalize_whitespace(text)` | Normalize whitespace |
| `normalize_unicode(text)` | Normalize Unicode text |
| `lowercase(text)` | Convert text to lowercase |
| `strip_accents(text)` | Strip accents |
| `remove_control_chars(text)` | Remove control characters |
| `remove_mentions(text)` | Remove mentions |
| `remove_hashtags(text)` | Remove hashtags |
| `normalize_quotes(text)` | Normalize quotation marks |
| `normalize_dashes(text)` | Normalize dash characters |
| `remove_html(text)` | Remove HTML markup |
| `remove_emojis(text)` | Remove emojis |

Example:

```python
import fastclean as fc

assert fc.lowercase("HELLO") == "hello"
assert fc.strip_accents("café") == "cafe"
assert fc.normalize_whitespace("  hello   world  ") == "hello world"
```

## Functional cleaning pipeline

Use `clean()` to combine multiple transformations
in a single operation.

```python
result = fc.clean(
    "  HELLO World! 123  ",
    lowercase=True,
    punctuation=True,
    numbers=True,
    whitespace=True,
)
```

### Configuration options

The following options are supported by `clean()`,
`clean_batch()`, and the `Cleaner` constructor.

| Option | Default |
| --- | --- |
| `urls` | `False` |
| `emails` | `False` |
| `punctuation` | `False` |
| `numbers` | `False` |
| `whitespace` | `False` |
| `unicode` | `False` |
| `lowercase` | `False` |
| `accents` | `False` |
| `control_chars` | `False` |
| `mentions` | `False` |
| `hashtags` | `False` |
| `quotes` | `False` |
| `dashes` | `False` |
| `html` | `False` |
| `emojis` | `False` |
| `custom_regex` | `None` |

Configuration options are keyword-only.

### Pipeline execution order

Enabled transformations execute in a fixed order,
regardless of the order of keyword arguments:

1. HTML removal.
2. Unicode normalization.
3. Control character removal.
4. Emoji removal.
5. URL removal.
6. Email removal.
7. Mention removal.
8. Hashtag removal.
9. Accent stripping.
10. Quote normalization.
11. Dash normalization.
12. Custom regex transformations.
13. Punctuation and number removal.
14. Lowercase conversion.
15. Whitespace normalization.

Custom regex rules execute in the order supplied.

Punctuation and number removal share a combined
processing stage when either option is enabled.

## Batch cleaning

Use `clean_batch()` to process multiple strings.

```python
texts = [
    "  HELLO World! 123  ",
    "  GOOD Morning! 456  ",
]

results = fc.clean_batch(
    texts,
    lowercase=True,
    punctuation=True,
    numbers=True,
    whitespace=True,
    parallel=True,
)

assert results == ["hello world", "good morning"]
```

Batch functions:

- Return a list of cleaned strings.
- Preserve input ordering.
- Release the Python GIL during processing.
- Use Rayon for parallel execution.
- Automatically process batches smaller than
  1,024 strings sequentially.

Set `parallel=False` to explicitly request sequential
processing, regardless of batch size.

## Custom regex transformations

FastClean supports custom regular expressions through
the Rust regex engine.

### Standalone regex functions

```python
import fastclean as fc

assert fc.remove_regex(
    "Order 123",
    r"\d+",
) == "Order "

assert fc.replace_regex(
    "Order 123",
    r"Order (\d+)",
    "ID-${1}",
) == "ID-123"
```

### Batch regex functions

```python
texts = ["Order 123", "Order 456"]

results = fc.replace_regex_batch(
    texts,
    r"Order (\d+)",
    "ID-${1}",
    parallel=True,
)

assert results == ["ID-123", "ID-456"]
```

Available functions:

```text
remove_regex(text, pattern)
replace_regex(text, pattern, replacement)
remove_regex_batch(texts, pattern, *, parallel=True)
replace_regex_batch(texts, pattern, replacement, *, parallel=True)
```

Batch regex functions compile the pattern once per
invocation and reuse it across the entire batch.

### Custom regex in cleaning pipelines

Supply a list of `(pattern, replacement)` pairs
using the `custom_regex` option.

```python
rules = [
    (r"Order (\d+)", "ID-${1}"),
    (r"\s+", " "),
]

result = fc.clean(
    "Order 123   confirmed",
    custom_regex=rules,
    lowercase=True,
    whitespace=True,
)

assert result == "id-123 confirmed"
```

Use an empty replacement string to remove matches.

Regex replacements support Rust-style capture group
expansion, such as `${1}`.

The Rust regex engine does not support every feature
of Python's `re` module, including look-around
assertions and pattern backreferences.

Invalid regex patterns raise `ValueError`.
Invalid pipeline patterns include the failing
custom rule index in the error message.

## Reusable Cleaner

Use `Cleaner` when the same cleaning configuration
will be applied repeatedly.

```python
import fastclean as fc

cleaner = fc.Cleaner(
    lowercase=True,
    whitespace=True,
    custom_regex=[
        (r"Order (\d+)", "ID-${1}"),
    ],
)

assert cleaner.clean("Order 123") == "id-123"
assert cleaner.clean("Order 456") == "id-456"
```

The Cleaner constructor accepts the same 15 built-in
filter options and optional custom regex rules as
the functional cleaning pipeline.

### Single-string cleaning

```python
result = cleaner.clean("Order 789")

assert result == "id-789"
```

### Batch cleaning

```python
texts = ["Order 123", "Order 456"]

results = cleaner.clean_batch(
    texts,
    parallel=True,
)

assert results == ["id-123", "id-456"]
```

Sequential processing is also supported:

```python
results = cleaner.clean_batch(
    texts,
    parallel=False,
)
```

### Configuration reuse

Cleaner instances have immutable configuration.

Custom regex rules are compiled during construction
and reused across subsequent calls to `clean()` and
`clean_batch()`.

The stored configuration is passed by reference to
the existing Rust cleaning pipeline without cloning
the configuration for each invocation.

Create a new Cleaner instance when a different
configuration is required.

Invalid regex patterns raise `ValueError` during
Cleaner construction.

### Choosing an API

| Workload | Recommended API |
| --- | --- |
| One individual transformation | Standalone filter |
| One configurable cleaning operation | `clean()` |
| One batch of strings | `clean_batch()` |
| Repeated cleaning with the same options | `Cleaner` |
| Repeated custom regex transformations | `Cleaner` |
| Repeated batches with the same configuration | `Cleaner` |

## Type hints and IDE support

FastClean ships complete Python type stubs for all 21 public
functions, the `Cleaner` constructor, and both `Cleaner` methods.

The distributed package includes a `py.typed` marker following
PEP 561, allowing compatible IDEs and static type checkers to
discover the bundled type annotations automatically.

Typing support includes:

- Function signatures and return types.
- Keyword-only configuration options.
- Batch input and output types.
- Custom regex rule types.
- Reusable `Cleaner` configuration and methods.
- IDE autocomplete and static error detection.

### Typed usage

```python
import fastclean as fc

text: str = fc.clean(
    "  HELLO World!  ",
    lowercase=True,
    punctuation=True,
    whitespace=True,
)

texts: list[str] = fc.clean_batch(
    ["HELLO", "WORLD"],
    lowercase=True,
)

cleaner = fc.Cleaner(
    lowercase=True,
    whitespace=True,
    custom_regex=[(r"\d+", "NUMBER")],
)

result: str = cleaner.clean("Order 123")

results: list[str] = cleaner.clean_batch(
    ("Order 123", "Order 456"),
)
```

### Static type checking

FastClean's type declarations have been validated using mypy
in strict mode under CPython 3.12.

For example, a static type checker can detect invalid argument
types, unsupported configuration options, and incorrect
positional arguments before execution.

The type stubs are maintained in `fastclean.pyi` at the project
root. Maturin automatically packages them as
`fastclean/__init__.pyi` and generates the `py.typed` marker.

Typing support introduces no additional runtime dependencies,
Python execution layers, or changes to the Rust cleaning engine.

## Performance

Reusable Cleaner instances avoid repeated custom
regex compilation and configuration construction.

Measured development benchmark results include:

| Workload | Measured Cleaner speedup |
| --- | ---: |
| Built-in individual cleaning | 1.31x |
| Single regex individual cleaning | 158.28x |
| Multiple regex individual cleaning | 207.99x |
| Repeated small regex batches | 3.44x |
| Large sequential regex batch | Approximately 1.00x |
| Large parallel regex batch | 1.10x |

These results describe specific benchmark workloads,
not guaranteed speedups for arbitrary input.

Cleaner construction is measured separately and excluded
from the repeated-cleaning timings. The largest speedups
come from avoiding repeated regex compilation.

Controlled eight-thread comparisons against Phase 8
measured the following execution-time changes for a
one-million-string built-in parallel workload:

- Phase 9 functional API: 0.84% faster than Phase 8.
- Cleaner: 0.47% slower than Phase 8.
- Cleaner: 1.32% slower than the Phase 9 functional API.

These controlled comparisons remained within the 5%
relative performance regression threshold.

Default-thread comparisons measured an 8.53% functional
API slowdown relative to Phase 8. This exceeded the 5%
threshold and remains unresolved.

Neither implementation reproduced the historical absolute
performance threshold of 0.44003295 seconds.
The controlled relative comparison was accepted with
these performance exceptions explicitly documented.

See [detailed performance results](docs/performance.md)
for benchmark methodology, measurements, and limitations.

## Running benchmarks

Build the optimized extension before benchmarking:

```bash
maturin develop --release --locked
```

Run the batch, custom regex, and Cleaner benchmarks:

```bash
python benchmarks/bench_batch.py
python benchmarks/bench_custom_regex.py
python benchmarks/bench_cleaner.py
```

Benchmark results depend on hardware, input data,
thread scheduling, and system load.

## Running tests

```bash
python -m pytest -q
```

Final Phase 9 validation completed successfully after
the implementation and documentation updates.

| Validation | Result |
|---|---|
| Existing tests | 484 passed |
| New Cleaner tests | 143 passed |
| Total tests | 627 passed |
| Test failures | 0 |
| Test execution time | 1.88 seconds |
| Release build | Passed |
| Rust formatting | Passed |
| Strict Clippy warnings | 0 |
| Rustdoc warnings | 0 |
| Existing Python source equivalence | 15/15 |
| Python syntax validation | 17/17 |
| Public function documentation | 21/21 |
| Cleaner documentation | 3/3 |
| Direct Rust dependencies | 8 |
| New dependencies | 0 |

These results were recorded using CPython 3.12.13
and Maturin 1.16.0 on Ubuntu under WSL2.

## Rust code quality checks

```bash
cargo fmt --all -- --check

PYO3_PYTHON="$PWD/.venv/bin/python" \
    cargo clippy --locked --all-targets -- -D warnings

git diff --check
```

## Implementation

FastClean is implemented in Rust and exposed to
Python through PyO3.

The cleaning pipeline uses allocation reuse,
copy-on-write processing, and specialized paths
for workloads with and without custom regex rules.

Parallel batch processing is implemented using Rayon.

The reusable Cleaner class shares the same internal
cleaning pipeline as the existing functional API.

## License

FastClean's own source code is licensed under the MIT License.

Copyright (c) 2026 Shubham Redkar.

See the [LICENSE](LICENSE) file for the complete license text.

Third-party dependencies remain subject to their respective
licenses and applicable distribution requirements.

Distribution metadata uses a composite SPDX license expression
to account for applicable bundled third-party components.
FastClean's original source code remains MIT-licensed.

Third-party licensing resources:

- [Third-party license notices](THIRD_PARTY_LICENSES.txt)
- [MPL-2.0 source archives](third_party/mpl_sources/)
- [Rust standard library copyright notices](third_party/rust/COPYRIGHT-library.html)
- [Rust toolchain provenance](third_party/rust/TOOLCHAIN.txt)

The source archives correspond to the exact locked versions
of the MPL-2.0 dependencies and are distributed unmodified.
