import fastclean as fc
import pytest

# ==========================================
# Basic regex removal
# ==========================================


@pytest.mark.parametrize(
    "text, pattern, expected",
    [
        ("Hello123 World456", r"\d+", "Hello World"),
        ("Hello World", r"\d+", "Hello World"),
        ("123456", r"\d+", ""),
        ("abc123def456", r"\d+", "abcdef"),
        ("Hello   World", r"\s+", "HelloWorld"),
        ("abcABC", r"[a-z]+", "ABC"),
        ("Hello, World!", r"[!,]", "Hello World"),
        ("foo bar baz", r"foo|baz", " bar "),
        ("abc123", r"^abc", "123"),
        ("abc123", r"123$", "abc"),
        ("Hello World", r"\bWorld\b", "Hello "),
        ("a1b2c3", r"[0-9]", "abc"),
    ],
)
def test_remove_regex(text, pattern, expected):
    assert fc.remove_regex(text, pattern) == expected


# ==========================================
# Unicode regex removal
# ==========================================


@pytest.mark.parametrize(
    "text, pattern, expected",
    [
        ("Hello नमस्ते 世界", r"\p{Latin}+", " नमस्ते 世界"),
        ("Hello 世界", r"\p{Han}+", "Hello "),
        ("Hello नमस्ते", r"\p{Devanagari}+", "Hello "),
        ("abc१२३", r"\d+", "abc"),
        ("abc１２３", r"\d+", "abc"),
        ("Café123", r"\p{N}+", "Café"),
        ("Hello 世界 123", r"\p{L}+", "  123"),
        ("Hello\u00a0World", r"\s+", "HelloWorld"),
    ],
)
def test_remove_regex_unicode(text, pattern, expected):
    assert fc.remove_regex(text, pattern) == expected


# ==========================================
# Basic regex replacement
# ==========================================


@pytest.mark.parametrize(
    "text, pattern, replacement, expected",
    [
        ("Hello     World", r"\s+", " ", "Hello World"),
        ("abc123", r"\d+", "NUM", "abcNUM"),
        ("123 456", r"\d+", "X", "X X"),
        ("Hello World", r"\d+", "X", "Hello World"),
        ("abc123", r"\d+", "", "abc"),
        ("foo bar foo", r"foo", "baz", "baz bar baz"),
        ("a1b2c3", r"\d", "-", "a-b-c-"),
        ("Hello, World!", r"[!,]", "", "Hello World"),
        ("abc", r".+", "replacement", "replacement"),
        ("Café", r"é", "e", "Cafe"),
        ("Hello 世界", r"\p{Han}+", "World", "Hello World"),
        ("100", r"\d+", "$$", "$"),
    ],
)
def test_replace_regex(text, pattern, replacement, expected):
    assert fc.replace_regex(text, pattern, replacement) == expected


# ==========================================
# Capture group replacement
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
            r"(\w+) (\w+)",
            "$2, $1",
            "Smith, John",
        ),
        (
            "John Smith",
            r"(?P<first>\w+) (?P<last>\w+)",
            "${last}, ${first}",
            "Smith, John",
        ),
        (
            "2026-12-08",
            r"(\d{4})-(\d{2})-(\d{2})",
            "${3}/${2}/${1}",
            "08/12/2026",
        ),
        (
            "abc123",
            r"(\d+)",
            "[${1}]",
            "abc[123]",
        ),
        (
            "abc123",
            r"\d+",
            "<$0>",
            "abc<123>",
        ),
        (
            "foo bar",
            r"(\w+)",
            "${1}-${1}",
            "foo-foo bar-bar",
        ),
        (
            "a1 b2",
            r"([a-z])(\d)",
            "${2}${1}",
            "1a 2b",
        ),
    ],
)
def test_replace_regex_capture_groups(
    text,
    pattern,
    replacement,
    expected,
):
    assert fc.replace_regex(text, pattern, replacement) == expected


# ==========================================
# Regex flags
# ==========================================


@pytest.mark.parametrize(
    "text, pattern, replacement, expected",
    [
        (
            "HELLO Hello hello",
            r"(?i)hello",
            "hi",
            "hi hi hi",
        ),
        (
            "foo\nbar\nfoo",
            r"(?m)^foo$",
            "X",
            "X\nbar\nX",
        ),
        (
            "a\nb",
            r"(?s)a.b",
            "X",
            "X",
        ),
        (
            "abc123",
            r"(?x) [a-z]+ \d+",
            "X",
            "X",
        ),
        (
            "abcABC",
            r"(?i:abc)",
            "X",
            "XX",
        ),
        (
            "a\nb",
            r"a.b",
            "X",
            "a\nb",
        ),
    ],
)
def test_regex_flags(text, pattern, replacement, expected):
    assert fc.replace_regex(text, pattern, replacement) == expected


# ==========================================
# Edge cases
# ==========================================


def test_remove_empty_text():
    assert fc.remove_regex("", r"\d+") == ""


def test_replace_empty_text():
    assert fc.replace_regex("", r"\d+", "X") == ""


def test_remove_empty_pattern():
    assert fc.remove_regex("abc", "") == "abc"


def test_replace_empty_pattern():
    assert fc.replace_regex("abc", "", "-") == "-a-b-c-"


def test_replace_empty_text_and_pattern():
    assert fc.replace_regex("", "", "X") == "X"


def test_replace_empty_replacement():
    assert fc.replace_regex("abc123", r"\d+", "") == "abc"


def test_replace_unicode_empty_pattern():
    assert fc.replace_regex("é世", "", "-") == "-é-世-"


def test_replace_long_text():
    text = "abc123 " * 10_000
    expected = "abcX " * 10_000

    assert fc.replace_regex(text, r"\d+", "X") == expected


# ==========================================
# Invalid regex patterns
# ==========================================


INVALID_PATTERNS = [
    "[",
    "(",
    "*",
    r"\q",
    r"(?<=abc)def",
    r"abc(?=def)",
    r"(a)\1",
    r"a{5,2}",
]


@pytest.mark.parametrize("pattern", INVALID_PATTERNS)
def test_remove_regex_invalid_pattern(pattern):
    with pytest.raises(
        ValueError,
        match="Invalid regex pattern",
    ):
        fc.remove_regex("example", pattern)


@pytest.mark.parametrize("pattern", INVALID_PATTERNS)
def test_replace_regex_invalid_pattern(pattern):
    with pytest.raises(
        ValueError,
        match="Invalid regex pattern",
    ):
        fc.replace_regex("example", pattern, "X")


# ==========================================
# Python argument validation
# ==========================================


@pytest.mark.parametrize(
    "text, pattern",
    [
        (None, r"\d+"),
        (123, r"\d+"),
        ("abc123", None),
    ],
)
def test_remove_regex_invalid_arguments(text, pattern):
    with pytest.raises(TypeError):
        fc.remove_regex(text, pattern)


@pytest.mark.parametrize(
    "text, pattern, replacement",
    [
        (None, r"\d+", "X"),
        ("abc123", 123, "X"),
        ("abc123", r"\d+", None),
    ],
)
def test_replace_regex_invalid_arguments(
    text,
    pattern,
    replacement,
):
    with pytest.raises(TypeError):
        fc.replace_regex(text, pattern, replacement)
