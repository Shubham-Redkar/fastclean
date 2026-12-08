import fastclean as fc
import pytest

ALL_OPTIONS = {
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


# ==========================================
# Individual pipeline options
# ==========================================


@pytest.mark.parametrize(
    "text, options, expected",
    [
        (
            "<p>Hello World</p>",
            {"html": True},
            "Hello World",
        ),
        (
            "Hello 🌍",
            {"emojis": True},
            "Hello ",
        ),
        (
            "<p>Hello 🌍</p>",
            {"html": True},
            "Hello 🌍",
        ),
        (
            "<p>Hello 🌍</p>",
            {"emojis": True},
            "<p>Hello </p>",
        ),
        (
            "<p>Hello 🌍</p>",
            {"html": True, "emojis": True},
            "Hello ",
        ),
    ],
)
def test_individual_pipeline_options(text, options, expected):
    assert fc.clean(text, **options) == expected


# ==========================================
# Backward compatibility
# ==========================================


def test_default_options():
    text = "<p>Hello 🌍 World!</p>"
    assert fc.clean(text) == text


def test_disabled_options():
    text = "<p>Hello 🌍 World!</p>"
    assert (
        fc.clean(
            text,
            html=False,
            emojis=False,
        )
        == text
    )


def test_batch_default_options():
    texts = ["<p>Hello</p>", "World 🌍", ""]
    assert fc.clean_batch(texts) == texts


# ==========================================
# Filter execution order
# ==========================================


@pytest.mark.parametrize(
    "text, options, expected",
    [
        # HTML before emoji removal
        (
            "<p>Hello &#x1F600;</p>",
            {"html": True, "emojis": True},
            "Hello ",
        ),
        # HTML before Unicode normalization
        (
            "<p>e&#769;</p>",
            {"html": True, "unicode": True},
            "é",
        ),
        # HTML before URL removal
        (
            "<p>Visit https://example.com</p>",
            {"html": True, "urls": True, "whitespace": True},
            "Visit",
        ),
        # HTML before email removal
        (
            "<p>Contact user&#64;example.com</p>",
            {"html": True, "emails": True, "whitespace": True},
            "Contact",
        ),
        # HTML before punctuation removal
        (
            "<p>Hello, World!</p>",
            {"html": True, "punctuation": True},
            "Hello World",
        ),
        # HTML before number removal
        (
            "<p>Hello &#49;&#50;&#51;</p>",
            {"html": True, "numbers": True, "whitespace": True},
            "Hello",
        ),
        # Emoji removal before accent stripping
        (
            "Café ❤️",
            {"emojis": True, "accents": True, "whitespace": True},
            "Cafe",
        ),
        # Emoji removal before number removal
        (
            "1️⃣2️⃣3️⃣ Hello 456",
            {"emojis": True, "numbers": True, "whitespace": True},
            "Hello",
        ),
        # Emoji removal before punctuation removal
        (
            "#️⃣*️⃣ Hello!",
            {"emojis": True, "punctuation": True, "whitespace": True},
            "Hello",
        ),
        # Emoji removal before hashtag removal
        (
            "#️⃣ #python Hello",
            {"emojis": True, "hashtags": True, "whitespace": True},
            "Hello",
        ),
        # HTML before accent stripping
        (
            "<p>Caf&eacute;</p>",
            {"html": True, "accents": True},
            "Cafe",
        ),
        # HTML block boundaries before whitespace normalization
        (
            "<p>Hello</p><p>World</p>",
            {"html": True, "whitespace": True},
            "Hello World",
        ),
    ],
)
def test_pipeline_order(text, options, expected):
    assert fc.clean(text, **options) == expected


# ==========================================
# Complete 15-filter pipeline
# ==========================================


@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "<p>“CAFÉ” — Hello 🌍 World! 123 "
            "Visit https://example.com "
            "Contact user@example.com "
            "@john #python</p>",
            "cafe hello world visit contact",
        ),
        (
            "<div>HELLO 😀</div><p>WORLD! 123</p>",
            "hello world",
        ),
        (
            "<script>ignored()</script><p>“Résumé” 🚀 #career</p>",
            "resume",
        ),
        (
            "<p>1️⃣2️⃣3️⃣ Café 👨‍👩‍👧‍👦</p>",
            "cafe",
        ),
        (
            "<p>你好 🌍 世界!</p>",
            "你好 世界",
        ),
        ("", ""),
        ("<div></div>", ""),
        ("😀🚀🌍", ""),
        ("<p>😀🚀🌍</p>", ""),
    ],
)
def test_all_filters(text, expected):
    assert fc.clean(text, **ALL_OPTIONS) == expected


# ==========================================
# Sequential and parallel batch integration
# ==========================================


@pytest.mark.parametrize("parallel", [False, True])
def test_batch_all_filters(parallel):
    texts = [
        "<p>HELLO 🌍 World! 123</p>",
        "<div>Café 🚀</div>",
        "<p>Contact user@example.com</p>",
        "<script>ignored()</script>Hello",
        "<p>你好 🌍 世界</p>",
        "",
    ] * 1000

    expected = [
        "hello world",
        "cafe",
        "contact",
        "hello",
        "你好 世界",
        "",
    ] * 1000

    result = fc.clean_batch(
        texts,
        **ALL_OPTIONS,
        parallel=parallel,
    )

    assert result == expected


@pytest.mark.parametrize(
    "size",
    [0, 1, 100, 1023, 1024, 1025, 10000],
)
def test_batch_parallel_consistency(size):
    texts = [f"<p>HELLO 🌍 World! {i}</p>" for i in range(size)]

    expected = ["hello world"] * size

    sequential = fc.clean_batch(
        texts,
        **ALL_OPTIONS,
        parallel=False,
    )

    parallel = fc.clean_batch(
        texts,
        **ALL_OPTIONS,
        parallel=True,
    )

    assert sequential == expected
    assert parallel == expected
    assert sequential == parallel


def test_batch_matches_single_string_pipeline():
    texts = [
        "<p>Hello 🌍 World!</p>",
        "<p>Café 🚀</p>",
        "<p>1️⃣2️⃣3️⃣ Hello</p>",
        "<p>Contact user@example.com</p>",
        "<p>@john #python Hello</p>",
        "<script>ignored()</script>Hello",
        "",
    ] * 1000

    expected = [fc.clean(text, **ALL_OPTIONS) for text in texts]

    assert (
        fc.clean_batch(
            texts,
            **ALL_OPTIONS,
            parallel=True,
        )
        == expected
    )
