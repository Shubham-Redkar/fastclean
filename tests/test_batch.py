"""Tests for FastClean's batch text cleaning API.

This module verifies the correctness and consistency of clean_batch()
across different input datasets and cleaning configurations.

Test coverage:
    - Basic batch transformations.
    - Empty batches and empty strings.
    - Default configuration behavior.
    - Input ordering preservation.
    - Sequential and parallel output equivalence.
    - Individual and batch cleaning equivalence.
    - Unicode normalization and punctuation removal.
    - Invalid input type handling.
    - Behavior around the parallel execution threshold.

The batch API must preserve input ordering and produce consistent
results regardless of the selected execution mode.
"""

import fastclean as fc
import pytest

# ==========================================
# Basic batch behavior
# ==========================================


def test_basic_batch():
    """Verify that multiple filters are applied to every batch item."""
    texts = ["HELLO!", "WORLD!", "PYTHON!"]

    result = fc.clean_batch(
        texts,
        lowercase=True,
        punctuation=True,
    )

    assert result == ["hello", "world", "python"]


def test_empty_batch():
    """Verify that an empty input batch returns an empty list."""
    assert fc.clean_batch([]) == []


def test_empty_strings():
    """Verify that empty strings are preserved within a batch."""
    assert fc.clean_batch(["", "", ""]) == ["", "", ""]


def test_default_options():
    """Verify that disabling all filters preserves the original text.

    By default, all built-in cleaning filters are disabled and
    no custom regex transformations are configured.
    """
    texts = ["Hello!", " WORLD ", "123"]

    assert fc.clean_batch(texts) == texts


# ==========================================
# Ordering and execution consistency
# ==========================================


def test_order_preserved():
    """Verify that batch processing preserves the original input order.

    Uses a dataset larger than the parallel execution threshold
    to exercise ordering guarantees during parallel processing.
    """
    texts = [f"ITEM {i}" for i in range(10_000)]

    result = fc.clean_batch(texts, lowercase=True)

    assert result == [text.lower() for text in texts]


def test_parallel_equals_sequential():
    """Verify that sequential and parallel processing produce identical results.

    Both execution modes must apply the same cleaning pipeline
    and preserve the same output ordering.
    """
    texts = [f"HELLO! {i} https://example.com" for i in range(10_000)]

    options = {
        "urls": True,
        "punctuation": True,
        "numbers": True,
        "lowercase": True,
        "whitespace": True,
    }

    parallel = fc.clean_batch(texts, parallel=True, **options)

    sequential = fc.clean_batch(texts, parallel=False, **options)

    assert parallel == sequential


def test_batch_equals_individual():
    """Verify that batch cleaning matches repeated individual cleaning.

    Uses mixed ASCII and Unicode input containing URLs, email
    addresses, punctuation, and redundant whitespace.

    The dataset exceeds the parallel execution threshold,
    allowing the default batch execution path to be compared
    against individual clean() calls.
    """
    texts = [
        "HELLO!",
        "Contact user@example.com",
        "Visit https://example.com",
        "नमस्ते।",
        "  Multiple   spaces  ",
    ] * 300

    options = {
        "urls": True,
        "emails": True,
        "punctuation": True,
        "lowercase": True,
        "whitespace": True,
    }

    # Use individual cleaning as the reference implementation.
    expected = [fc.clean(text, **options) for text in texts]

    assert fc.clean_batch(texts, **options) == expected


# ==========================================
# Unicode handling
# ==========================================


def test_unicode_batch():
    """Verify Unicode-aware transformations across multiple strings.

    Covers:
        - NFC composition of decomposed accented characters.
        - Unicode-aware lowercase conversion.
        - Removal of Devanagari punctuation.
        - Preservation of non-punctuation Unicode text.
    """
    texts = ["e\u0301", "CAFÉ", "नमस्ते।"]

    result = fc.clean_batch(
        texts,
        unicode=True,
        lowercase=True,
        punctuation=True,
    )

    assert result == ["é", "café", "नमस्ते"]


# ==========================================
# Input validation
# ==========================================


def test_invalid_input():
    """Verify that non-string batch elements raise TypeError."""
    with pytest.raises(TypeError):
        fc.clean_batch(["hello", 123])


# ==========================================
# Parallel execution threshold
# ==========================================


@pytest.mark.parametrize("size", [1023, 1024, 1025])
def test_parallel_threshold(size):
    """Verify output correctness around the parallel execution threshold.

    FastClean uses a minimum batch size of 1,024 strings for
    parallel processing when parallel execution is enabled.

    Tested boundary values:
        1023: Immediately below the threshold.
        1024: Exactly at the threshold.
        1025: Immediately above the threshold.

    This test verifies consistent output across the threshold.
    It does not directly inspect internal thread scheduling
    or independently confirm which execution path was selected.
    """
    texts = ["HELLO!"] * size

    result = fc.clean_batch(
        texts,
        lowercase=True,
        punctuation=True,
    )

    assert result == ["hello"] * size
