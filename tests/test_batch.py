import fastclean as fc
import pytest


def test_basic_batch():
    texts = ["HELLO!", "WORLD!", "PYTHON!"]

    result = fc.clean_batch(
        texts,
        lowercase=True,
        punctuation=True,
    )

    assert result == ["hello", "world", "python"]


def test_empty_batch():
    assert fc.clean_batch([]) == []


def test_empty_strings():
    assert fc.clean_batch(["", "", ""]) == ["", "", ""]


def test_default_options():
    texts = ["Hello!", " WORLD ", "123"]

    assert fc.clean_batch(texts) == texts


def test_order_preserved():
    texts = [f"ITEM {i}" for i in range(10_000)]

    result = fc.clean_batch(texts, lowercase=True)

    assert result == [text.lower() for text in texts]


def test_parallel_equals_sequential():
    texts = [f"HELLO! {i} https://example.com" for i in range(10_000)]

    options = {
        "urls": True,
        "punctuation": True,
        "numbers": True,
        "lowercase": True,
        "whitespace": True,
    }

    parallel = fc.clean_batch(texts, parallel=True, **options)

    sequential = fc.clean_batch(texts, parallel=False, **options)

    assert parallel == sequential


def test_batch_equals_individual():
    texts = [
        "HELLO!",
        "Contact user@example.com",
        "Visit https://example.com",
        "नमस्ते।",
        "  Multiple   spaces  ",
    ] * 300

    options = {
        "urls": True,
        "emails": True,
        "punctuation": True,
        "lowercase": True,
        "whitespace": True,
    }

    expected = [fc.clean(text, **options) for text in texts]

    assert fc.clean_batch(texts, **options) == expected


def test_unicode_batch():
    texts = ["e\u0301", "CAFÉ", "नमस्ते।"]

    result = fc.clean_batch(
        texts,
        unicode=True,
        lowercase=True,
        punctuation=True,
    )

    assert result == ["é", "café", "नमस्ते"]


def test_invalid_input():
    with pytest.raises(TypeError):
        fc.clean_batch(["hello", 123])


@pytest.mark.parametrize("size", [1023, 1024, 1025])
def test_parallel_threshold(size):
    texts = ["HELLO!"] * size

    result = fc.clean_batch(
        texts,
        lowercase=True,
        punctuation=True,
    )

    assert result == ["hello"] * size
