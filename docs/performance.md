# FastClean Performance

## Overview

This document records the performance evaluation of FastClean
v0.1.0 during Phase 9, which introduced the reusable Cleaner
class.

The primary performance objectives were:

- Avoid repeated custom regex compilation.
- Reuse immutable cleaning configuration.
- Preserve the existing optimized cleaning pipeline.
- Maintain sequential and parallel batch correctness.
- Limit built-in workload performance regressions to 5%.
- Demonstrate measurable benefits for repeated cleaning.

All measurements describe specific development workloads.
They are not universal performance guarantees.

## Benchmark environment

| Component | Configuration |
| --- | --- |
| Operating system | Ubuntu under WSL2 |
| Processor | AMD Ryzen 7 170 |
| Physical cores | 8 |
| Logical processors | 16 |
| Threads per core | 2 |
| Python | CPython 3.12 |
| Rust | 1.99.1 |
| LLVM | 23.1.1 |
| Architecture | x86_64-unknown-linux-gnu |
| Build configuration | Release |
| Parallel processing | Rayon |
| Historical baseline commit | 7e84fbc |

Cassandra was stopped before the controlled performance
evaluation to reduce unrelated memory pressure.

The benchmark environment was not a dedicated bare-metal
performance testing system.

WSL2 virtualization, operating system scheduling, memory
pressure, and other system activity may influence results.

## Benchmark methodology

The Cleaner benchmark is implemented in:

    benchmarks/bench_cleaner.py

The benchmark compares the functional cleaning API with
reusable Cleaner instances using equivalent configurations
and identical input datasets.

The methodology includes:

- Release-mode extension builds.
- Five timed repetitions per workload.
- Median execution time reporting.
- Warm-up executions.
- Full output equivalence checks before timed measurements.
- Alternating functional and reusable API measurement order.
- Garbage collection outside timed sections.
- Result destruction outside timed sections.
- Separate Cleaner constructor measurements.

Cleaner construction is excluded from repeated-cleaning
measurements because those workloads represent reuse of
an existing instance.

The historical batch benchmark uses a different timing
methodology that includes result destruction.

Historical regression diagnostics therefore use the
original batch benchmark methodology rather than directly
comparing incompatible timing measurements.

## Cleaner construction cost

Constructor measurements use 1,000 constructions per
timed repetition.

| Configuration | Median time per construction |
| --- | ---: |
| Built-in filters | 0.41 us |
| Single custom regex | 111.08 us |
| Multiple custom regex rules | 157.70 us |

Custom regex compilation increases construction cost.

Reusable Cleaner instances amortize this cost across
subsequent cleaning operations.

## Repeated cleaning performance

### Individual string processing

| Workload | Strings | Functional (s) | Cleaner (s) | Speedup |
| --- | ---: | ---: | ---: | ---: |
| Built-in filters | 100,000 | 0.430580 | 0.329368 | 1.31x |
| Single custom regex | 10,000 | 0.990962 | 0.006261 | 158.28x |
| Multiple custom regex rules | 10,000 | 2.084272 | 0.010021 | 207.99x |

Execution-time changes:

| Workload | Cleaner time change |
| --- | ---: |
| Built-in filters | -23.51% |
| Single custom regex | -99.37% |
| Multiple custom regex rules | -99.52% |

Negative percentages indicate reduced execution time.

The largest improvements occur when individual functional
cleaning calls would otherwise repeatedly compile the
same custom regex patterns.

### Repeated small batches

The repeated small-batch workload processes 100 batches
containing 100 strings each.

Sequential execution is explicitly requested.

| API | Median time (s) |
| --- | ---: |
| Functional clean_batch | 0.042987 |
| Cleaner.clean_batch | 0.012498 |

Measured speedup: 3.44x.

Execution-time reduction: 70.93%.

The functional API compiles custom regex rules once per
batch invocation, whereas Cleaner reuses the compiled
rules across all batch invocations.

### Large regex batches

Each workload processes 100,000 strings.

| Execution mode | Functional (s) | Cleaner (s) | Speedup |
| --- | ---: | ---: | ---: |
| Sequential | 0.099951 | 0.100237 | Approximately 1.00x |
| Parallel | 0.049076 | 0.044493 | 1.10x |

The sequential Cleaner workload was 0.29% slower.

The parallel Cleaner workload was 9.34% faster.

