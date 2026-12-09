"""Regression tests for FastClean's optimized cleaning pipeline.

This module verifies that pipeline optimizations preserve the
observable behavior of the standalone cleaning functions.

Test coverage:
    - Equivalence between optimized and standalone transformations.
    - ASCII and Unicode text processing.
    - Preservation of non-punctuation ASCII symbols.
    - Context-sensitive Unicode lowercase conversion.
    - Combined punctuation and number removal.
    - Already-normalized Unicode input.
    - Default single-string and batch behavior.
    - Unicode whitespace normalization.

These tests verify transformation correctness rather than
execution speed, memory allocation, or internal fast-path selection.
"""

import fastclean as fc
import pytest

# ==========================================
# Optimized pipeline equivalence
# ==========================================


@pytest.mark.parametrize(
    "text",
    [
        "",
        "hello world",
        "HELLO WORLD",
        "Hello, World! 123",
        "नमस्ते।१२३",
        "CAFÉ",
        "e\u0301",
        "Straße",
        "ΟΣ",
        "你好，世界！",
        "Hello 😀 World",
        "  Hello \t World \n",
        "Visit https://example.com",
        "Contact user@example.com",
        "$100 + 200 = 300",
    ],
)
def test_optimized_pipeline(text):
    """Verify equivalence between optimized and standalone cleaning.

    Construct the reference output by applying the seven core
    standalone cleaning functions in their pipeline execution order.

    The optimized clean() function must produce exactly the same
    output when the corresponding options are enabled.

    Input cases include ASCII text, multilingual Unicode text,
    combining characters, punctuation, numbers, emojis,
    whitespace, URLs, email addresses, and empty strings.

    This test protects against behavioral regressions introduced
    by pipeline optimizations. Independent correctness of the
    standalone filters is covered by their dedicated tests.
    """
    expected = text

    # Construct the reference output using standalone filters
    # in the same order as the combined cleaning pipeline.
    expected = fc.normalize_unicode(expected)
    expected = fc.remove_urls(expected)
    expected = fc.remove_emails(expected)
    expected = fc.remove_punctuation(expected)
    expected = fc.remove_numbers(expected)
    expected = fc.lowercase(expected)
    expected = fc.normalize_whitespace(expected)

    # Apply the corresponding optimized pipeline configuration.
    actual = fc.clean(
        text,
        unicode=True,
        urls=True,
        emails=True,
        punctuation=True,
        numbers=True,
        lowercase=True,
        whitespace=True,
    )

    assert actual == expected


# ==========================================
# Character classification regression tests
# ==========================================


def test_ascii_symbols_preserved():
    """Verify that punctuation removal preserves ASCII symbols.

    Currency and mathematical symbols such as dollar signs,
    plus signs, and equals signs are not Unicode punctuation
    characters and must remain unchanged.

    This protects against overly broad ASCII punctuation
    classification in optimized filtering paths.
    """
    assert fc.clean("$+=", punctuation=True) == "$+="


def test_unicode_lowercase():
    """Verify context-sensitive Unicode lowercase conversion.

    The uppercase Greek string ΟΣ must be converted to ος,
    using the final sigma character at the end of the word.

    This protects against lowercase implementations that
    incorrectly process Unicode characters independently
    without considering their surrounding context.
    """
    assert fc.clean("ΟΣ", lowercase=True) == "ος"


def test_combined_filtering():
    """Verify combined punctuation and number removal.

    Enabling both filters must remove punctuation and numeric
    characters while preserving the remaining letters.

    This protects the correctness of the optimized combined
    character-filtering path.
    """
    assert (
        fc.clean(
            "Hello,123!",
            punctuation=True,
            numbers=True,
        )
        == "Hello"
    )


# ==========================================
# Unicode normalization regression tests
# ==========================================


def test_normalized_unicode():
    """Verify preservation of already-normalized Unicode text.

    An existing precomposed NFC character must remain
    unchanged when Unicode normalization is enabled.

    This verifies the observable behavior expected from the
    normalization fast path without inspecting allocations.
    """
    assert fc.clean("é", unicode=True) == "é"


# ==========================================
# Default configuration behavior
# ==========================================


def test_no_options():
    """Verify unchanged output when no cleaning options are enabled.

    Both single-string and batch processing must preserve
    capitalization, punctuation, numbers, emojis, and
    leading and trailing whitespace.

    This protects backward compatibility and the behavior
    of the pipeline when no transformations are configured.
    """
    text = "  HELLO! 123 😀  "

    assert fc.clean(text) == text
    assert fc.clean_batch([text]) == [text]


# ==========================================
# Unicode whitespace handling
# ==========================================


def test_unicode_whitespace():
    """Verify normalization of ASCII and Unicode whitespace.

    The input contains ordinary spaces, an em space (U+2003),
    and a non-breaking space (U+00A0).

    Whitespace normalization must collapse internal whitespace
    into a single ASCII space and remove leading and trailing
    whitespace.

    This protects against optimizations that recognize only
    ASCII whitespace characters.
    """
    assert (
        fc.clean(
            "  Hello\u2003World\u00a0 ",
            whitespace=True,
        )
        == "Hello World"
    )
