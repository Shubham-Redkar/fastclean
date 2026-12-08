import fastclean as fc
import pytest


@pytest.mark.parametrize(
    "text",
    [
        "",
        "hello world",
        "HELLO WORLD",
        "Hello, World! 123",
        "नमस्ते।१२३",
        "CAFÉ",
        "e\u0301",
        "Straße",
        "ΟΣ",
        "你好，世界！",
        "Hello 😀 World",
        "  Hello \t World \n",
        "Visit https://example.com",
        "Contact user@example.com",
        "$100 + 200 = 300",
    ],
)
def test_optimized_pipeline(text):
    expected = text

    expected = fc.normalize_unicode(expected)
    expected = fc.remove_urls(expected)
    expected = fc.remove_emails(expected)
    expected = fc.remove_punctuation(expected)
    expected = fc.remove_numbers(expected)
    expected = fc.lowercase(expected)
    expected = fc.normalize_whitespace(expected)

    actual = fc.clean(
        text,
        unicode=True,
        urls=True,
        emails=True,
        punctuation=True,
        numbers=True,
        lowercase=True,
        whitespace=True,
    )

    assert actual == expected


def test_ascii_symbols_preserved():
    assert fc.clean("$+=", punctuation=True) == "$+="


def test_unicode_lowercase():
    assert fc.clean("ΟΣ", lowercase=True) == "ος"


def test_combined_filtering():
    assert (
        fc.clean(
            "Hello,123!",
            punctuation=True,
            numbers=True,
        )
        == "Hello"
    )


def test_normalized_unicode():
    assert fc.clean("é", unicode=True) == "é"


def test_no_options():
    text = "  HELLO! 123 😀  "

    assert fc.clean(text) == text
    assert fc.clean_batch([text]) == [text]


def test_unicode_whitespace():
    assert (
        fc.clean(
            "  Hello\u2003World\u00a0 ",
            whitespace=True,
        )
        == "Hello World"
    )