Large individual batch invocations already amortize
regex compilation across many input strings.

Consequently, Cleaner reuse provides less benefit for
a single large batch than for repeated individual
operations or repeated small batches.

## Built-in performance regression evaluation

### Historical reference

The Phase 8 controlled parallel benchmark recorded:

    0.434268 seconds

A 5% increase over this measurement gives:

    0.4559814 seconds

The previously established historical absolute limit was:

    0.44003295 seconds

These are distinct reference thresholds and must not
be treated as interchangeable.

### Initial Phase 9 benchmark

The initial one-million-string built-in parallel workload
produced the following results:

| API | Median time (s) |
| --- | ---: |
| Phase 9 functional API | 0.540308 |
| Cleaner | 0.579070 |

Cleaner execution time was 7.17% higher than the
functional API measurement.

The functional API measurement was 24.42% higher than
the historical Phase 8 reference.

Both historical performance screens required further
investigation.

### Focused confirmation

Two additional comparisons used the original batch
benchmark timing methodology.

Both APIs processed the same one-million-string dataset,
and full output equivalence was verified.

| Round | Functional (s) | Cleaner (s) | Cleaner time change |
| --- | ---: | ---: | ---: |
| 1 | 0.636677 | 0.524385 | -17.64% |
| 2 | 0.553703 | 0.528216 | -4.60% |

These measurements did not reproduce a consistent
Cleaner slowdown.

However, the historical absolute performance discrepancy
remained unresolved.

## Isolated Phase 8 comparison

An isolated Git worktree was created from commit:

    7e84fbc

The baseline extension was built in a separate Python
virtual environment using a release build.

This allowed the unchanged Phase 8 implementation and
the Phase 9 implementation to be compared on the same
machine without replacing the active development build.

The comparison used:

- One million strings.
- Identical built-in cleaning options.
- Separate Python processes.
- Three measurement rounds.
- Five repetitions per configuration per round.
- Rotating measurement order.
- Full expected-output verification.
- The original batch benchmark timing methodology.

### Default-thread results

| Round | Phase 8 (s) | Phase 9 functional (s) | Cleaner (s) |
| --- | ---: | ---: | ---: |
| 1 | 0.545909 | 0.569201 | 0.562324 |
| 2 | 0.563570 | 0.611669 | 0.555342 |
| 3 | 0.751006 | 0.633042 | 0.556295 |
| Median | 0.563570 | 0.611669 | 0.556295 |

Relative execution-time changes:

| Comparison | Change |
| --- | ---: |
| Phase 9 functional vs Phase 8 | +8.53% |
| Cleaner vs Phase 9 functional | -9.05% |
| Cleaner vs Phase 8 | -1.29% |

The Phase 9 functional API exceeded the 5% relative
regression threshold in this comparison.

The unchanged Phase 8 baseline was itself 29.77% slower
than its historical reference measurement.

Round-to-round variability, calculated as the maximum
round median divided by the minimum round median
minus one, was:

| Implementation | Variability |
| --- | ---: |
| Phase 8 | 37.57% |
| Phase 9 functional | 11.22% |
| Cleaner | 1.26% |

These results establish that the historical absolute
measurement was not reproduced even by the unchanged
baseline implementation.

They do not establish the exact cause of the observed
performance differences.

## Controlled eight-thread comparison

The isolated comparison was repeated with:

    RAYON_NUM_THREADS=8

This diagnostic limited Rayon to eight worker threads
on a processor with eight physical cores and sixteen
logical processors.

All other benchmark comparison procedures were preserved.

### Results

| Round | Phase 8 (s) | Phase 9 functional (s) | Cleaner (s) |
| --- | ---: | ---: | ---: |
| 1 | 0.635009 | 0.629868 | 0.653285 |
| 2 | 0.596954 | 0.626991 | 0.617070 |
| 3 | 0.641613 | 0.629646 | 0.637971 |
| Median | 0.635009 | 0.629646 | 0.637971 |

### Relative performance

| Comparison | Change | 5% threshold |
| --- | ---: | --- |
| Phase 9 functional vs Phase 8 | -0.84% | Pass |
| Cleaner vs Phase 8 | +0.47% | Pass |
| Cleaner vs Phase 9 functional | +1.32% | Pass |

### Measurement variability

| Implementation | Variability |
| --- | ---: |
| Phase 8 | 7.48% |
| Phase 9 functional | 0.46% |
| Cleaner | 5.87% |

