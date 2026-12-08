import fastclean as fc
import pytest

# ==========================================
# Basic batch regex removal
# ==========================================


@pytest.mark.parametrize("parallel", [False, True])
@pytest.mark.parametrize(
    "texts, pattern, expected",
    [
        (
            ["Hello123", "World456"],
            r"\d+",
            ["Hello", "World"],
        ),
        (
            ["Hello", "World"],
            r"\d+",
            ["Hello", "World"],
        ),
        (
            ["123", "456", "789"],
            r"\d+",
            ["", "", ""],
        ),
        (
            [],
            r"\d+",
            [],
        ),
        (
            ["", "", ""],
            r"\d+",
            ["", "", ""],
        ),
        (
            ["abc१२३", "abc１２３", "abc123"],
            r"\d+",
            ["abc", "abc", "abc"],
        ),
        (
            ["Hello 世界", "Python 世界"],
            r"\p{Han}+",
            ["Hello ", "Python "],
        ),
        (
            ["abc", "é世", ""],
            "",
            ["abc", "é世", ""],
        ),
    ],
)
def test_remove_regex_batch(
    texts,
    pattern,
    expected,
    parallel,
):
    assert (
        fc.remove_regex_batch(
            texts,
            pattern,
            parallel=parallel,
        )
        == expected
    )


# ==========================================
# Basic batch regex replacement
# ==========================================


@pytest.mark.parametrize("parallel", [False, True])
@pytest.mark.parametrize(
    "texts, pattern, replacement, expected",
    [
        (
            ["Order123", "Order456"],
            r"\d+",
            "NUM",
            ["OrderNUM", "OrderNUM"],
        ),
        (
            ["Hello   World", "Python\tRust"],
            r"\s+",
            " ",
            ["Hello World", "Python Rust"],
        ),
        (
            ["Hello", "World"],
            r"\d+",
            "X",
            ["Hello", "World"],
        ),
        (
            [],
            r"\d+",
            "X",
            [],
        ),
        (
            ["", ""],
            r"\d+",
            "X",
            ["", ""],
        ),
        (
            ["abc", "é世", ""],
            "",
            "-",
            ["-a-b-c-", "-é-世-", "-"],
        ),
        (
            ["100", "200"],
            r"\d+",
            "$$",
            ["$", "$"],
        ),
        (
            ["HELLO", "Hello", "hello"],
            r"(?i)hello",
            "hi",
            ["hi", "hi", "hi"],
        ),
    ],
)
def test_replace_regex_batch(
    texts,
    pattern,
    replacement,
    expected,
    parallel,
):
    assert (
        fc.replace_regex_batch(
            texts,
            pattern,
            replacement,
            parallel=parallel,
        )
        == expected
    )


# ==========================================
# Capture group replacement
# ==========================================


@pytest.mark.parametrize("parallel", [False, True])
@pytest.mark.parametrize(
    "texts, pattern, replacement, expected",
    [
        (
            ["John Smith", "Jane Doe"],
            r"(\w+) (\w+)",
            "${2}, ${1}",
            ["Smith, John", "Doe, Jane"],
        ),
        (
            ["John Smith", "Jane Doe"],
            r"(?P<first>\w+) (?P<last>\w+)",
            "${last}, ${first}",
            ["Smith, John", "Doe, Jane"],
        ),
        (
            ["2026-12-08", "2025-01-15"],
            r"(\d{4})-(\d{2})-(\d{2})",
            "${3}/${2}/${1}",
            ["08/12/2026", "15/01/2025"],
        ),
        (
            ["abc123", "def456"],
            r"\d+",
            "<$0>",
            ["abc<123>", "def<456>"],
        ),
    ],
)
def test_batch_capture_groups(
    texts,
    pattern,
    replacement,
    expected,
    parallel,
):
    assert (
        fc.replace_regex_batch(
            texts,
            pattern,
            replacement,
            parallel=parallel,
        )
        == expected
    )


# ==========================================
# Parallel threshold boundaries
# ==========================================


BATCH_SIZES = [
    0,
    1,
    100,
    1023,
    1024,
    1025,
    10_000,
]


@pytest.mark.parametrize("size", BATCH_SIZES)
def test_remove_regex_batch_threshold(size):
    texts = [f"Item-{i}: Product ABC123" for i in range(size)]

    expected = [f"Item-{i}: Product ABC" for i in range(size)]

    sequential = fc.remove_regex_batch(
        texts,
        r"123$",
        parallel=False,
    )

    parallel = fc.remove_regex_batch(
        texts,
        r"123$",
        parallel=True,
    )

    assert sequential == expected
    assert parallel == expected
    assert sequential == parallel


@pytest.mark.parametrize("size", BATCH_SIZES)
def test_replace_regex_batch_threshold(size):
    texts = [f"Order {i}" for i in range(size)]

    expected = [f"ID-{i}" for i in range(size)]

    sequential = fc.replace_regex_batch(
        texts,
        r"Order (\d+)",
        "ID-${1}",
        parallel=False,
    )

    parallel = fc.replace_regex_batch(
        texts,
        r"Order (\d+)",
        "ID-${1}",
        parallel=True,
    )

    assert sequential == expected
    assert parallel == expected
    assert sequential == parallel


# ==========================================
# Standalone and batch equivalence
# ==========================================


