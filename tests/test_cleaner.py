"""Behavioral tests for FastClean's reusable Cleaner API.

Cover default behavior, all 15 built-in filters, custom regex rules,
configuration ownership, repeated calls, batch ordering and equivalence,
input validation, and shared-instance use across Python threads.

Functional API comparisons check compatibility; explicit expected outputs
check selected transformation semantics independently. These tests do not
measure regex compilation frequency, performance, or internal GIL behavior.
"""

from concurrent.futures import ThreadPoolExecutor

import fastclean as fc
import pytest

# ==========================================
# Shared test configuration
# ==========================================

# Representative input for each built-in filter.
FILTER_CASES = [
    ("urls", "Visit https://example.com today"),
    ("emails", "Contact user@example.com today"),
    ("punctuation", "Hello, world!"),
    ("numbers", "Order 123 and 456"),
    ("whitespace", "  Hello   world  \n"),
    ("unicode", "Cafe\u0301"),
    ("lowercase", "HELLO World"),
    ("accents", "Café naïve résumé"),
    ("control_chars", "Hello\x00World\x07"),
    ("mentions", "Hello @username"),
    ("hashtags", "Hello #Python"),
    ("quotes", "“Hello” ‘world’"),
    ("dashes", "Hello—world–test"),
    ("html", "<p>Hello <b>world</b></p>"),
    ("emojis", "Hello 😀 world 🚀"),
]

# Enable all 15 built-in filters.
ALL_FILTERS = {name: True for name, _ in FILTER_CASES}

# Mixed ASCII, Unicode, markup, and empty inputs for equivalence tests.
SAMPLE_TEXTS = [
    "",
    "Plain text",
    "  HELLO   WORLD  ",
    "Order 123 and 456",
    "Visit https://example.com",
    "Contact user@example.com",
    "Café naïve résumé",
    "Cafe\u0301",
    "<p>Hello <b>world</b></p>",
    "Hello @user #Python 😀",
    "“Quoted”—text",
    "Hello\x00World",
    "नमस्ते दुनिया",
    "你好世界",
]

# Ordered rules whose later replacements depend on earlier results.
CUSTOM_RULES = [
    (r"\bOrder\b", "Item"),
    (r"\d+", "NUMBER"),
    (r"NUMBER", "[ID]"),
]


# ==========================================
# Default behavior
# ==========================================


@pytest.mark.parametrize("text", SAMPLE_TEXTS)
def test_default_cleaner_preserves_text(text):
    """Verify that the default Cleaner preserves each representative input."""
    cleaner = fc.Cleaner()

    assert cleaner.clean(text) == text


def test_default_cleaner_preserves_batch():
    """Verify that default batch cleaning preserves all input strings and order."""
    cleaner = fc.Cleaner()

    assert cleaner.clean_batch(SAMPLE_TEXTS) == SAMPLE_TEXTS


def test_cleaner_class_module():
    """Verify that Cleaner is exposed under the public fastclean module."""
    assert fc.Cleaner.__module__ == "fastclean"


# ==========================================
# Built-in filters
# ==========================================


@pytest.mark.parametrize("option,text", FILTER_CASES)
def test_individual_filter_equivalence(option, text):
    """Compare each of the 15 built-in filters with the functional API."""
    options = {option: True}
    cleaner = fc.Cleaner(**options)

    assert cleaner.clean(text) == fc.clean(text, **options)


@pytest.mark.parametrize("text", SAMPLE_TEXTS)
def test_all_filters_equivalence(text):
    """Compare the complete built-in pipeline with the functional API."""
    cleaner = fc.Cleaner(**ALL_FILTERS)

    assert cleaner.clean(text) == fc.clean(text, **ALL_FILTERS)


def test_combined_filters_expected_output():
    """Verify the expected output of combined case, whitespace, punctuation, and number filters."""
    cleaner = fc.Cleaner(
        lowercase=True,
        whitespace=True,
        punctuation=True,
        numbers=True,
    )

    assert cleaner.clean("  HELLO,   WORLD! 123  ") == "hello world"


