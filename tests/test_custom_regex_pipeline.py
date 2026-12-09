"""Tests for custom regex integration in the functional cleaning pipeline.

Exercise clean() and clean_batch() with empty, single, and ordered rules,
Unicode patterns, capture substitutions, and all built-in filters. Verify
pipeline ordering, batch equivalence, indexed pattern errors, argument
validation, and preservation of caller-owned inputs.

The tests check observable behavior rather than regex compilation counts
or internal parallel scheduling.
"""

import fastclean as fc
import pytest

# ==========================================
# Default and empty configurations
# ==========================================


@pytest.mark.parametrize("rules", [None, []])
def test_clean_empty_rules(rules):
    """Verify that None and an empty rule list leave individual text unchanged."""
    assert (
        fc.clean(
            "Hello123",
            custom_regex=rules,
        )
        == "Hello123"
    )


@pytest.mark.parametrize("rules", [None, []])
@pytest.mark.parametrize("parallel", [False, True])
def test_clean_batch_empty_rules(rules, parallel):
    """Verify that empty rule configurations preserve batch output in both modes."""
    texts = ["Hello123", "World456"]

    assert (
        fc.clean_batch(
            texts,
            custom_regex=rules,
            parallel=parallel,
        )
        == texts
    )


# ==========================================
# Individual custom regex rules
# ==========================================


@pytest.mark.parametrize(
    "text, pattern, replacement, expected",
    [
        ("Hello123", r"\d+", "", "Hello"),
        ("Hello123", r"\d+", "NUM", "HelloNUM"),
        ("Hello World", r"\d+", "", "Hello World"),
        ("123456", r"\d+", "", ""),
        ("Hello   World", r"\s+", " ", "Hello World"),
        ("HELLO Hello", r"(?i)hello", "hi", "hi hi"),
        ("abc१२३", r"\d+", "", "abc"),
        ("Hello 世界", r"\p{Han}+", "World", "Hello World"),
        ("abc", "", "-", "-a-b-c-"),
        ("", "", "X", "X"),
    ],
)
def test_clean_custom_rule(
    text,
    pattern,
    replacement,
    expected,
):
    """Verify single-rule removal and replacement, including Unicode and empty patterns."""
    assert (
        fc.clean(
            text,
            custom_regex=[(pattern, replacement)],
        )
        == expected
    )


# ==========================================
# Multiple ordered rules
# ==========================================


@pytest.mark.parametrize(
    "text, rules, expected",
    [
        (
            "Order123",
            [
                (r"\d+", "ID"),
                (r"OrderID", "Purchase"),
            ],
            "Purchase",
        ),
        (
            "Order123",
            [
                (r"OrderID", "Purchase"),
                (r"\d+", "ID"),
            ],
            "OrderID",
        ),
        (
            "abc",
            [
                ("a", "b"),
                ("b", "c"),
            ],
            "ccc",
        ),
        (
            "abc123",
            [
                (r"\d+", ""),
                (r"[a-z]+", "TEXT"),
            ],
            "TEXT",
        ),
        (
            "Hello123",
            [
                ("missing", "X"),
                (r"\d+", ""),
                ("absent", "Y"),
            ],
            "Hello",
        ),
        (
            "a",
            [
                ("a", "b"),
                ("b", "a"),
            ],
            "a",
        ),
    ],
)
def test_clean_ordered_rules(text, rules, expected):
    """Verify that rules execute in list order and consume preceding rule outputs."""
    assert (
        fc.clean(
            text,
            custom_regex=rules,
        )
        == expected
    )


# ==========================================
# Capture group transformations
# ==========================================


