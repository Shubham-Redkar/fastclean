"""Tests for FastClean's advanced text cleaning filters.

This module verifies the behavior of six standalone advanced
text cleaning functions:

    - strip_accents()
    - remove_control_chars()
    - remove_mentions()
    - remove_hashtags()
    - normalize_quotes()
    - normalize_dashes()

Parameterized test cases cover Unicode text, ASCII text,
special characters, unchanged inputs, and empty strings.

Each test compares the actual transformation result against
an explicitly defined expected output.
"""

import fastclean as fc
import pytest

# ==========================================
# Accent removal
# ==========================================


@pytest.mark.parametrize(
    "text, expected",
    [
        ("café", "cafe"),
        ("naïve", "naive"),
        ("résumé", "resume"),
        ("Crème brûlée", "Creme brulee"),
        ("e\u0301", "e"),
        ("hello", "hello"),
        ("", ""),
    ],
)
def test_strip_accents(text, expected):
    """Verify accent removal from Unicode text.

    Covers:
        - Precomposed accented characters.
        - Decomposed Unicode combining marks.
        - Multiple accented characters within a string.
        - Preservation of character case.
        - Unchanged ASCII text.
        - Empty input.

    Both precomposed and decomposed accented characters must
    produce the expected unaccented output.
    """
    assert fc.strip_accents(text) == expected


# ==========================================
# Control character removal
# ==========================================


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Hello\x00World", "HelloWorld"),
        ("Hello\x07World", "HelloWorld"),
        ("Hello\x1bWorld", "HelloWorld"),
        ("Hello\nWorld", "Hello\nWorld"),
        ("Hello\tWorld", "Hello\tWorld"),
        ("Hello\rWorld", "Hello\rWorld"),
        ("", ""),
    ],
)
def test_remove_control_chars(text, expected):
    """Verify control character removal and whitespace preservation.

    Removed control characters:
        - Null (U+0000).
        - Bell (U+0007).
        - Escape (U+001B).

    Preserved whitespace control characters:
        - Line feed.
        - Horizontal tab.
        - Carriage return.

    Also verifies that empty input remains unchanged.

    Removing control characters must not unnecessarily remove
    the supported whitespace characters used in text formatting.
    """
    assert fc.remove_control_chars(text) == expected


# ==========================================
# Social media mention removal
# ==========================================


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Hello @john", "Hello "),
        ("@john @alice", " "),
        ("@user_123", ""),
        ("@用户", ""),
        ("@नमस्ते", ""),
        ("hello", "hello"),
        ("@", "@"),
        ("", ""),
    ],
)
def test_remove_mentions(text, expected):
    """Verify removal of ASCII and Unicode social media mentions.

    Covers:
        - Individual mentions.
        - Multiple mentions within a string.
        - Usernames containing underscores and digits.
        - Chinese usernames.
        - Devanagari usernames.
        - Text without mentions.
        - Standalone at-sign characters.
        - Empty input.

    Mention removal must preserve surrounding text and whitespace.

    A standalone at-sign without a username must remain unchanged.
    """
    assert fc.remove_mentions(text) == expected


# ==========================================
# Hashtag removal
# ==========================================


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Hello #python", "Hello "),
        ("#rust #python", " "),
        ("#machine_learning", ""),
        ("#123", ""),
        ("#नमस्ते", ""),
        ("#", "#"),
        ("", ""),
    ],
)
def test_remove_hashtags(text, expected):
    """Verify removal of ASCII and Unicode hashtags.

    Covers:
        - Individual hashtags.
        - Multiple hashtags within a string.
        - Hashtags containing underscores.
        - Numeric hashtags.
        - Devanagari hashtags.
        - Standalone hash characters.
        - Empty input.

    Hashtag removal must preserve surrounding text and whitespace.

    A standalone hash character without a hashtag body must
    remain unchanged.
    """
    assert fc.remove_hashtags(text) == expected


# ==========================================
# Quotation mark normalization
# ==========================================


@pytest.mark.parametrize(
    "text, expected",
    [
        ("“Hello”", '"Hello"'),
        ("‘Hello’", "'Hello'"),
        ("It’s working", "It's working"),
        ("«Bonjour»", '"Bonjour"'),
        ('"Hello"', '"Hello"'),
        ("", ""),
    ],
)
def test_normalize_quotes(text, expected):
    """Verify normalization of supported Unicode quotation marks.

    Covers:
        - Curly double quotation marks.
        - Curly single quotation marks.
        - Typographic apostrophes.
        - Guillemets.
        - Existing ASCII double quotation marks.
        - Empty input.

    Supported Unicode quotation marks must be converted to
    their corresponding ASCII single or double quotation marks.

    Surrounding text and existing ASCII quotation marks must
    remain unchanged.
    """
    assert fc.normalize_quotes(text) == expected


# ==========================================
# Dash normalization
# ==========================================


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Hello—World", "Hello-World"),
        ("Hello–World", "Hello-World"),
        ("2020–2026", "2020-2026"),
        ("−100", "-100"),
        ("hello-world", "hello-world"),
        ("", ""),
    ],
)
def test_normalize_dashes(text, expected):
    """Verify normalization of supported Unicode dash characters.

    Covers:
        - Em dash (U+2014).
        - En dash (U+2013).
        - Dashes within numeric ranges.
        - Unicode minus sign (U+2212).
        - Existing ASCII hyphens.
        - Empty input.

    Supported Unicode dash and minus characters must be
    converted to the ASCII hyphen-minus character.

    Surrounding text, numeric values, and existing ASCII
    hyphens must remain unchanged.
    """
    assert fc.normalize_dashes(text) == expected