# ==========================================
# Custom regex transformations
# ==========================================


@pytest.mark.parametrize("text", SAMPLE_TEXTS)
def test_custom_regex_equivalence(text):
    """Compare reusable custom regex transformations with functional cleaning."""
    cleaner = fc.Cleaner(custom_regex=CUSTOM_RULES)

    assert cleaner.clean(text) == fc.clean(text, custom_regex=CUSTOM_RULES)


def test_custom_regex_rule_order():
    """Verify that later rules operate on the output of earlier rules."""
    cleaner = fc.Cleaner(custom_regex=CUSTOM_RULES)

    assert cleaner.clean("Order 123") == "Item [ID]"


def test_custom_regex_capture_groups():
    """Verify numbered capture references in Rust regex replacements."""
    cleaner = fc.Cleaner(
        custom_regex=[
            (r"(\w+), (\w+)", "$2 $1"),
        ]
    )

    assert cleaner.clean("Doe, Jane") == "Jane Doe"


def test_custom_regex_named_capture_groups():
    """Verify named capture references in regex replacements."""
    cleaner = fc.Cleaner(
        custom_regex=[
            (
                r"(?P<last>\w+), (?P<first>\w+)",
                "${first} ${last}",
            ),
        ]
    )

    assert cleaner.clean("Doe, Jane") == "Jane Doe"


def test_custom_regex_literal_dollar():
    """Verify that a doubled dollar sign produces a literal dollar sign."""
    cleaner = fc.Cleaner(custom_regex=[(r"PRICE", "$$100")])

    assert cleaner.clean("PRICE") == "$100"


def test_custom_regex_removal():
    """Verify that an empty replacement removes matching text."""
    cleaner = fc.Cleaner(custom_regex=[(r"\d+", "")])

    assert cleaner.clean("abc123def") == "abcdef"


@pytest.mark.parametrize("rules", [None, []])
def test_empty_custom_regex(rules):
    """Verify that None and an empty rule list leave built-in cleaning unaffected."""
    cleaner = fc.Cleaner(
        lowercase=True,
        custom_regex=rules,
    )

    assert cleaner.clean("HELLO 123") == "hello 123"


@pytest.mark.parametrize("text", SAMPLE_TEXTS)
def test_complete_pipeline_equivalence(text):
    """Compare all built-in filters and custom rules with the functional API."""
    options = {
        **ALL_FILTERS,
        "custom_regex": CUSTOM_RULES,
    }

    cleaner = fc.Cleaner(**options)

    assert cleaner.clean(text) == fc.clean(text, **options)


def test_custom_regex_pipeline_position():
    """Verify that regex rules run before number removal, punctuation removal, and lowercasing."""
    cleaner = fc.Cleaner(
        custom_regex=[(r"\d+", "NUMBER!")],
        numbers=True,
        punctuation=True,
        lowercase=True,
        whitespace=True,
    )

    assert cleaner.clean("Order 123") == "order number"


# ==========================================
# Configuration and reuse
# ==========================================


def test_configuration_is_immutable():
    """Verify that assigning a filter attribute fails and behavior remains unchanged."""
    cleaner = fc.Cleaner(lowercase=True)

    with pytest.raises(AttributeError):
        cleaner.lowercase = False

    assert cleaner.clean("HELLO") == "hello"


def test_instances_have_independent_configuration():
    """Verify that separate Cleaner instances retain independent configurations."""
    first = fc.Cleaner(lowercase=True)
    second = fc.Cleaner(custom_regex=[(r"\d+", "ID")])

    assert first.clean("HELLO 123") == "hello 123"
    assert second.clean("HELLO 123") == "HELLO ID"


def test_constructor_owns_custom_regex_configuration():
    """Verify that modifying the original Python rule list does not affect an existing Cleaner."""
    rules = [(r"\d+", "NUMBER")]
    cleaner = fc.Cleaner(custom_regex=rules)

    rules[0] = (r"\d+", "CHANGED")
    rules.append((r"NUMBER", "MODIFIED"))

    assert cleaner.clean("Order 123") == "Order NUMBER"