@pytest.mark.parametrize(
    "text, pattern, replacement, expected",
    [
        (
            "John Smith",
            r"(\w+) (\w+)",
            "${2}, ${1}",
            "Smith, John",
        ),
        (
            "John Smith",
            r"(?P<first>\w+) (?P<last>\w+)",
            "${last}, ${first}",
            "Smith, John",
        ),
        (
            "Order123",
            r"Order(\d+)",
            "ID-${1}",
            "ID-123",
        ),
        (
            "2026-12-08",
            r"(\d{4})-(\d{2})-(\d{2})",
            "${3}/${2}/${1}",
            "08/12/2026",
        ),
        (
            "abc123",
            r"\d+",
            "<$0>",
            "abc<123>",
        ),
        (
            "100",
            r"\d+",
            "$$",
            "$",
        ),
    ],
)
def test_clean_capture_groups(
    text,
    pattern,
    replacement,
    expected,
):
    """Verify numbered and named captures, whole-match references, and literal dollars."""
    assert (
        fc.clean(
            text,
            custom_regex=[(pattern, replacement)],
        )
        == expected
    )


# ==========================================
# Pipeline execution ordering
# ==========================================


@pytest.mark.parametrize(
    "text, options, rules, expected",
    [
        # HTML before custom regex
        (
            "<p>Hello</p>",
            {"html": True},
            [("Hello", "World")],
            "World",
        ),
        # Unicode normalization before custom regex
        (
            "Cafe\u0301",
            {"unicode": True},
            [("Café", "Coffee")],
            "Coffee",
        ),
        # Control character removal before custom regex
        (
            "Hel\x00lo",
            {"control_chars": True},
            [("Hello", "World")],
            "World",
        ),
        # Emoji removal before custom regex
        (
            "Hello🌍World",
            {"emojis": True},
            [("HelloWorld", "Python")],
            "Python",
        ),
        # URL removal before custom regex
        (
            "Hello https://example.com",
            {"urls": True},
            [(r"Hello $", "World")],
            "World",
        ),
        # Email removal before custom regex
        (
            "Contact user@example.com",
            {"emails": True},
            [(r"Contact $", "Done")],
            "Done",
        ),
        # Mention removal before custom regex
        (
            "Hello @john",
            {"mentions": True},
            [(r"Hello $", "World")],
            "World",
        ),
        # Hashtag removal before custom regex
        (
            "Hello #python",
            {"hashtags": True},
            [(r"Hello $", "World")],
            "World",
        ),
        # Accent stripping before custom regex
        (
            "Café",
            {"accents": True},
            [("Cafe", "Coffee")],
            "Coffee",
        ),
        # Quote normalization before custom regex
        (
            "“Hello”",
            {"quotes": True},
            [(r'"Hello"', "World")],
            "World",
        ),
        # Dash normalization before custom regex
        (
            "Hello—World",
            {"dashes": True},
            [("Hello-World", "Python")],
            "Python",
        ),
        # Custom regex before punctuation removal
        (
            "ABC-123",
            {"punctuation": True},
            [("-", " ")],
            "ABC 123",
        ),
        # Custom regex before number removal
        (
            "ABC123",
            {"numbers": True},
            [(r"\d+", "NUM")],
            "ABCNUM",
        ),
        # Custom regex before lowercase
        (
            "HELLO",
            {"lowercase": True},
            [("HELLO", "WORLD")],
            "world",
        ),
        # Custom regex before whitespace normalization
        (
            "Hello World",
            {"whitespace": True},
            [("World", "   Python   ")],
            "Hello Python",
        ),
    ],
)
def test_custom_regex_pipeline_order(
    text,
    options,
    rules,
    expected,
):
    """Verify the position of custom regex relative to each built-in filter.

    Each case isolates one filter to check its ordering relative to regex.
    The first eleven filters precede regex; punctuation, numbers, lowercase,
    and whitespace follow it."""
    assert (
        fc.clean(
            text,
            custom_regex=rules,
            **options,
        )
        == expected
    )


# ==========================================
# Complete pipeline integration
# ==========================================