The controlled comparison demonstrated that both Phase 9
APIs remained within the 5% relative regression threshold
under the tested eight-thread configuration.

This diagnostic does not demonstrate that eight threads
provide better absolute performance than the default
thread configuration.

No permanent Rayon thread-count override was introduced.

## Implementation audit

The Phase 9 implementation was inspected against the
Phase 8 baseline before the documentation expansion.

The implementation changes consisted of:

- The reusable Cleaner class.
- Immutable configuration ownership.
- Constructor-time custom regex compilation.
- Reuse of existing cleaning and batch functions.
- Python module registration.

The existing functional cleaning implementations were
not modified during the Cleaner implementation.

Cargo.toml, Cargo.lock, pyproject.toml, and Cargo
configuration were unchanged during the implementation
performance evaluation.

No new dependencies were introduced.

No source-level defect explaining the default-thread
performance discrepancy was identified.

Compiler code-generation differences and environmental
effects were not conclusively ruled out.

## Performance acceptance

The Phase 9 performance evaluation was accepted using
the controlled relative comparison, with explicitly
documented exceptions.

| Criterion | Result |
| --- | --- |
| Repeated regex cleaning benefit | Pass |
| Repeated small-batch benefit | Pass |
| Large sequential regex batch consistency | Pass |
| Large parallel regex batch performance | Pass |
| Controlled functional API regression within 5% | Pass |
| Controlled Cleaner regression within 5% | Pass |
| Default-thread functional regression within 5% | Not met |
| Historical absolute performance threshold | Not reproduced |
| Benchmark output equivalence | Pass |
| No new dependencies | Pass |

The unresolved default-thread functional API regression
was 8.53%.

The historical absolute threshold of 0.44003295 seconds
was not reproduced by either implementation.

These exceptions remain part of the performance record.

The controlled results support the possibility that
execution conditions and thread scheduling contributed
to measurement variability, but do not prove a specific
root cause.

Acceptance of the controlled comparison must not be
interpreted as an unconditional pass of every original
performance threshold.

## Reproducing the benchmarks

Activate the development environment:

```bash
source .venv/bin/activate
```

Build the release extension:

```bash
maturin develop --release --locked
```

Run the existing benchmarks:

```bash
python benchmarks/bench_python.py
python benchmarks/bench_batch.py
python benchmarks/bench_advanced.py
python benchmarks/bench_html_emoji.py
python benchmarks/bench_custom_regex.py
python benchmarks/bench_cleaner.py
```

To run the batch benchmark with eight Rayon threads:

```bash
RAYON_NUM_THREADS=8 python benchmarks/bench_batch.py
```

To run the Cleaner benchmark with eight Rayon threads:

```bash
RAYON_NUM_THREADS=8 python benchmarks/bench_cleaner.py
```

These commands reproduce the individual benchmark
workloads, not the complete isolated three-round
Phase 8 versus Phase 9 comparison protocol.

The thread-count setting applies only to the specified
command and its child processes.

For meaningful comparisons, use equivalent datasets,
build configurations, timing methodologies, and system
conditions.

## Performance recommendations

Use standalone functions for isolated transformations.

Use the functional cleaning API for one-off configurable
cleaning operations.

Use Cleaner when repeatedly applying the same
configuration, especially when custom regex rules
are enabled.

For large batches, benchmark both sequential and
parallel execution using representative application data.

Cleaner construction costs should be included when
evaluating workloads that create short-lived instances.

## Limitations

- Measurements were collected on a single development machine.
- The benchmark datasets are synthetic.
- WSL2 execution conditions may affect timing stability.
- Constructor costs are excluded from repeated-cleaning timings.
- Different benchmark scripts use different timing boundaries.
- Default-thread performance variability remains unresolved.
- Historical absolute performance was not reproduced.
- Results have not been independently reproduced across
  multiple hardware platforms or Python versions.

## Conclusion

The reusable Cleaner class substantially reduces repeated
custom regex processing overhead by compiling rules once
and reusing immutable configuration.

Controlled comparisons demonstrate that the existing
functional API and reusable Cleaner remain within the
5% relative regression threshold under the tested
eight-thread configuration.

The default-thread and historical absolute performance
exceptions remain documented for future investigation.

No additional runtime dependencies or permanent thread
configuration changes were required.
