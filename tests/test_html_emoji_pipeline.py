"""Integration tests for FastClean's HTML and emoji cleaning pipeline.

This module verifies the integration of HTML removal and emoji
removal with the existing built-in text cleaning filters.

Test coverage:
    - Independent HTML and emoji pipeline options.
    - Backward-compatible default behavior.
    - Filter execution ordering.
    - Complete 15-filter pipeline transformations.
    - Sequential and parallel batch processing.
    - Parallel threshold boundary behavior.
    - Single-string and batch pipeline equivalence.

The tests verify observable transformation results without
depending on internal implementation details or thread scheduling.
"""

import fastclean as fc
import pytest

# Enable all 15 built-in cleaning filters for complete pipeline
# integration tests. Custom regex transformations are not enabled.
ALL_OPTIONS = {
    "urls": True,
    "emails": True,
    "punctuation": True,
    "numbers": True,
    "whitespace": True,
    "unicode": True,
    "lowercase": True,
    "accents": True,
    "control_chars": True,
    "mentions": True,
    "hashtags": True,
    "quotes": True,
    "dashes": True,
    "html": True,
    "emojis": True,
}


# ==========================================
# Individual pipeline options
# ==========================================


@pytest.mark.parametrize(
    "text, options, expected",
    [
        (
            "<p>Hello World</p>",
            {"html": True},
            "Hello World",
        ),
        (
            "Hello 🌍",
            {"emojis": True},
            "Hello ",
        ),
        (
            "<p>Hello 🌍</p>",
            {"html": True},
            "Hello 🌍",
        ),
        (
            "<p>Hello 🌍</p>",
            {"emojis": True},
            "<p>Hello </p>",
        ),
        (
            "<p>Hello 🌍</p>",
            {"html": True, "emojis": True},
            "Hello ",
        ),
    ],
)
def test_individual_pipeline_options(text, options, expected):
    """Verify independent and combined HTML and emoji removal.

    Enabling HTML removal alone must preserve emoji characters.

    Enabling emoji removal alone must preserve HTML markup.

    Enabling both options must apply both transformations
    without implicitly enabling unrelated cleaning filters.

    Existing whitespace must remain intact unless whitespace
    normalization is explicitly enabled.
    """
    assert fc.clean(text, **options) == expected


# ==========================================
# Backward compatibility
# ==========================================


def test_default_options():
    """Verify that HTML and emoji removal are disabled by default.

    Existing callers that do not specify cleaning options must
    receive unchanged text, including HTML markup and emojis.
    """
    text = "<p>Hello 🌍 World!</p>"
    assert fc.clean(text) == text


def test_disabled_options():
    """Verify that explicitly disabled filters preserve input text.

    Setting both html and emojis to False must prevent their
    corresponding transformations from being applied.
    """
    text = "<p>Hello 🌍 World!</p>"
    assert (
        fc.clean(
            text,
            html=False,
            emojis=False,
        )
        == text
    )


def test_batch_default_options():
    """Verify backward-compatible default batch behavior.

    Batch processing without enabled cleaning filters must
    preserve HTML markup, emojis, empty strings, and input order.
    """
    texts = ["<p>Hello</p>", "World 🌍", ""]
    assert fc.clean_batch(texts) == texts


# ==========================================
# Filter execution order
# ==========================================


@pytest.mark.parametrize(
    "text, options, expected",
    [
        # HTML before emoji removal
        (
            "<p>Hello &#x1F600;</p>",
            {"html": True, "emojis": True},
            "Hello ",
        ),
        # HTML before Unicode normalization
        (
            "<p>e&#769;</p>",
            {"html": True, "unicode": True},
            "é",
        ),
        # HTML before URL removal
        (
            "<p>Visit https://example.com</p>",
            {"html": True, "urls": True, "whitespace": True},
            "Visit",
        ),
        # HTML before email removal
        (
            "<p>Contact user&#64;example.com</p>",
            {"html": True, "emails": True, "whitespace": True},
            "Contact",
        ),
        # HTML before punctuation removal
        (
            "<p>Hello, World!</p>",
            {"html": True, "punctuation": True},
            "Hello World",
        ),
        # HTML before number removal
        (
            "<p>Hello &#49;&#50;&#51;</p>",
            {"html": True, "numbers": True, "whitespace": True},
            "Hello",
        ),
        # Emoji removal before accent stripping
        (
            "Café ❤️",
            {"emojis": True, "accents": True, "whitespace": True},
            "Cafe",
        ),
        # Emoji removal before number removal
        (
            "1️⃣2️⃣3️⃣ Hello 456",
            {"emojis": True, "numbers": True, "whitespace": True},
            "Hello",
        ),
        # Emoji removal before punctuation removal
        (
            "#️⃣*️⃣ Hello!",
            {"emojis": True, "punctuation": True, "whitespace": True},
            "Hello",
        ),
        # Emoji removal before hashtag removal
        (
            "#️⃣ #python Hello",
            {"emojis": True, "hashtags": True, "whitespace": True},
            "Hello",
        ),
        # HTML before accent stripping
        (
            "<p>Caf&eacute;</p>",
            {"html": True, "accents": True},
            "Cafe",
        ),
        # HTML block boundaries before whitespace normalization
        (
            "<p>Hello</p><p>World</p>",
            {"html": True, "whitespace": True},
            "Hello World",
        ),
    ],
)
def test_pipeline_order(text, options, expected):
    """Verify interactions between HTML, emoji, and other filters.

    HTML removal must decode entities and extract text before
    subsequent filters process the resulting characters.

    This allows later transformations to operate on decoded
    emojis, combining marks, email addresses, numbers, and
    accented characters.

    Emoji removal must occur before transformations that could
    disrupt recognized emoji sequences, particularly keycaps
    containing digits or punctuation.

    Whitespace normalization must process the spacing produced
    by earlier transformations, including HTML block boundaries.

    The cases verify expected results for these interactions.
    Cases where transformations commute do not independently
    establish their relative execution order.
    """
    assert fc.clean(text, **options) == expected


