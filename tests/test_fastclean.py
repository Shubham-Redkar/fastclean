import fastclean as fc


def test_remove_urls():
    assert fc.remove_urls("Visit https://example.com") == "Visit "


def test_remove_emails():
    assert fc.remove_emails("Contact user@example.com") == "Contact "


def test_remove_punctuation():
    assert fc.remove_punctuation("Hello, World!") == "Hello World"


def test_remove_numbers():
    assert fc.remove_numbers("abc123") == "abc"


def test_normalize_whitespace():
    assert fc.normalize_whitespace("  Hello \t World \n ") == "Hello World"


def test_normalize_unicode():
    assert fc.normalize_unicode("e\u0301") == "é"


def test_lowercase():
    assert fc.lowercase("HELLO WORLD") == "hello world"


def test_clean():
    text = "  HELLO, World! 123 https://example.com  "

    result = fc.clean(
        text,
        urls=True,
        punctuation=True,
        numbers=True,
        lowercase=True,
        whitespace=True,
    )

    assert result == "hello world"


def test_default_options():
    text = "  Hello, World! 123  "
    assert fc.clean(text) == text


def test_empty_string():
    assert fc.clean("") == ""


def test_unicode_numbers():
    assert fc.remove_numbers("Hello१२३") == "Hello"


def test_unicode_punctuation():
    assert fc.remove_punctuation("नमस्ते।") == "नमस्ते"
