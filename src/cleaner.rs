use std::borrow::Cow;

use crate::filters;

#[derive(Debug, Clone, Default)]
pub struct CleanOptions {
    // Core filters
    pub urls: bool,
    pub emails: bool,
    pub punctuation: bool,
    pub numbers: bool,
    pub whitespace: bool,
    pub unicode: bool,
    pub lowercase: bool,

    // Advanced filters
    pub accents: bool,
    pub control_chars: bool,
    pub mentions: bool,
    pub hashtags: bool,
    pub quotes: bool,
    pub dashes: bool,

    // HTML and emoji filters
    pub html: bool,
    pub emojis: bool,
}

/// Clean borrowed text using the specified options.
pub fn clean(text: &str, options: &CleanOptions) -> String {
    clean_internal(Cow::Borrowed(text), options)
}

/// Clean owned text, allowing allocation reuse.
pub fn clean_owned(text: String, options: &CleanOptions) -> String {
    clean_internal(Cow::Owned(text), options)
}

/// Shared cleaning pipeline.
fn clean_internal(mut result: Cow<'_, str>, options: &CleanOptions) -> String {
    // 1. Remove HTML and decode entities.
    if options.html && (result.contains('<') || result.contains('&')) {
        result = Cow::Owned(filters::remove_html(result.as_ref()));
    }

    // 2. Normalize Unicode.
    if options.unicode
        && let Cow::Owned(normalized) = filters::normalize_unicode_cow(result.as_ref())
    {
        result = Cow::Owned(normalized);
    }

    // 3. Remove control characters.
    if options.control_chars {
        result = Cow::Owned(filters::remove_control_chars(result.as_ref()));
    }

    // 4. Remove emojis before destructive transformations.
    if options.emojis && !result.is_ascii() {
        result = Cow::Owned(filters::remove_emojis(result.as_ref()));
    }

    // 5. Remove URLs.
    if options.urls
        && let Cow::Owned(cleaned) = filters::remove_urls_cow(result.as_ref())
    {
        result = Cow::Owned(cleaned);
    }

    // 6. Remove emails.
    if options.emails
        && let Cow::Owned(cleaned) = filters::remove_emails_cow(result.as_ref())
    {
        result = Cow::Owned(cleaned);
    }

    // 7. Remove mentions.
    if options.mentions {
        result = Cow::Owned(filters::remove_mentions(result.as_ref()));
    }

    // 8. Remove hashtags.
    if options.hashtags {
        result = Cow::Owned(filters::remove_hashtags(result.as_ref()));
    }

    // 9. Strip accents.
    if options.accents {
        result = Cow::Owned(filters::strip_accents(result.as_ref()));
    }

    // 10. Normalize quotes.
    if options.quotes {
        result = Cow::Owned(filters::normalize_quotes(result.as_ref()));
    }

    // 11. Normalize dashes.
    if options.dashes {
        result = Cow::Owned(filters::normalize_dashes(result.as_ref()));
    }

    // 12–13. Remove punctuation and numbers in one pass.
    if options.punctuation || options.numbers {
        use unicode_categories::UnicodeCategories;

        result.to_mut().retain(|c| {
            !(options.punctuation && c.is_punctuation()) && !(options.numbers && c.is_numeric())
        });
    }

    // 14. Lowercase.
    if options.lowercase {
        if result.is_ascii() {
            result.to_mut().make_ascii_lowercase();
        } else {
            result = Cow::Owned(result.to_lowercase());
        }
    }

    // 15. Normalize whitespace.
    if options.whitespace {
        result = Cow::Owned(filters::normalize_whitespace(result.as_ref()));
    }

    result.into_owned()
}