# ==========================================
# Complete 15-filter pipeline
# ==========================================


@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "<p>“CAFÉ” — Hello 🌍 World! 123 "
            "Visit https://example.com "
            "Contact user@example.com "
            "@john #python</p>",
            "cafe hello world visit contact",
        ),
        (
            "<div>HELLO 😀</div><p>WORLD! 123</p>",
            "hello world",
        ),
        (
            "<script>ignored()</script><p>“Résumé” 🚀 #career</p>",
            "resume",
        ),
        (
            "<p>1️⃣2️⃣3️⃣ Café 👨‍👩‍👧‍👦</p>",
            "cafe",
        ),
        (
            "<p>你好 🌍 世界!</p>",
            "你好 世界",
        ),
        ("", ""),
        ("<div></div>", ""),
        ("😀🚀🌍", ""),
        ("<p>😀🚀🌍</p>", ""),
    ],
)
def test_all_filters(text, expected):
    """Verify the combined behavior of all 15 built-in filters.

    Covers:
        - HTML markup and hidden script content.
        - URLs and email addresses.
        - Social media mentions and hashtags.
        - Accented characters and typographic punctuation.
        - Numbers and complex emoji sequences.
        - Lowercase conversion and whitespace normalization.
        - Multilingual text preservation.
        - Inputs that become empty after cleaning.

    Each case compares the complete pipeline result against
    an explicitly defined expected output.
    """
    assert fc.clean(text, **ALL_OPTIONS) == expected


# ==========================================
# Sequential and parallel batch integration
# ==========================================


@pytest.mark.parametrize("parallel", [False, True])
def test_batch_all_filters(parallel):
    """Verify the complete pipeline in both batch execution modes.

    Uses 6,000 strings containing mixed HTML, emojis, accented
    text, email addresses, hidden content, multilingual text,
    and empty strings.

    The dataset exceeds the 1,024-string parallel threshold.

    Both sequential and parallel-enabled processing must
    produce the expected cleaned strings in their original order.
    """
    texts = [
        "<p>HELLO 🌍 World! 123</p>",
        "<div>Café 🚀</div>",
        "<p>Contact user@example.com</p>",
        "<script>ignored()</script>Hello",
        "<p>你好 🌍 世界</p>",
        "",
    ] * 1000

    expected = [
        "hello world",
        "cafe",
        "contact",
        "hello",
        "你好 世界",
        "",
    ] * 1000

    result = fc.clean_batch(
        texts,
        **ALL_OPTIONS,
        parallel=parallel,
    )

    assert result == expected


@pytest.mark.parametrize(
    "size",
    [0, 1, 100, 1023, 1024, 1025, 10000],
)
def test_batch_parallel_consistency(size):
    """Verify batch correctness across parallel threshold boundaries.

    Tested batch sizes include:
        - Empty and single-string batches.
        - Small batches below the parallel threshold.
        - 1,023 strings, immediately below the threshold.
        - 1,024 strings, at the threshold.
        - 1,025 strings, immediately above the threshold.
        - A larger batch containing 10,000 strings.

    Both execution modes must match the expected output and
    produce identical results regardless of batch size.

    This test verifies observable correctness across threshold
    boundaries rather than directly inspecting worker threads
    or internal scheduling decisions.
    """
    texts = [f"<p>HELLO 🌍 World! {i}</p>" for i in range(size)]

    expected = ["hello world"] * size

    sequential = fc.clean_batch(
        texts,
        **ALL_OPTIONS,
        parallel=False,
    )

    parallel = fc.clean_batch(
        texts,
        **ALL_OPTIONS,
        parallel=True,
    )

    assert sequential == expected
    assert parallel == expected
    assert sequential == parallel


def test_batch_matches_single_string_pipeline():
    """Verify equivalence between single-string and batch cleaning.

    Uses 7,000 strings containing representative combinations
    of HTML, emojis, accents, keycaps, email addresses, mentions,
    hashtags, hidden content, and empty strings.

    Expected results are generated by applying the single-string
    clean() function independently to every input.

    Parallel-enabled batch processing must return exactly the
    same results in the same order.

    This test verifies API consistency; absolute transformation
    correctness is covered by tests with explicit expected outputs.
    """
    texts = [
        "<p>Hello 🌍 World!</p>",
        "<p>Café 🚀</p>",
        "<p>1️⃣2️⃣3️⃣ Hello</p>",
        "<p>Contact user@example.com</p>",
        "<p>@john #python Hello</p>",
        "<script>ignored()</script>Hello",
        "",
    ] * 1000

    expected = [fc.clean(text, **ALL_OPTIONS) for text in texts]

    assert (
        fc.clean_batch(
            texts,
            **ALL_OPTIONS,
            parallel=True,
        )
        == expected
    )
