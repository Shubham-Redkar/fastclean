use regex::Regex;
use std::borrow::Cow;
use std::sync::LazyLock;
use unicode_categories::UnicodeCategories;
use unicode_normalization::UnicodeNormalization;

static URL_REGEX: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"(?i)\b(?:https?://|www\.)[^\s<>]+").unwrap());

static EMAIL_REGEX: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b").unwrap());

// ==========================================
// Internal allocation-aware filters
// ==========================================

pub(crate) fn remove_urls_cow(text: &str) -> Cow<'_, str> {
    URL_REGEX.replace_all(text, "")
}

pub(crate) fn remove_emails_cow(text: &str) -> Cow<'_, str> {
    if !text.contains('@') {
        return Cow::Borrowed(text);
    }

    EMAIL_REGEX.replace_all(text, "")
}

pub(crate) fn normalize_unicode_cow(text: &str) -> Cow<'_, str> {
    if text.is_ascii() {
        return Cow::Borrowed(text);
    }

    if unicode_normalization::is_nfc(text) {
        return Cow::Borrowed(text);
    }

    Cow::Owned(text.nfc().collect())
}

// ==========================================
// Public text filters
// ==========================================

pub fn remove_urls(text: &str) -> String {
    remove_urls_cow(text).into_owned()
}

pub fn remove_emails(text: &str) -> String {
    remove_emails_cow(text).into_owned()
}

pub fn remove_punctuation(text: &str) -> String {
    let mut result = text.to_owned();

    result.retain(|c| !c.is_punctuation());

    result
}

pub fn remove_numbers(text: &str) -> String {
    let mut result = text.to_owned();

    result.retain(|c| !c.is_numeric());

    result
}

pub fn normalize_whitespace(text: &str) -> String {
    let mut result = String::with_capacity(text.len());
    let mut pending_space = false;

    for c in text.chars() {
        if c.is_whitespace() {
            pending_space = !result.is_empty();
        } else {
            if pending_space {
                result.push(' ');
                pending_space = false;
            }

            result.push(c);
        }
    }

    result
}

pub fn normalize_unicode(text: &str) -> String {
    normalize_unicode_cow(text).into_owned()
}

pub fn lowercase(text: &str) -> String {
    if text.is_ascii() {
        text.to_ascii_lowercase()
    } else {
        text.to_lowercase()
    }
}

// ==========================================
// Advanced text-cleaning filters
// ==========================================

static MENTION_REGEX: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"@[\p{L}\p{M}\p{N}_]+").unwrap());

static HASHTAG_REGEX: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"#[\p{L}\p{M}\p{N}_]+").unwrap());

/// Remove combining marks after Unicode decomposition.
pub fn strip_accents(text: &str) -> String {
    if text.is_ascii() {
        return text.to_owned();
    }

    text.nfd()
        .filter(|c| !unicode_normalization::char::is_combining_mark(*c))
        .collect()
}

/// Remove control characters while preserving formatting.
pub fn remove_control_chars(text: &str) -> String {
    let mut result = text.to_owned();

    result.retain(|c| !c.is_control() || matches!(c, '\n' | '\r' | '\t'));

    result
}

/// Remove social media mentions.
pub fn remove_mentions(text: &str) -> String {
    if !text.contains('@') {
        return text.to_owned();
    }

    MENTION_REGEX.replace_all(text, "").into_owned()
}

/// Remove hashtags.
pub fn remove_hashtags(text: &str) -> String {
    if !text.contains('#') {
        return text.to_owned();
    }

    HASHTAG_REGEX.replace_all(text, "").into_owned()
}

/// Normalize typographic quotes.
pub fn normalize_quotes(text: &str) -> String {
    text.chars()
        .map(|c| match c {
            '\u{2018}' | '\u{2019}' | '\u{201A}' | '\u{201B}' => '\'',

            '\u{201C}' | '\u{201D}' | '\u{201E}' | '\u{201F}' | '\u{00AB}' | '\u{00BB}' => '"',

            _ => c,
        })
        .collect()
}

/// Normalize Unicode dashes.
pub fn normalize_dashes(text: &str) -> String {
    text.chars()
        .map(|c| match c {
            '\u{2010}'..='\u{2015}' | '\u{2212}' | '\u{FE63}' | '\u{FF0D}' => '-',

            _ => c,
        })
        .collect()
}
