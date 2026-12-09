"""Tests for FastClean's HTML and emoji removal functionality.

This module verifies the behavior of two standalone cleaning
functions:

    - remove_html()
    - remove_emojis()

HTML removal tests cover:
    - Basic and nested HTML elements.
    - Block-level and inline element spacing.
    - HTML entity decoding.
    - Hidden content removal.
    - Malformed HTML recovery.
    - Multilingual text preservation.
    - Plain text and empty input handling.

Emoji removal tests cover:
    - Individual and consecutive emojis.
    - Skin-tone modifiers.
    - Zero-width joiner (ZWJ) sequences.
    - Regional indicator flag sequences.
    - Variation selectors and keycap sequences.
    - Multilingual and ordinary character preservation.
    - Whitespace and empty input handling.

Each test compares the transformation result against an
explicitly defined expected output.
"""

import fastclean as fc
import pytest

# ==========================================
# HTML removal tests
# ==========================================


@pytest.mark.parametrize(
    "text, expected",
    [
        # Basic HTML
        ("<p>Hello World</p>", "Hello World"),
        ("<b>Hello</b> World", "Hello World"),
        ("<div><b>Hello</b></div>", "Hello"),
        ('<a href="https://example.com">Visit</a>', "Visit"),
        ('<p class="content">Hello</p>', "Hello"),
        # Block-level spacing
        ("<p>Hello</p><p>World</p>", "Hello World"),
        ("<div>Hello</div><div>World</div>", "Hello World"),
        ("Hello<br>World", "Hello World"),
        ("Hello<br/><br/>World", "Hello World"),
        ("<h1>Title</h1><p>Content</p>", "Title Content"),
        ("<ul><li>One</li><li>Two</li></ul>", "One Two"),
        (
            "<table><tr><td>One</td><td>Two</td></tr></table>",
            "One Two",
        ),
        # Inline elements
        ("Hel<b>lo</b>", "Hello"),
        ("Fast<span>Clean</span>", "FastClean"),
        ("<b>Hello</b><i>World</i>", "HelloWorld"),
        # HTML entities
        ("Tom &amp; Jerry", "Tom & Jerry"),
        ("&lt;hello&gt;", "<hello>"),
        ("&quot;Hello&quot;", '"Hello"'),
        ("&#65;&#66;&#67;", "ABC"),
        ("&#x1F600;", "😀"),
        ("Hello&nbsp;World", "Hello\u00a0World"),
        # Hidden content
        ("Hello<!-- comment -->World", "HelloWorld"),
        ("<script>alert(1)</script>Hello", "Hello"),
        ("<style>p{color:red}</style>Hello", "Hello"),
        ("<template><p>Hidden</p></template>Hello", "Hello"),
        (
            "<div>Hello<script>ignored()</script> World</div>",
            "Hello World",
        ),
        # Malformed HTML
        ("<p>Hello", "Hello"),
        ("<div><b>Hello</div>", "Hello"),
        ("<p>One<p>Two", "One Two"),
        # Multilingual text
        ("<p>नमस्ते</p><p>दुनिया</p>", "नमस्ते दुनिया"),
        ("<p>你好世界</p>", "你好世界"),
        ("<p>مرحبا بالعالم</p>", "مرحبا بالعالم"),
        ("<p>Café résumé</p>", "Café résumé"),
        # Plain text and edge cases
        ("Plain text", "Plain text"),
        ("  Hello World  ", "  Hello World  "),
        ("2 < 3", "2 < 3"),
        ("", ""),
        ("<div></div>", ""),
        ("<!-- comment -->", ""),
        ("<script>ignored()</script>", ""),
    ],
)
def test_remove_html(text, expected):
    """Verify HTML removal and extraction of visible text.

    Tests the removal of HTML tags and attributes while
    preserving the expected textual content.

    Block-level elements and line breaks must introduce
    appropriate spacing to prevent unrelated words from
    being joined together.

    Inline elements must preserve text continuity without
    introducing unnecessary spaces.

    Named, decimal, and hexadecimal HTML entities must be
    decoded into their corresponding characters, including
    non-breaking spaces and Unicode emoji characters.

    Comments and content inside script, style, and template
    elements must be excluded from the extracted text.

    Malformed HTML must produce the expected recovered text
    for the supplied test cases.

    Multilingual text must remain intact, and ordinary plain
    text must not be unnecessarily modified.

    These tests verify text extraction behavior rather than
    HTML sanitization or security guarantees.
    """
    assert fc.remove_html(text) == expected


