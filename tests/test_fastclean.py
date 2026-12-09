"""Tests for FastClean's core text cleaning functionality.

This module verifies the seven core standalone cleaning functions
and the combined clean() pipeline.

Test coverage:
    - URL and email removal.
    - Punctuation and number removal.
    - Whitespace normalization.
    - Unicode normalization.
    - Lowercase conversion.
    - Combined pipeline transformations.
    - Default configuration behavior.
    - Empty input handling.
    - Unicode numbers and punctuation.

These tests establish the foundational correctness guarantees
of FastClean's public text cleaning API.
"""

import fastclean as fc

# ==========================================
# Core standalone filters
# ==========================================


def test_remove_urls():
    """Verify URL removal while preserving surrounding whitespace."""
    assert fc.remove_urls("Visit https://example.com") == "Visit "


def test_remove_emails():
    """Verify email removal while preserving surrounding whitespace."""
    assert fc.remove_emails("Contact user@example.com") == "Contact "


def test_remove_punctuation():
    """Verify punctuation removal without modifying letters or spaces."""
    assert fc.remove_punctuation("Hello, World!") == "Hello World"


def test_remove_numbers():
    """Verify numeric character removal while preserving letters."""
    assert fc.remove_numbers("abc123") == "abc"


def test_normalize_whitespace():
    """Verify whitespace collapsing and trimming.

    Spaces, tabs, and newlines must be normalized into single
    spaces, with leading and trailing whitespace removed.
    """
    assert fc.normalize_whitespace("  Hello \t World \n ") == "Hello World"


def test_normalize_unicode():
    """Verify Unicode NFC normalization.

    A decomposed character consisting of a Latin letter and
    a combining acute accent must become its precomposed form.
    """
    assert fc.normalize_unicode("e\u0301") == "é"


def test_lowercase():
    """Verify conversion of uppercase ASCII text to lowercase."""
    assert fc.lowercase("HELLO WORLD") == "hello world"


# ==========================================
# Combined cleaning pipeline
# ==========================================


def test_clean():
    """Verify that multiple enabled filters work together.

    The pipeline must remove URLs, punctuation, and numbers,
    convert the remaining text to lowercase, and normalize
    whitespace to produce the expected cleaned output.
    """
    text = "  HELLO, World! 123 https://example.com  "

    result = fc.clean(
        text,
        urls=True,
        punctuation=True,
        numbers=True,
        lowercase=True,
        whitespace=True,
    )

    assert result == "hello world"


# ==========================================
# Default behavior and edge cases
# ==========================================


def test_default_options():
    """Verify that the default configuration preserves input text.

    All built-in filters are disabled by default, and no
    custom regex transformations are configured.

    Original capitalization, punctuation, numbers, and
    whitespace must remain unchanged.
    """
    text = "  Hello, World! 123  "
    assert fc.clean(text) == text


def test_empty_string():
    """Verify that cleaning an empty string returns an empty string."""
    assert fc.clean("") == ""


# ==========================================
# Unicode-aware character removal
# ==========================================


def test_unicode_numbers():
    """Verify removal of non-ASCII numeric characters.

    Devanagari decimal digits must be removed while the
    surrounding Latin letters remain unchanged.
    """
    assert fc.remove_numbers("Hello१२३") == "Hello"


def test_unicode_punctuation():
    """Verify removal of non-ASCII punctuation characters.

    The Devanagari danda (U+0964) must be removed without
    modifying the surrounding Devanagari text.
    """
    assert fc.remove_punctuation("नमस्ते।") == "नमस्ते"
