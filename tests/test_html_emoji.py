import fastclean as fc
import pytest

# ==========================================
# HTML removal tests
# ==========================================


@pytest.mark.parametrize(
    "text, expected",
    [
        # Basic HTML
        ("<p>Hello World</p>", "Hello World"),
        ("<b>Hello</b> World", "Hello World"),
        ("<div><b>Hello</b></div>", "Hello"),
        ('<a href="https://example.com">Visit</a>', "Visit"),
        ('<p class="content">Hello</p>', "Hello"),
        # Block-level spacing
        ("<p>Hello</p><p>World</p>", "Hello World"),
        ("<div>Hello</div><div>World</div>", "Hello World"),
        ("Hello<br>World", "Hello World"),
        ("Hello<br/><br/>World", "Hello World"),
        ("<h1>Title</h1><p>Content</p>", "Title Content"),
        ("<ul><li>One</li><li>Two</li></ul>", "One Two"),
        (
            "<table><tr><td>One</td><td>Two</td></tr></table>",
            "One Two",
        ),
        # Inline elements
        ("Hel<b>lo</b>", "Hello"),
        ("Fast<span>Clean</span>", "FastClean"),
        ("<b>Hello</b><i>World</i>", "HelloWorld"),
        # HTML entities
        ("Tom &amp; Jerry", "Tom & Jerry"),
        ("&lt;hello&gt;", "<hello>"),
        ("&quot;Hello&quot;", '"Hello"'),
        ("&#65;&#66;&#67;", "ABC"),
        ("&#x1F600;", "😀"),
        ("Hello&nbsp;World", "Hello\u00a0World"),
        # Hidden content
        ("Hello<!-- comment -->World", "HelloWorld"),
        ("<script>alert(1)</script>Hello", "Hello"),
        ("<style>p{color:red}</style>Hello", "Hello"),
        ("<template><p>Hidden</p></template>Hello", "Hello"),
        (
            "<div>Hello<script>ignored()</script> World</div>",
            "Hello World",
        ),
        # Malformed HTML
        ("<p>Hello", "Hello"),
        ("<div><b>Hello</div>", "Hello"),
        ("<p>One<p>Two", "One Two"),
        # Multilingual text
        ("<p>नमस्ते</p><p>दुनिया</p>", "नमस्ते दुनिया"),
        ("<p>你好世界</p>", "你好世界"),
        ("<p>مرحبا بالعالم</p>", "مرحبا بالعالم"),
        ("<p>Café résumé</p>", "Café résumé"),
        # Plain text and edge cases
        ("Plain text", "Plain text"),
        ("  Hello World  ", "  Hello World  "),
        ("2 < 3", "2 < 3"),
        ("", ""),
        ("<div></div>", ""),
        ("<!-- comment -->", ""),
        ("<script>ignored()</script>", ""),
    ],
)
def test_remove_html(text, expected):
    assert fc.remove_html(text) == expected


# ==========================================
# Emoji removal tests
# ==========================================


@pytest.mark.parametrize(
    "text, expected",
    [
        # Basic emojis
        ("Hello 😀", "Hello "),
        ("Hello 🌍 🚀", "Hello  "),
        ("😀😃😄😁", ""),
        ("A😀B🚀C", "ABC"),
        ("😀Hello😀", "Hello"),
        # Skin-tone modifiers
        ("Hi 👍🏽", "Hi "),
        ("👍🏻👍🏼👍🏽👍🏾👍🏿", ""),
        ("Hello 👋🏾", "Hello "),
        # ZWJ sequences
        ("Family 👨‍👩‍👧‍👦", "Family "),
        ("Developer 👩‍💻", "Developer "),
        ("Doctor 👨‍⚕️", "Doctor "),
        ("Astronaut 👩‍🚀", "Astronaut "),
        ("🏳️‍🌈", ""),
        # Flags
        ("India 🇮🇳", "India "),
        ("🇺🇸🇬🇧🇯🇵", ""),
        ("Flags 🇮🇳 🇺🇸", "Flags  "),
        # Variation selectors and keycaps
        ("Love ❤️", "Love "),
        ("Flight ✈️", "Flight "),
        ("1️⃣2️⃣3️⃣", ""),
        ("#️⃣*️⃣", ""),
        # Multilingual text preservation
        ("नमस्ते दुनिया", "नमस्ते दुनिया"),
        ("你好世界", "你好世界"),
        ("مرحبا بالعالم", "مرحبا بالعالم"),
        ("こんにちは", "こんにちは"),
        ("Café résumé", "Café résumé"),
        ("नमस्ते 🙏 दुनिया", "नमस्ते  दुनिया"),
        ("你好🌍世界", "你好世界"),
        ("e\u0301", "e\u0301"),
        # Ordinary characters
        ("1234567890", "1234567890"),
        ("Hello! @user #python", "Hello! @user #python"),
        ("$100 + 20 = 120", "$100 + 20 = 120"),
        # Whitespace and edge cases
        ("", ""),
        ("   ", "   "),
        ("  😀  ", "    "),
        ("Hello\n😀\tWorld", "Hello\n\tWorld"),
        ("Plain ASCII text", "Plain ASCII text"),
    ],
)
def test_remove_emojis(text, expected):
    assert fc.remove_emojis(text) == expected
