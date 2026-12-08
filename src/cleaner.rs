use std::borrow::Cow;

use crate::custom_regex::{self, RegexRule};
use crate::filters;

#[derive(Debug, Clone, Default)]
pub struct CleanOptions {
    pub urls: bool,
    pub emails: bool,
    pub punctuation: bool,
    pub numbers: bool,
    pub whitespace: bool,
    pub unicode: bool,
    pub lowercase: bool,
    pub accents: bool,
    pub control_chars: bool,
    pub mentions: bool,
    pub hashtags: bool,
    pub quotes: bool,
    pub dashes: bool,
    pub html: bool,
    pub emojis: bool,
    pub custom_regex: Vec<RegexRule>,
}

/// Clean a borrowed string using the configured options.
pub fn clean(text: &str, options: &CleanOptions) -> String {
    if options.custom_regex.is_empty() {
        clean_internal::<false>(Cow::Borrowed(text), options)
    } else {
        clean_internal::<true>(Cow::Borrowed(text), options)
    }
}

/// Clean an owned string while reusing its allocation
/// whenever possible.
pub fn clean_owned<const CUSTOM_REGEX: bool>(text: String, options: &CleanOptions) -> String {
    clean_internal::<CUSTOM_REGEX>(Cow::Owned(text), options)
}

/// Execute the complete text cleaning pipeline.
fn clean_internal<const CUSTOM_REGEX: bool>(
    mut result: Cow<'_, str>,
    options: &CleanOptions,
) -> String {
    // HTML removal
    if options.html && (result.contains('<') || result.contains('&')) {
        result = Cow::Owned(filters::remove_html(result.as_ref()));
    }

    // Unicode normalization
    if options.unicode
        && let Cow::Owned(normalized) = filters::normalize_unicode_cow(result.as_ref())
    {
        result = Cow::Owned(normalized);
    }

    // Control character removal
    if options.control_chars {
        result = Cow::Owned(filters::remove_control_chars(result.as_ref()));
    }

    // Emoji removal
    if options.emojis && !result.is_ascii() {
        result = Cow::Owned(filters::remove_emojis(result.as_ref()));
    }

    // URL removal
    if options.urls
        && let Cow::Owned(cleaned) = filters::remove_urls_cow(result.as_ref())
    {
        result = Cow::Owned(cleaned);
    }

    // Email removal
    if options.emails
        && let Cow::Owned(cleaned) = filters::remove_emails_cow(result.as_ref())
    {
        result = Cow::Owned(cleaned);
    }

    // Mention removal
    if options.mentions {
        result = Cow::Owned(filters::remove_mentions(result.as_ref()));
    }

    // Hashtag removal
    if options.hashtags {
        result = Cow::Owned(filters::remove_hashtags(result.as_ref()));
    }

    // Accent stripping
    if options.accents {
        result = Cow::Owned(filters::strip_accents(result.as_ref()));
    }

    // Quote normalization
    if options.quotes {
        result = Cow::Owned(filters::normalize_quotes(result.as_ref()));
    }

    // Dash normalization
    if options.dashes {
        result = Cow::Owned(filters::normalize_dashes(result.as_ref()));
    }

    // Custom regex transformations
    if CUSTOM_REGEX {
        result = custom_regex::apply_rules(result, &options.custom_regex);
    }

    // Combined punctuation and number removal
    if options.punctuation || options.numbers {
        use unicode_categories::UnicodeCategories;

        result.to_mut().retain(|c| {
            !(options.punctuation && c.is_punctuation()) && !(options.numbers && c.is_numeric())
        });
    }

    // Lowercase conversion
    if options.lowercase {
        if result.is_ascii() {
            result.to_mut().make_ascii_lowercase();
        } else {
            result = Cow::Owned(result.to_lowercase());
        }
    }

    // Final whitespace normalization
    if options.whitespace {
        result = Cow::Owned(filters::normalize_whitespace(result.as_ref()));
    }

    result.into_owned()
}