def test_repeated_single_string_calls():
    """Verify consistent results across 100 calls to one Cleaner instance."""
    cleaner = fc.Cleaner(
        lowercase=True,
        custom_regex=[(r"\d+", "NUMBER")],
    )

    for index in range(100):
        assert cleaner.clean(f"ORDER {index}") == "order number"


def test_repeated_batch_calls():
    """Verify consistent results across repeated batches using one Cleaner."""
    cleaner = fc.Cleaner(custom_regex=[(r"\d+", "ID")])

    for index in range(10):
        texts = [f"Order {index}"] * 1024

        assert cleaner.clean_batch(texts) == (["Order ID"] * 1024)


def test_mixed_single_and_batch_calls():
    """Verify that alternating single and batch calls preserves configuration."""
    cleaner = fc.Cleaner(lowercase=True)

    assert cleaner.clean("FIRST") == "first"

    assert cleaner.clean_batch(["SECOND", "THIRD"]) == ["second", "third"]

    assert cleaner.clean("FOURTH") == "fourth"


# ==========================================
# Batch execution
# ==========================================


@pytest.mark.parametrize("parallel", [False, True])
def test_empty_batch(parallel):
    """Verify empty batch behavior with either parallel setting."""
    cleaner = fc.Cleaner(**ALL_FILTERS)

    assert cleaner.clean_batch([], parallel=parallel) == []


@pytest.mark.parametrize("size", [0, 1, 1023, 1024, 1025, 10000])
@pytest.mark.parametrize("parallel", [False, True])
@pytest.mark.parametrize("use_regex", [False, True])
def test_batch_threshold_and_equivalence(size, parallel, use_regex):
    """Compare batch and individual outputs across sizes, execution modes, and regex settings.

    Includes the 1,024-item parallel threshold and adjacent sizes.
    Checks output consistency, not internal thread scheduling.
    """
    options = {
        "lowercase": True,
        "whitespace": True,
        "urls": True,
    }

    if use_regex:
        options["custom_regex"] = CUSTOM_RULES

    cleaner = fc.Cleaner(**options)

    texts = [f"  Order {index} ITEM_{index}  " for index in range(size)]

    expected = fc.clean_batch(
        texts,
        parallel=parallel,
        **options,
    )

    actual = cleaner.clean_batch(texts, parallel=parallel)

    assert actual == expected

    assert actual == [cleaner.clean(text) for text in texts]


def test_parallel_batch_preserves_order():
    """Verify that parallel-enabled batch cleaning preserves distinct input positions."""
    cleaner = fc.Cleaner(lowercase=True)

    texts = [f"ITEM_{index}" for index in range(4096)]

    expected = [f"item_{index}" for index in range(4096)]

    assert cleaner.clean_batch(texts, parallel=True) == expected


@pytest.mark.parametrize("parallel", [False, True])
def test_complete_pipeline_batch(parallel):
    """Compare complete pipeline batch outputs with the functional API in both modes."""
    options = {
        **ALL_FILTERS,
        "custom_regex": CUSTOM_RULES,
    }

    cleaner = fc.Cleaner(**options)
    texts = SAMPLE_TEXTS * 100

    assert cleaner.clean_batch(texts, parallel=parallel) == fc.clean_batch(
        texts,
        parallel=parallel,
        **options,
    )


def test_default_parallel_argument():
    """Verify that omitting parallel produces the same output as parallel=True."""
    cleaner = fc.Cleaner(lowercase=True)
    texts = ["HELLO", "WORLD"] * 1024

    assert cleaner.clean_batch(texts) == (cleaner.clean_batch(texts, parallel=True))


# ==========================================
# Error handling
# ==========================================


