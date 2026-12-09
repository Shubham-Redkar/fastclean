//! Configurable text cleaning pipeline.
//!
//! This module defines the shared cleaning configuration and implements
//! the core text processing pipeline used by the functional Python API,
//! batch processing functions, and reusable Cleaner class.
//!
//! Transformations are executed in a deterministic order, regardless
//! of the order in which configuration options are supplied.
//!
//! # Performance
//!
//! The pipeline uses several optimization techniques:
//!
//! - Copy-on-write processing through [`Cow`].
//! - Reuse of owned string allocations whenever possible.
//! - Compile-time specialization for custom regex transformations.
//! - Fast paths for ASCII text.
//! - Combined punctuation and number removal.
//! - Reuse of previously compiled custom regex rules.

use std::borrow::Cow;

use crate::custom_regex::{self, RegexRule};
use crate::filters;

/// Configuration for the text cleaning pipeline.
///
/// Each boolean field enables or disables an individual built-in
/// transformation. Custom regex rules are stored separately as
/// previously compiled regular expressions.
///
/// All built-in filters are disabled by default, and the default
/// custom regex rule collection is empty.
///
/// # Configuration reuse
///
/// A configuration can be shared across multiple cleaning operations.
/// The pipeline borrows the configuration rather than cloning it,
/// allowing compiled regex rules to be reused efficiently.
///
/// The functional API constructs a configuration for each invocation,
/// while the reusable Cleaner class retains its configuration across
/// multiple calls.
#[derive(Debug, Clone, Default)]
pub struct CleanOptions {
    /// Remove URLs from the input text.
    pub urls: bool,

    /// Remove email addresses from the input text.
    pub emails: bool,

    /// Remove Unicode punctuation characters.
    pub punctuation: bool,

    /// Remove numeric characters.
    pub numbers: bool,

    /// Normalize whitespace and remove surrounding whitespace.
    pub whitespace: bool,

    /// Apply Unicode normalization.
    pub unicode: bool,

    /// Convert text to lowercase.
    pub lowercase: bool,

    /// Strip accents and diacritical marks.
    pub accents: bool,

    /// Remove control characters according to the filter's rules.
    pub control_chars: bool,

    /// Remove social media mentions.
    pub mentions: bool,

    /// Remove hashtags.
    pub hashtags: bool,

    /// Normalize quotation marks.
    pub quotes: bool,

    /// Normalize dash characters.
    pub dashes: bool,

    /// Remove HTML markup and extract text.
    pub html: bool,

    /// Remove recognized emoji sequences.
    pub emojis: bool,

    /// Previously compiled custom regex transformation rules.
    ///
    /// Rules are applied sequentially in their original order.
    /// Each rule operates on the result of the preceding rule.
    ///
    /// An empty collection disables the custom regex stage.
    pub custom_regex: Vec<RegexRule>,
}

/// Clean a borrowed string using the supplied configuration.
///
/// Selects a specialized cleaning pipeline based on whether custom
/// regex rules are present.
///
/// # Arguments
///
/// * `text` - Borrowed input string.
/// * `options` - Cleaning configuration containing enabled filters
///   and optional compiled custom regex rules.
///
/// # Returns
///
/// An owned string containing the result of all enabled transformations.
///
/// If no transformations are enabled, the returned string contains
/// the original input text.
///
/// # Performance
///
/// The input is initially represented as borrowed data through [`Cow`].
/// An owned allocation is created when required by a transformation
/// or when producing the final owned result.
///
/// Custom regex processing is excluded from the specialized execution
/// path when the configuration contains no custom rules.
pub fn clean(text: &str, options: &CleanOptions) -> String {
    if options.custom_regex.is_empty() {
        clean_internal::<false>(Cow::Borrowed(text), options)
    } else {
        clean_internal::<true>(Cow::Borrowed(text), options)
    }
}

/// Clean an owned string using a specialized cleaning pipeline.
///
/// Primarily used by batch processing, where input strings are
/// already owned and their allocations can potentially be reused.
///
/// # Type parameters
///
/// * `CUSTOM_REGEX` - Compile-time flag controlling whether the
///   custom regex transformation stage is included.
///
/// # Arguments
///
/// * `text` - Owned input string.
/// * `options` - Shared cleaning configuration.
///
/// # Returns
///
/// An owned string containing the cleaned result.
///
/// # Performance
///
/// Unlike [`clean`], this function begins with an owned string.
/// In-place transformations can therefore reuse its existing
/// allocation without first copying borrowed input.
///
/// The caller is responsible for selecting the appropriate
/// `CUSTOM_REGEX` specialization based on the configuration.
pub fn clean_owned<const CUSTOM_REGEX: bool>(text: String, options: &CleanOptions) -> String {
    clean_internal::<CUSTOM_REGEX>(Cow::Owned(text), options)
}

