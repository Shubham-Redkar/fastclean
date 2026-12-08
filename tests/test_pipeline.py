import fastclean as fc
import pytest

ADVANCED_OPTIONS = {
    "accents": True,
    "control_chars": True,
    "mentions": True,
    "hashtags": True,
    "quotes": True,
    "dashes": True,
}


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
    assert fc.clean(text, **options) == expected


def test_combined_advanced_filters():
    text = "“Café” — Hello\x00 @john #python"

    result = fc.clean(
        text,
        **ADVANCED_OPTIONS,
        lowercase=True,
        whitespace=True,
    )

    assert result == '"cafe" - hello'


def test_advanced_options_disabled_by_default():
    text = "“Café” — Hello\x00 @john #python"

    assert fc.clean(text) == text
    assert fc.clean_batch([text]) == [text]


def test_email_before_mentions():
    text = "Contact user@example.com or @john"

    result = fc.clean(
        text,
        emails=True,
        mentions=True,
        whitespace=True,
    )

    assert result == "Contact or"


def test_social_filters_before_punctuation():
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
    text = "“Hello”—World"

    result = fc.clean(
        text,
        quotes=True,
        dashes=True,
        punctuation=True,
    )

    assert result == "HelloWorld"


def test_all_filters_enabled():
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


def test_advanced_unicode_mentions_and_hashtags():
    text = "Hello @नमस्ते #世界"

    result = fc.clean(
        text,
        mentions=True,
        hashtags=True,
        whitespace=True,
    )

    assert result == "Hello"


def test_advanced_empty_string():
    assert fc.clean("", **ADVANCED_OPTIONS) == ""


def test_advanced_empty_batch():
    assert fc.clean_batch([], **ADVANCED_OPTIONS) == []


@pytest.mark.parametrize("parallel", [False, True])
def test_advanced_batch(parallel):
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


@pytest.mark.parametrize("size", [1023, 1024, 1025, 10000])
def test_advanced_parallel_consistency(size):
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
