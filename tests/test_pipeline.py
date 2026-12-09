"""Integration tests for FastClean's advanced cleaning pipeline.

This module verifies the integration of six advanced filters:

    - Accent stripping.
    - Control character removal.
    - Mention removal.
    - Hashtag removal.
    - Quote normalization.
    - Dash normalization.

Test coverage:
    - Independent advanced cleaning options.
    - Combined advanced transformations.
    - Backward-compatible default behavior.
    - Filter execution ordering.
    - Integration with the seven core filters.
    - Unicode mentions and hashtags.
    - Empty string and batch handling.
    - Sequential and parallel batch processing.
    - Parallel threshold boundary behavior.

These tests verify observable pipeline correctness and
consistency rather than internal scheduling or performance.
"""

import fastclean as fc
import pytest

# Enable all six advanced cleaning filters.
# Core filters, HTML removal, emoji removal, and custom regex
# transformations are configured separately when required.
ADVANCED_OPTIONS = {
    "accents": True,
    "control_chars": True,
    "mentions": True,
    "hashtags": True,
    "quotes": True,
    "dashes": True,
}


# ==========================================
# Individual advanced pipeline options
# ==========================================


@pytest.mark.parametrize(
    "text, options, expected",
    [
        ("Café", {"accents": True}, "Cafe"),
        ("Hello\x00World", {"control_chars": True}, "HelloWorld"),
        ("Hello @john", {"mentions": True}, "Hello "),
        ("Hello #python", {"hashtags": True}, "Hello "),
        ("“Hello”", {"quotes": True}, '"Hello"'),
        ("Hello—World", {"dashes": True}, "Hello-World"),
    ],
)
def test_individual_pipeline_options(text, options, expected):
    """Verify that each advanced filter operates independently.

    Enable one advanced cleaning option at a time and compare
    its pipeline output against an explicitly defined result.

    Unrelated transformations must remain disabled, including
    whitespace normalization and lowercase conversion.
    """
    assert fc.clean(text, **options) == expected


# ==========================================
# Combined advanced transformations
# ==========================================


def test_combined_advanced_filters():
    """Verify combined advanced and core filter transformations.

    Enable all six advanced filters together with lowercase
    conversion and whitespace normalization.

    The pipeline must remove accents, control characters,
    mentions, and hashtags while normalizing typographic
    quotes, dashes, capitalization, and whitespace.

    Normalized ASCII quotes and dashes must remain because
    punctuation removal is not enabled.
    """
    text = "“Café” — Hello\x00 @john #python"

    result = fc.clean(
        text,
        **ADVANCED_OPTIONS,
        lowercase=True,
        whitespace=True,
    )

    assert result == '"cafe" - hello'


# ==========================================
# Backward compatibility
# ==========================================


def test_advanced_options_disabled_by_default():
    """Verify that advanced transformations are disabled by default.

    Both single-string and batch cleaning must preserve accents,
    typographic quotes, dashes, control characters, mentions,
    and hashtags when no cleaning options are enabled.

    This protects compatibility with callers that do not
    explicitly configure advanced filters.
    """
    text = "“Café” — Hello\x00 @john #python"

    assert fc.clean(text) == text
    assert fc.clean_batch([text]) == [text]


# ==========================================
# Filter execution order
# ==========================================


def test_email_before_mentions():
    """Verify that email removal precedes mention removal.

    Email addresses contain the same @ character used by
    social media mentions.

    Removing complete email addresses first prevents mention
    removal from interfering with email recognition.

    Final whitespace normalization must remove excess spacing
    left by both transformations.
    """
    text = "Contact user@example.com or @john"

    result = fc.clean(
        text,
        emails=True,
        mentions=True,
        whitespace=True,
    )

    assert result == "Contact or"


def test_social_filters_before_punctuation():
    """Verify mention and hashtag removal before punctuation removal.

    Social media filters depend on the @ and # prefix characters
    to identify mentions and hashtags.

    Removing punctuation first could destroy these prefixes
    while leaving the associated username or hashtag text.

    The combined pipeline must remove the social tokens,
    remaining punctuation, and unnecessary whitespace.
    """
    text = "Hello, @john! Learn #python."

    result = fc.clean(
        text,
        mentions=True,
        hashtags=True,
        punctuation=True,
        whitespace=True,
    )

    assert result == "Hello Learn"


