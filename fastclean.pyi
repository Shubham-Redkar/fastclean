"""Static type declarations for the FastClean native extension."""

from collections.abc import Sequence
from typing import TypeAlias

__all__ = [
    "Cleaner",
    "clean",
    "clean_batch",
    "lowercase",
    "normalize_dashes",
    "normalize_quotes",
    "normalize_unicode",
    "normalize_whitespace",
    "remove_control_chars",
    "remove_emails",
    "remove_emojis",
    "remove_hashtags",
    "remove_html",
    "remove_mentions",
    "remove_numbers",
    "remove_punctuation",
    "remove_regex",
    "remove_regex_batch",
    "remove_urls",
    "replace_regex",
    "replace_regex_batch",
    "strip_accents",
]

# ---------------------------------------------------------------------------
# Internal type aliases
# ---------------------------------------------------------------------------

_RegexRule: TypeAlias = tuple[str, str]
_RegexRules: TypeAlias = Sequence[_RegexRule]

# ---------------------------------------------------------------------------
# Core text transformations
# ---------------------------------------------------------------------------

def remove_urls(text: str) -> str: ...
def remove_emails(text: str) -> str: ...
def remove_punctuation(text: str) -> str: ...
def remove_numbers(text: str) -> str: ...
def normalize_whitespace(text: str) -> str: ...
def normalize_unicode(text: str) -> str: ...
def lowercase(text: str) -> str: ...

# ---------------------------------------------------------------------------
# Advanced text transformations
# ---------------------------------------------------------------------------

def strip_accents(text: str) -> str: ...
def remove_control_chars(text: str) -> str: ...
def remove_mentions(text: str) -> str: ...
def remove_hashtags(text: str) -> str: ...
def normalize_quotes(text: str) -> str: ...
def normalize_dashes(text: str) -> str: ...

# ---------------------------------------------------------------------------
# HTML and emoji transformations
# ---------------------------------------------------------------------------

def remove_html(text: str) -> str: ...
def remove_emojis(text: str) -> str: ...

# ---------------------------------------------------------------------------
# Standalone custom regex transformations
# ---------------------------------------------------------------------------

def remove_regex(
    text: str,
    pattern: str,
) -> str: ...
def replace_regex(
    text: str,
    pattern: str,
    replacement: str,
) -> str: ...

# ---------------------------------------------------------------------------
# Batch custom regex transformations
# ---------------------------------------------------------------------------

def remove_regex_batch(
    texts: Sequence[str],
    pattern: str,
    *,
    parallel: bool = True,
) -> list[str]: ...
def replace_regex_batch(
    texts: Sequence[str],
    pattern: str,
    replacement: str,
    *,
    parallel: bool = True,
) -> list[str]: ...

# ---------------------------------------------------------------------------
# Functional cleaning pipelines
# ---------------------------------------------------------------------------

def clean(
    text: str,
    *,
    urls: bool = False,
    emails: bool = False,
    punctuation: bool = False,
    numbers: bool = False,
    whitespace: bool = False,
    unicode: bool = False,
    lowercase: bool = False,
    accents: bool = False,
    control_chars: bool = False,
    mentions: bool = False,
    hashtags: bool = False,
    quotes: bool = False,
    dashes: bool = False,
    html: bool = False,
    emojis: bool = False,
    custom_regex: _RegexRules | None = None,
) -> str: ...
def clean_batch(
    texts: Sequence[str],
    *,
    urls: bool = False,
    emails: bool = False,
    punctuation: bool = False,
    numbers: bool = False,
    whitespace: bool = False,
    unicode: bool = False,
    lowercase: bool = False,
    accents: bool = False,
    control_chars: bool = False,
    mentions: bool = False,
    hashtags: bool = False,
    quotes: bool = False,
    dashes: bool = False,
    html: bool = False,
    emojis: bool = False,
    custom_regex: _RegexRules | None = None,
    parallel: bool = True,
) -> list[str]: ...

# ---------------------------------------------------------------------------
# Reusable cleaner
# ---------------------------------------------------------------------------

class Cleaner:
    """Reusable, immutable text-cleaning configuration."""

    def __init__(
        self,
        /,
        *,
        urls: bool = False,
        emails: bool = False,
        punctuation: bool = False,
        numbers: bool = False,
        whitespace: bool = False,
        unicode: bool = False,
        lowercase: bool = False,
        accents: bool = False,
        control_chars: bool = False,
        mentions: bool = False,
        hashtags: bool = False,
        quotes: bool = False,
        dashes: bool = False,
        html: bool = False,
        emojis: bool = False,
        custom_regex: _RegexRules | None = None,
    ) -> None: ...
    def clean(
        self,
        /,
        text: str,
    ) -> str: ...
    def clean_batch(
        self,
        /,
        texts: Sequence[str],
        *,
        parallel: bool = True,
    ) -> list[str]: ...