@pytest.mark.parametrize("pattern", ["(", "[", "*", r"(?=abc)", r"(a)\1"])
def test_invalid_regex_pattern(pattern):
    """Verify constructor rejection of malformed or unsupported patterns with the rule index."""
    with pytest.raises(ValueError, match=r"custom_regex\[0\]"):
        fc.Cleaner(custom_regex=[(pattern, "")])


def test_invalid_regex_rule_index():
    """Verify that an invalid second rule reports its zero-based index."""
    with pytest.raises(ValueError, match=r"custom_regex\[1\]"):
        fc.Cleaner(
            custom_regex=[
                (r"\d+", "NUMBER"),
                ("(", ""),
            ]
        )


@pytest.mark.parametrize(
    "rules,expected_exception",
    [
        (123, TypeError),
        ([123], TypeError),
        ([("pattern",)], ValueError),
        ([("pattern", 123)], TypeError),
        ([(123, "replacement")], TypeError),
    ],
)
def test_invalid_custom_regex_argument(rules, expected_exception):
    """Verify the expected exception for each malformed rule configuration.

    Incorrect tuple length raises ValueError; incompatible types raise TypeError.
    """
    with pytest.raises(expected_exception):
        fc.Cleaner(custom_regex=rules)


def test_constructor_rejects_positional_options():
    """Verify that constructor configuration is keyword-only."""
    with pytest.raises(TypeError):
        fc.Cleaner(True)


def test_constructor_rejects_unknown_option():
    """Verify that unsupported constructor keywords raise TypeError."""
    with pytest.raises(TypeError):
        fc.Cleaner(unknown_option=True)


@pytest.mark.parametrize("value", [None, 123, b"text", ["text"]])
def test_invalid_single_string_input(value):
    """Verify rejection of non-string inputs to clean()."""
    cleaner = fc.Cleaner()

    with pytest.raises(TypeError):
        cleaner.clean(value)


@pytest.mark.parametrize("value", [None, 123, ["valid", 123]])
def test_invalid_batch_input(value):
    """Verify rejection of invalid batch containers or non-string elements."""
    cleaner = fc.Cleaner()

    with pytest.raises(TypeError):
        cleaner.clean_batch(value)


def test_batch_parallel_is_keyword_only():
    """Verify that parallel cannot be supplied as a positional argument."""
    cleaner = fc.Cleaner()

    with pytest.raises(TypeError):
        cleaner.clean_batch(["text"], False)


def test_methods_reject_configuration_overrides():
    """Verify that cleaning methods reject per-call filter configuration overrides."""
    cleaner = fc.Cleaner()

    with pytest.raises(TypeError):
        cleaner.clean("HELLO", lowercase=True)

    with pytest.raises(TypeError):
        cleaner.clean_batch(["HELLO"], lowercase=True)


# ==========================================
# Concurrent instance reuse
# ==========================================


def test_shared_cleaner_across_python_threads():
    """Verify consistent single-string results when Python threads share one Cleaner.

    This checks shared-instance behavior, not simultaneous execution or GIL release.
    """
    cleaner = fc.Cleaner(
        lowercase=True,
        custom_regex=[(r"\d+", "NUMBER")],
    )

    texts = [f"ORDER {index}" for index in range(256)]

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(cleaner.clean, texts))

    assert results == ["order number"] * len(texts)


@pytest.mark.parametrize("parallel", [False, True])
def test_concurrent_batch_calls(parallel):
    """Verify consistent batch results when Python threads share one Cleaner.

    Exercises both parallel settings without asserting internal scheduling or GIL behavior.
    """
    cleaner = fc.Cleaner(
        lowercase=True,
        custom_regex=[(r"\d+", "NUMBER")],
    )

    batches = [
        [f"BATCH_{index} ORDER {item}" for item in range(2048)] for index in range(8)
    ]

    def process(texts):
        """Process one batch using the shared Cleaner and selected execution mode."""
        return cleaner.clean_batch(texts, parallel=parallel)

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(process, batches))

    expected = [["batch_number order number"] * 2048 for _ in batches]

    assert results == expected