# ==========================================
# Emoji removal tests
# ==========================================


@pytest.mark.parametrize(
    "text, expected",
    [
        # Basic emojis
        ("Hello 😀", "Hello "),
        ("Hello 🌍 🚀", "Hello  "),
        ("😀😃😄😁", ""),
        ("A😀B🚀C", "ABC"),
        ("😀Hello😀", "Hello"),
        # Skin-tone modifiers
        ("Hi 👍🏽", "Hi "),
        ("👍🏻👍🏼👍🏽👍🏾👍🏿", ""),
        ("Hello 👋🏾", "Hello "),
        # ZWJ sequences
        ("Family 👨‍👩‍👧‍👦", "Family "),
        ("Developer 👩‍💻", "Developer "),
        ("Doctor 👨‍⚕️", "Doctor "),
        ("Astronaut 👩‍🚀", "Astronaut "),
        ("🏳️‍🌈", ""),
        # Flags
        ("India 🇮🇳", "India "),
        ("🇺🇸🇬🇧🇯🇵", ""),
        ("Flags 🇮🇳 🇺🇸", "Flags  "),
        # Variation selectors and keycaps
        ("Love ❤️", "Love "),
        ("Flight ✈️", "Flight "),
        ("1️⃣2️⃣3️⃣", ""),
        ("#️⃣*️⃣", ""),
        # Multilingual text preservation
        ("नमस्ते दुनिया", "नमस्ते दुनिया"),
        ("你好世界", "你好世界"),
        ("مرحبا بالعالم", "مرحبا بالعالم"),
        ("こんにちは", "こんにちは"),
        ("Café résumé", "Café résumé"),
        ("नमस्ते 🙏 दुनिया", "नमस्ते  दुनिया"),
        ("你好🌍世界", "你好世界"),
        ("e\u0301", "e\u0301"),
        # Ordinary characters
        ("1234567890", "1234567890"),
        ("Hello! @user #python", "Hello! @user #python"),
        ("$100 + 20 = 120", "$100 + 20 = 120"),
        # Whitespace and edge cases
        ("", ""),
        ("   ", "   "),
        ("  😀  ", "    "),
        ("Hello\n😀\tWorld", "Hello\n\tWorld"),
        ("Plain ASCII text", "Plain ASCII text"),
    ],
)
def test_remove_emojis(text, expected):
    """Verify removal of recognized emoji characters and sequences.

    Covers individual emojis, consecutive emojis, and emojis
    appearing at different positions within a string.

    Recognized multi-code-point emoji sequences must be removed
    completely, including the tested skin-tone modifiers,
    zero-width joiners, regional indicators, variation selectors,
    and keycap components.

    Multilingual text, accented characters, and decomposed
    Unicode combining sequences must remain unchanged when
    they are not part of a recognized emoji sequence.

    Ordinary digits, punctuation, currency symbols, mentions,
    and hashtags must not be removed merely because they can
    participate in certain emoji representations.

    Existing whitespace, including spaces, tabs, and newlines,
    must be preserved.

    Emoji removal does not perform whitespace normalization.
    Consequently, removing emojis may leave consecutive spaces
    or leading and trailing whitespace in the resulting text.

    Empty strings and plain ASCII text must remain unchanged.
    """
    assert fc.remove_emojis(text) == expected