@pytest.mark.parametrize("parallel", [False, True])
@pytest.mark.parametrize(
    "pattern",
    [
        r"\d+",
        r"\p{Latin}+",
    ],
)
def test_remove_regex_batch_equivalence(
    pattern,
    parallel,
):
    samples = [
        "Hello123",
        "Café456",
        "नमस्ते१२३",
        "世界789",
        "",
        "No numbers",
    ]

    expected_samples = [fc.remove_regex(text, pattern) for text in samples]

    texts = samples * 512
    expected = expected_samples * 512

    assert (
        fc.remove_regex_batch(
            texts,
            pattern,
            parallel=parallel,
        )
        == expected
    )


@pytest.mark.parametrize("parallel", [False, True])
@pytest.mark.parametrize(
    "pattern, replacement",
    [
        (r"\d+", "NUM"),
        (r"(\w+) (\w+)", "${2}, ${1}"),
    ],
)
def test_replace_regex_batch_equivalence(
    pattern,
    replacement,
    parallel,
):
    samples = [
        "Hello123",
        "John Smith",
        "Jane Doe",
        "Café456",
        "नमस्ते दुनिया",
        "",
    ]

    expected_samples = [
        fc.replace_regex(
            text,
            pattern,
            replacement,
        )
        for text in samples
    ]

    texts = samples * 512
    expected = expected_samples * 512

    assert (
        fc.replace_regex_batch(
            texts,
            pattern,
            replacement,
            parallel=parallel,
        )
        == expected
    )


# ==========================================
# Invalid regex patterns
# ==========================================


INVALID_PATTERNS = [
    "[",
    "(",
    r"(?<=abc)def",
    r"(a)\1",
]


@pytest.mark.parametrize("parallel", [False, True])
@pytest.mark.parametrize("pattern", INVALID_PATTERNS)
def test_remove_regex_batch_invalid_pattern(
    pattern,
    parallel,
):
    with pytest.raises(
        ValueError,
        match="Invalid regex pattern",
    ):
        fc.remove_regex_batch(
            ["example"] * 2048,
            pattern,
            parallel=parallel,
        )


@pytest.mark.parametrize("parallel", [False, True])
@pytest.mark.parametrize("pattern", INVALID_PATTERNS)
def test_replace_regex_batch_invalid_pattern(
    pattern,
    parallel,
):
    with pytest.raises(
        ValueError,
        match="Invalid regex pattern",
    ):
        fc.replace_regex_batch(
            ["example"] * 2048,
            pattern,
            "X",
            parallel=parallel,
        )


# ==========================================
# Empty batch error handling
# ==========================================


@pytest.mark.parametrize("parallel", [False, True])
def test_remove_regex_empty_batch_invalid_pattern(
    parallel,
):
    with pytest.raises(
        ValueError,
        match="Invalid regex pattern",
    ):
        fc.remove_regex_batch(
            [],
            "[",
            parallel=parallel,
        )


@pytest.mark.parametrize("parallel", [False, True])
def test_replace_regex_empty_batch_invalid_pattern(
    parallel,
):
    with pytest.raises(
        ValueError,
        match="Invalid regex pattern",
    ):
        fc.replace_regex_batch(
            [],
            "[",
            "X",
            parallel=parallel,
        )


# ==========================================
# Python argument validation
# ==========================================


@pytest.mark.parametrize(
    "texts, pattern",
    [
        (None, r"\d+"),
        (123, r"\d+"),
        (["abc", 123], r"\d+"),
        (["abc"], None),
    ],
)
def test_remove_regex_batch_invalid_arguments(
    texts,
    pattern,
):
    with pytest.raises(TypeError):
        fc.remove_regex_batch(texts, pattern)


@pytest.mark.parametrize(
    "texts, pattern, replacement",
    [
        (None, r"\d+", "X"),
        (["abc", None], r"\d+", "X"),
        (["abc"], 123, "X"),
        (["abc"], r"\d+", None),
    ],
)
def test_replace_regex_batch_invalid_arguments(
    texts,
    pattern,
    replacement,
):
    with pytest.raises(TypeError):
        fc.replace_regex_batch(
            texts,
            pattern,
            replacement,
        )


# ==========================================
# Default execution mode
# ==========================================


def test_remove_regex_batch_default_parallel():
    texts = ["abc123", "def456"] * 2048

    assert fc.remove_regex_batch(
        texts,
        r"\d+",
    ) == fc.remove_regex_batch(
        texts,
        r"\d+",
        parallel=True,
    )


def test_replace_regex_batch_default_parallel():
    texts = ["abc123", "def456"] * 2048

    assert fc.replace_regex_batch(
        texts,
        r"\d+",
        "X",
    ) == fc.replace_regex_batch(
        texts,
        r"\d+",
        "X",
        parallel=True,
    )


# ==========================================
# Input immutability
# ==========================================


def test_remove_regex_batch_input_unchanged():
    texts = ["abc123", "def456"] * 2048
    original = texts.copy()

    result = fc.remove_regex_batch(
        texts,
        r"\d+",
    )

    assert texts == original
    assert result == ["abc", "def"] * 2048
    assert result is not texts


def test_replace_regex_batch_input_unchanged():
    texts = ["abc123", "def456"] * 2048
    original = texts.copy()

    result = fc.replace_regex_batch(
        texts,
        r"\d+",
        "X",
    )

    assert texts == original
    assert result == ["abcX", "defX"] * 2048
    assert result is not texts