/// Execute the complete text cleaning pipeline.
///
/// Applies enabled transformations in a fixed, deterministic order.
/// Each transformation receives the result of the preceding stage.
///
/// # Type parameters
///
/// * `CUSTOM_REGEX` - Compile-time flag determining whether custom
///   regex transformations are included in the pipeline.
///
/// # Arguments
///
/// * `result` - Input text represented as borrowed or owned data.
/// * `options` - Cleaning configuration shared by all stages.
///
/// # Returns
///
/// An owned string containing the fully processed text.
///
/// # Execution order
///
/// 1. HTML removal.
/// 2. Unicode normalization.
/// 3. Control character removal.
/// 4. Emoji removal.
/// 5. URL removal.
/// 6. Email removal.
/// 7. Mention removal.
/// 8. Hashtag removal.
/// 9. Accent stripping.
/// 10. Quote normalization.
/// 11. Dash normalization.
/// 12. Custom regex transformations.
/// 13. Combined punctuation and number removal.
/// 14. Lowercase conversion.
/// 15. Whitespace normalization.
///
/// # Performance
///
/// Copy-on-write processing avoids unnecessary intermediate string
/// copies when a transformation does not modify its input.
///
/// Additional optimizations include:
///
/// - Skipping HTML processing when markup and entity indicators
///   are absent.
/// - Skipping emoji processing for ASCII-only input.
/// - Preserving existing data when copy-on-write filters return
///   borrowed results.
/// - Excluding the custom regex stage from built-in-only workloads.
/// - Combining punctuation and number removal into a single pass.
/// - Performing ASCII lowercase conversion in place when possible.
fn clean_internal<const CUSTOM_REGEX: bool>(
    mut result: Cow<'_, str>,
    options: &CleanOptions,
) -> String {
    // Stage 1: HTML removal.
    //
    // Avoid invoking the HTML parser when the input contains
    // neither markup nor potential HTML entity indicators.
    if options.html && (result.contains('<') || result.contains('&')) {
        result = Cow::Owned(filters::remove_html(result.as_ref()));
    }

    // Stage 2: Unicode normalization.
    //
    // Preserve the current representation when normalization
    // does not require a newly allocated string.
    if options.unicode
        && let Cow::Owned(normalized) = filters::normalize_unicode_cow(result.as_ref())
    {
        result = Cow::Owned(normalized);
    }

    // Stage 3: Control character removal.
    if options.control_chars {
        result = Cow::Owned(filters::remove_control_chars(result.as_ref()));
    }

    // Stage 4: Emoji removal.
    //
    // ASCII-only strings do not require emoji processing.
    if options.emojis && !result.is_ascii() {
        result = Cow::Owned(filters::remove_emojis(result.as_ref()));
    }

    // Stage 5: URL removal.
    //
    // Retain the existing string when no replacement is needed.
    if options.urls
        && let Cow::Owned(cleaned) = filters::remove_urls_cow(result.as_ref())
    {
        result = Cow::Owned(cleaned);
    }

    // Stage 6: Email removal.
    //
    // Retain the existing string when no replacement is needed.
    if options.emails
        && let Cow::Owned(cleaned) = filters::remove_emails_cow(result.as_ref())
    {
        result = Cow::Owned(cleaned);
    }

    // Stage 7: Social media mention removal.
    if options.mentions {
        result = Cow::Owned(filters::remove_mentions(result.as_ref()));
    }

    // Stage 8: Hashtag removal.
    if options.hashtags {
        result = Cow::Owned(filters::remove_hashtags(result.as_ref()));
    }

    // Stage 9: Accent stripping.
    if options.accents {
        result = Cow::Owned(filters::strip_accents(result.as_ref()));
    }

    // Stage 10: Quote normalization.
    if options.quotes {
        result = Cow::Owned(filters::normalize_quotes(result.as_ref()));
    }

    // Stage 11: Dash normalization.
    if options.dashes {
        result = Cow::Owned(filters::normalize_dashes(result.as_ref()));
    }

    // Stage 12: Custom regex transformations.
    //
    // Apply previously compiled rules in their original order.
    // Const-generic specialization allows this stage to be
    // eliminated from the built-in-only execution path.
    //
    // Rules execute before punctuation removal, number removal,
    // lowercase conversion, and final whitespace normalization.
    if CUSTOM_REGEX {
        result = custom_regex::apply_rules(result, &options.custom_regex);
    }

    // Stage 13: Combined punctuation and number removal.
    //
    // Process both character categories in a single traversal
    // instead of allocating separate intermediate strings.
    //
    // Cow::to_mut() creates an owned copy only when the current
    // representation is borrowed.
    if options.punctuation || options.numbers {
        use unicode_categories::UnicodeCategories;

        result.to_mut().retain(|c| {
            !(options.punctuation && c.is_punctuation()) && !(options.numbers && c.is_numeric())
        });
    }

    // Stage 14: Lowercase conversion.
    //
    // ASCII text can be converted in place. Non-ASCII text uses
    // Unicode-aware lowercase conversion, which may change the
    // number of bytes or characters in the result.
    if options.lowercase {
        if result.is_ascii() {
            result.to_mut().make_ascii_lowercase();
        } else {
            result = Cow::Owned(result.to_lowercase());
        }
    }

    // Stage 15: Final whitespace normalization.
    //
    // Run this stage last so whitespace left by preceding
    // transformations can also be normalized.
    if options.whitespace {
        result = Cow::Owned(filters::normalize_whitespace(result.as_ref()));
    }

    // Return an owned string. If the result is already owned,
    // into_owned() transfers ownership without cloning it.
    result.into_owned()
}