def test_normalization_before_punctuation():
    """Verify combined quote, dash, and punctuation transformations.

    Typographic quotes and dashes must be absent from the final
    output when their normalization options and punctuation
    removal are enabled.

    This verifies the expected combined result. Because these
    transformations can produce the same output in different
    orders for this input, the assertion does not independently
    establish their exact relative execution order.
    """
    text = "“Hello”—World"

    result = fc.clean(
        text,
        quotes=True,
        dashes=True,
        punctuation=True,
    )

    assert result == "HelloWorld"


# ==========================================
# Complete core and advanced pipeline
# ==========================================


def test_all_filters_enabled():
    """Verify integration of the seven core and six advanced filters.

    Enable all 13 core and advanced cleaning options to process
    text containing accents, typographic punctuation, control
    characters, numbers, URLs, email addresses, mentions,
    hashtags, uppercase letters, and excess whitespace.

    HTML removal, emoji removal, and custom regex transformations
    are not enabled in this historical pipeline integration test.
    """
    text = (
        "  “CAFÉ” — Hello\x00 123! https://example.com user@example.com @john #python  "
    )

    result = fc.clean(
        text,
        **ADVANCED_OPTIONS,
        urls=True,
        emails=True,
        punctuation=True,
        numbers=True,
        unicode=True,
        lowercase=True,
        whitespace=True,
    )

    assert result == "cafe hello"


# ==========================================
# Unicode-aware social filters
# ==========================================


def test_advanced_unicode_mentions_and_hashtags():
    """Verify Unicode-aware mention and hashtag removal.

    Mentions and hashtags containing Devanagari and Chinese
    characters must be recognized and removed.

    The remaining ordinary text must be preserved, with
    unnecessary whitespace removed by the whitespace filter.
    """
    text = "Hello @नमस्ते #世界"

    result = fc.clean(
        text,
        mentions=True,
        hashtags=True,
        whitespace=True,
    )

    assert result == "Hello"


# ==========================================
# Empty input handling
# ==========================================


def test_advanced_empty_string():
    """Verify that advanced filters safely process an empty string."""
    assert fc.clean("", **ADVANCED_OPTIONS) == ""


def test_advanced_empty_batch():
    """Verify that advanced batch processing accepts an empty list.

    Enabling all advanced filters must not introduce output
    elements when the input batch contains no strings.
    """
    assert fc.clean_batch([], **ADVANCED_OPTIONS) == []


# ==========================================
# Sequential and parallel batch processing
# ==========================================


@pytest.mark.parametrize("parallel", [False, True])
def test_advanced_batch(parallel):
    """Verify advanced transformations in both batch execution modes.

    Uses 2,048 strings containing accented text, typographic
    quotes, dashes, mentions, hashtags, control characters,
    and empty strings.

    The dataset exceeds the 1,024-string parallel threshold.

    Both sequential and parallel-enabled processing must
    produce the explicitly defined expected outputs while
    preserving input order.
    """
    texts = [
        "“Café” — @john #python",
        "Hello\x00World",
        "Crème brûlée",
        "",
    ] * 512

    options = {
        **ADVANCED_OPTIONS,
        "lowercase": True,
        "whitespace": True,
    }

    expected = [
        '"cafe" -',
        "helloworld",
        "creme brulee",
        "",
    ] * 512

    result = fc.clean_batch(
        texts,
        **options,
        parallel=parallel,
    )

    assert result == expected


# ==========================================
# Parallel threshold boundaries
# ==========================================


@pytest.mark.parametrize("size", [1023, 1024, 1025, 10000])
def test_advanced_parallel_consistency(size):
    """Verify advanced pipeline consistency across batch sizes.

    Tested batch sizes include:
        - 1,023 strings, immediately below the parallel threshold.
        - 1,024 strings, at the parallel threshold.
        - 1,025 strings, immediately above the parallel threshold.
        - 10,000 strings, representing a larger batch workload.

    Compare three processing approaches:
        1. Sequential batch cleaning.
        2. Parallel-enabled batch cleaning.
        3. Individual single-string cleaning.

    All three approaches must produce identical results in
    the same order.

    Unique numeric identifiers help detect unexpected output
    reordering because number removal is not enabled.

    This test verifies output equivalence across threshold
    boundaries without directly inspecting worker threads
    or internal scheduling decisions.
    """
    texts = [f"“Café” — Hello {i} @john #python" for i in range(size)]

    options = {
        **ADVANCED_OPTIONS,
        "lowercase": True,
        "whitespace": True,
    }

    sequential = fc.clean_batch(
        texts,
        **options,
        parallel=False,
    )

    parallel = fc.clean_batch(
        texts,
        **options,
        parallel=True,
    )

    individual = [fc.clean(text, **options) for text in texts]

    assert sequential == parallel == individual
