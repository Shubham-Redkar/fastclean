import fastclean as fc
import pytest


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
    assert fc.strip_accents(text) == expected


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
    assert fc.remove_control_chars(text) == expected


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
    assert fc.remove_mentions(text) == expected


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
    assert fc.remove_hashtags(text) == expected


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
    assert fc.normalize_quotes(text) == expected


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
    assert fc.normalize_dashes(text) == expected