# Enable all fifteen built-in filters for integration tests.
ALL_FILTERS = {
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


@pytest.mark.parametrize(
    "text, rules, expected",
    [
        (
            "<p>“CAFÉ” — Order ABC123 🌍</p>",
            [
                (r"[A-Z]+\d+", ""),
                ("Order", "Purchase"),
            ],
            "cafe purchase",
        ),
        (
            "<p>HELLO123 @john #python 🚀</p>",
            [
                (r"\d+", ""),
                ("HELLO", "WORLD"),
            ],
            "world",
        ),
        (
            "<div>Contact user@example.com https://example.com</div>",
            [
                ("Contact", "DONE"),
            ],
            "done",
        ),
        (
            "<p>“CAFÉ”\x00 — Product456 🌍</p>",
            [
                (r"Product\d+", "ITEM"),
            ],
            "cafe item",
        ),
    ],
)
def test_clean_all_filters_with_regex(
    text,
    rules,
    expected,
):
    """Verify explicit expected outputs with all fifteen built-in filters and regex."""
    assert (
        fc.clean(
            text,
            custom_regex=rules,
            **ALL_FILTERS,
        )
        == expected
    )


# ==========================================
# Batch processing
# ==========================================


@pytest.mark.parametrize("parallel", [False, True])
@pytest.mark.parametrize(
    "texts, rules, expected",
    [
        (
            ["abc123", "def456"],
            [(r"\d+", "")],
            ["abc", "def"],
        ),
        (
            ["Order123", "Order456"],
            [
                (r"\d+", "ID"),
                ("OrderID", "Purchase"),
            ],
            ["Purchase", "Purchase"],
        ),
        (
            ["John Smith", "Jane Doe"],
            [(r"(\w+) (\w+)", "${2}, ${1}")],
            ["Smith, John", "Doe, Jane"],
        ),
        (
            [],
            [(r"\d+", "")],
            [],
        ),
    ],
)
def test_clean_batch_custom_regex(
    texts,
    rules,
    expected,
    parallel,
):
    """Verify ordered custom rules and capture replacements in batch mode."""
    assert (
        fc.clean_batch(
            texts,
            custom_regex=rules,
            parallel=parallel,
        )
        == expected
    )


# ==========================================
# Parallel threshold boundaries
# ==========================================


@pytest.mark.parametrize(
    "size",
    [0, 1, 100, 1023, 1024, 1025, 10_000],
)
def test_custom_regex_batch_threshold(size):
    """Verify ordered output across the parallel threshold and both execution modes.

    Sizes include empty and singleton batches and the 1023, 1024, and 1025
    boundaries. This checks results, not internal thread scheduling."""
    texts = [f"<p>Order {i} 🌍</p>" for i in range(size)]

    expected = [f"purchase-{i}" for i in range(size)]

    options = {
        "html": True,
        "emojis": True,
        "lowercase": True,
        "whitespace": True,
        "custom_regex": [
            (r"Order (\d+)", "Purchase-${1}"),
        ],
    }

    sequential = fc.clean_batch(
        texts,
        parallel=False,
        **options,
    )

    parallel = fc.clean_batch(
        texts,
        parallel=True,
        **options,
    )

    assert sequential == expected
    assert parallel == expected
    assert sequential == parallel


# ==========================================
# Single and batch equivalence
# ==========================================


@pytest.mark.parametrize("parallel", [False, True])
@pytest.mark.parametrize(
    "options",
    [
        {
            "custom_regex": [
                (r"\d+", "NUM"),
                ("Hello", "World"),
            ],
        },
        {
            **ALL_FILTERS,
            "custom_regex": [
                (r"\d+", "NUM"),
                ("HELLO", "WORLD"),
            ],
        },
    ],
)
def test_custom_regex_pipeline_equivalence(
    options,
    parallel,
):
    """Verify batch output against individual cleaning for mixed Unicode samples.

    Repeating the samples creates a batch above the parallel threshold."""
    samples = [
        "<p>“CAFÉ” — HELLO123 🌍</p>",
        "Hello456 @john #python",
        "Contact user@example.com",
        "नमस्ते दुनिया",
        "世界１２３",
        "",
    ]

    expected_samples = [fc.clean(text, **options) for text in samples]

    texts = samples * 512
    expected = expected_samples * 512

    assert (
        fc.clean_batch(
            texts,
            parallel=parallel,
            **options,
        )
        == expected
    )


# ==========================================
# Invalid regex patterns
# ==========================================


# Each entry pairs a rule list with the index of its invalid pattern.
INVALID_RULES = [
    (
        [("[", "X")],
        0,
    ),
    (
        [
            (r"\d+", ""),
            ("(", "X"),
        ],
        1,
    ),
    (
        [
            ("Hello", "World"),
            (r"\d+", ""),
            (r"(a)\1", "X"),
        ],
        2,
    ),
]


@pytest.mark.parametrize("rules, index", INVALID_RULES)
def test_clean_invalid_custom_regex(rules, index):
    """Verify that invalid patterns report their zero-based rule index."""
    with pytest.raises(
        ValueError,
        match=rf"Invalid regex pattern at custom_regex\[{index}\]",
    ):
        fc.clean(
            "Hello123",
            custom_regex=rules,
        )


@pytest.mark.parametrize("parallel", [False, True])
@pytest.mark.parametrize("rules, index", INVALID_RULES)
def test_clean_batch_invalid_custom_regex(
    rules,
    index,
    parallel,
):
    """Verify indexed regex errors in both batch execution modes."""
    with pytest.raises(
        ValueError,
        match=rf"Invalid regex pattern at custom_regex\[{index}\]",
    ):
        fc.clean_batch(
            ["Hello123"] * 2048,
            custom_regex=rules,
            parallel=parallel,
        )


@pytest.mark.parametrize("rules, index", INVALID_RULES)
def test_empty_batch_invalid_custom_regex(
    rules,
    index,
):
    """Verify that invalid rules are rejected even when no texts are supplied."""
    with pytest.raises(
        ValueError,
        match=rf"Invalid regex pattern at custom_regex\[{index}\]",
    ):
        fc.clean_batch(
            [],
            custom_regex=rules,
        )


# ==========================================
# Invalid argument types
# ==========================================


# Invalid Python argument types, distinct from invalid regex syntax.
INVALID_ARGUMENTS = [
    123,
    True,
    [123],
    [(123, "X")],
    [(r"\d+", None)],
    [(r"\d+", 123)],
]


@pytest.mark.parametrize("rules", INVALID_ARGUMENTS)
def test_clean_invalid_custom_regex_arguments(rules):
    """Verify that malformed rule argument types raise TypeError for clean()."""
    with pytest.raises(TypeError):
        fc.clean(
            "Hello123",
            custom_regex=rules,
        )


@pytest.mark.parametrize("rules", INVALID_ARGUMENTS)
def test_clean_batch_invalid_custom_regex_arguments(rules):
    """Verify that malformed rule argument types raise TypeError for clean_batch()."""
    with pytest.raises(TypeError):
        fc.clean_batch(
            ["Hello123"],
            custom_regex=rules,
        )


# ==========================================
# Input immutability
# ==========================================


def test_custom_regex_rules_unchanged():
    """Verify that individual cleaning does not modify the supplied rule list."""
    rules = [
        (r"\d+", "ID"),
        ("OrderID", "Purchase"),
    ]

    original = rules.copy()

    result = fc.clean(
        "Order123",
        custom_regex=rules,
    )

    assert result == "Purchase"
    assert rules == original


def test_custom_regex_batch_inputs_unchanged():
    """Verify that batch cleaning preserves both inputs and returns a new list."""
    texts = ["Order123", "Order456"] * 2048

    rules = [
        (r"\d+", "ID"),
        ("OrderID", "Purchase"),
    ]

    original_texts = texts.copy()
    original_rules = rules.copy()

    result = fc.clean_batch(
        texts,
        custom_regex=rules,
        parallel=True,
    )

    assert result == ["Purchase", "Purchase"] * 2048
    assert texts == original_texts
    assert rules == original_rules
    assert result is not texts
