use crate::filters;
use std::borrow::Cow;
use unicode_categories::UnicodeCategories;

#[derive(Debug, Clone, Default)]
pub struct CleanOptions {
    pub urls: bool,
    pub emails: bool,
    pub punctuation: bool,
    pub numbers: bool,
    pub whitespace: bool,
    pub unicode: bool,
    pub lowercase: bool,
}

/// Clean borrowed text.
pub fn clean(text: &str, options: &CleanOptions) -> String {
    clean_internal(Cow::Borrowed(text), options)
}

/// Clean owned text, allowing allocation reuse.
pub fn clean_owned(text: String, options: &CleanOptions) -> String {
    clean_internal(Cow::Owned(text), options)
}

/// Internal allocation-aware cleaning pipeline.
fn clean_internal(mut result: Cow<'_, str>, options: &CleanOptions) -> String {
    // Unicode normalization
    if options.unicode {
        if let Cow::Owned(normalized) = filters::normalize_unicode_cow(result.as_ref()) {
            result = Cow::Owned(normalized);
        }
    }

    // URL removal
    if options.urls {
        if let Cow::Owned(cleaned) = filters::remove_urls_cow(result.as_ref()) {
            result = Cow::Owned(cleaned);
        }
    }

    // Email removal
    if options.emails {
        if let Cow::Owned(cleaned) = filters::remove_emails_cow(result.as_ref()) {
            result = Cow::Owned(cleaned);
        }
    }

    // Combine punctuation and number removal
    if options.punctuation || options.numbers {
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

    // Whitespace normalization
    if options.whitespace {
        result = Cow::Owned(filters::normalize_whitespace(result.as_ref()));
    }

    result.into_owned()
}
