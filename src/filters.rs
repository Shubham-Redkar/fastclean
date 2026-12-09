//! Built-in text cleaning and normalization filters.
//!
//! This module implements the individual transformations used by
//! FastClean's standalone Python functions and configurable cleaning
//! pipeline.
//!
//! # Filter categories
//!
//! - Core filters: URLs, emails, punctuation, numbers, whitespace,
//!   Unicode normalization, and lowercase conversion.
//! - Advanced filters: accents, control characters, social media
//!   mentions, hashtags, quotation marks, and dashes.
//! - Structured text filters: HTML markup and Unicode emojis.
//!
//! # Unicode support
//!
//! Character-based transformations use Unicode-aware operations.
//! Unicode normalization uses NFC, accent stripping uses NFD,
//! and emoji removal operates on extended grapheme clusters.
//!
//! # Performance
//!
//! The implementation uses several optimization techniques:
//!
//! - Lazy initialization of reusable regular expressions.
//! - Copy-on-write processing for selected internal filters.
//! - ASCII fast paths for Unicode-dependent transformations.
//! - Early returns when required matching characters are absent.
//! - Preallocated output strings where appropriate.
//! - Iterative HTML tree traversal instead of recursive traversal.

use regex::Regex;
use scraper::{Html, Selector, node::Node};
use std::borrow::Cow;
use std::sync::LazyLock;
use unicode_categories::UnicodeCategories;
use unicode_normalization::UnicodeNormalization;
use unicode_segmentation::UnicodeSegmentation;

/// Lazily initialized regular expression for URL detection.
///
/// Matches case-insensitive HTTP and HTTPS URLs, as well as
/// addresses beginning with `www.`.
///
/// Matching continues until whitespace or an angle bracket is
/// encountered. Trailing punctuation may therefore be included
/// in the match.
///
/// The expression is compiled on first access and reused across
/// subsequent filtering operations.
static URL_REGEX: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"(?i)\b(?:https?://|www\.)[^\s<>]+").unwrap());

/// Lazily initialized regular expression for email detection.
///
/// Matches common email address formats containing a local part,
/// an `@` separator, a domain, and an alphabetic suffix.
///
/// This expression is intended for text cleaning rather than
/// comprehensive email address validation.
static EMAIL_REGEX: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b").unwrap());

// ==========================================
// Internal allocation-aware filters
// ==========================================

/// Remove URL matches using copy-on-write processing.
///
/// # Arguments
///
/// * `text` - Borrowed input string.
///
/// # Returns
///
/// A [`Cow`] containing the original borrowed text when no URL
/// matches are found, or an owned string containing the result
/// after URL removal.
///
/// # Performance
///
/// Reuses the lazily compiled URL regular expression and avoids
/// allocating a replacement string when no match is found.
pub(crate) fn remove_urls_cow(text: &str) -> Cow<'_, str> {
    URL_REGEX.replace_all(text, "")
}

/// Remove email address matches using copy-on-write processing.
///
/// # Arguments
///
/// * `text` - Borrowed input string.
///
/// # Returns
///
/// A [`Cow`] containing the original text or the transformed result.
///
/// # Performance
///
/// Email matching requires an `@` character. Inputs without this
/// character bypass the regex engine entirely.
///
/// When the regex finds no match, the original borrowed input
/// is preserved.
pub(crate) fn remove_emails_cow(text: &str) -> Cow<'_, str> {
    if !text.contains('@') {
        return Cow::Borrowed(text);
    }

    EMAIL_REGEX.replace_all(text, "")
}

/// Normalize Unicode text to NFC using copy-on-write processing.
///
/// NFC (Normalization Form C) performs canonical decomposition
/// followed by canonical composition.
///
/// # Arguments
///
/// * `text` - Borrowed input string.
///
/// # Returns
///
/// A borrowed string when the input is already NFC-normalized,
/// or an owned string containing its normalized representation.
///
/// # Performance
///
/// ASCII strings are already NFC-normalized and return immediately.
///
/// Non-ASCII strings are checked for existing NFC normalization
/// before allocating a new normalized string.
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

/// Remove HTTP, HTTPS, and `www.` URL matches from text.
///
/// Uses the shared URL regular expression to remove all
/// non-overlapping matches.
///
/// # Arguments
///
/// * `text` - Input string containing optional URLs.
///
/// # Returns
///
/// An owned string with recognized URL matches removed.
///
/// # Behavior
///
/// URL matches are replaced with empty strings. Whitespace left
/// by removal is not automatically normalized.
///
/// The matching expression is intended for text cleaning and
/// does not perform comprehensive URL validation.
pub fn remove_urls(text: &str) -> String {
    remove_urls_cow(text).into_owned()
}

/// Remove recognized email address matches from text.
///
/// # Arguments
///
/// * `text` - Input string containing optional email addresses.
///
/// # Returns
///
/// An owned string with recognized email matches removed.
///
/// # Behavior
///
/// Email matches are replaced with empty strings. Surrounding
/// whitespace is preserved.
///
/// The matching expression handles common email formats but
/// is not a complete email address validator.
pub fn remove_emails(text: &str) -> String {
    remove_emails_cow(text).into_owned()
}

/// Remove characters belonging to Unicode punctuation categories.
///
/// # Arguments
///
/// * `text` - Input string to process.
///
/// # Returns
///
/// An owned string containing only characters that are not
/// classified as Unicode punctuation.
///
/// # Behavior
///
/// This operation is Unicode-aware and is not limited to ASCII
/// punctuation. Removed characters are not replaced with spaces.
///
/// Symbols that do not belong to Unicode punctuation categories
/// are not necessarily removed.
///
/// # Performance
///
/// Creates an owned copy of the input and filters its characters
/// in place using `String::retain`.
pub fn remove_punctuation(text: &str) -> String {
    let mut result = text.to_owned();

    result.retain(|c| !c.is_punctuation());

    result
}

/// Remove Unicode numeric characters from text.
///
/// # Arguments
///
/// * `text` - Input string to process.
///
/// # Returns
///
/// An owned string with all characters recognized by
/// `char::is_numeric` removed.
///
/// # Behavior
///
/// Numeric character detection is Unicode-aware and is not
/// restricted to ASCII digits from `0` through `9`.
///
/// Characters are removed rather than replaced with spaces.
/// Non-numeric characters, including decimal punctuation and
/// mathematical operators, are preserved.
///
/// # Performance
///
/// Filters an owned copy of the input in place.
pub fn remove_numbers(text: &str) -> String {
    let mut result = text.to_owned();

    result.retain(|c| !c.is_numeric());

    result
}

/// Normalize consecutive whitespace characters to single ASCII spaces.
///
/// # Arguments
///
/// * `text` - Input string containing optional whitespace.
///
/// # Returns
///
/// An owned string with normalized internal whitespace and
/// no leading or trailing whitespace.
///
/// # Behavior
///
/// Uses Unicode-aware whitespace detection. Consecutive spaces,
/// tabs, line breaks, and other recognized whitespace characters
/// are collapsed into a single ASCII space.
///
/// Empty or whitespace-only input produces an empty string.
///
/// # Performance
///
/// Processes the input in a single character traversal.
/// Output capacity is reserved using the input's byte length.
///
/// Whitespace is deferred until a subsequent non-whitespace
/// character is encountered, avoiding a separate trimming pass.
pub fn normalize_whitespace(text: &str) -> String {
    let mut result = String::with_capacity(text.len());
    let mut pending_space = false;

    for c in text.chars() {
        if c.is_whitespace() {
            // Defer whitespace until another non-whitespace
            // character is encountered.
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

/// Normalize Unicode text to Normalization Form C (NFC).
///
/// Canonically equivalent Unicode representations are converted
/// into their NFC-normalized form.
///
/// # Arguments
///
/// * `text` - Input Unicode string.
///
/// # Returns
///
/// An owned NFC-normalized string.
///
/// # Behavior
///
/// NFC performs canonical normalization rather than compatibility
/// normalization. It does not perform accent stripping or
/// lowercase conversion.
///
/// # Performance
///
/// Delegates to the allocation-aware normalization helper,
/// which skips normalization for ASCII and already normalized text.
pub fn normalize_unicode(text: &str) -> String {
    normalize_unicode_cow(text).into_owned()
}

/// Convert text to lowercase.
///
/// # Arguments
///
/// * `text` - Input string to convert.
///
/// # Returns
///
/// An owned lowercase string.
///
/// # Behavior
///
/// Uses ASCII lowercase conversion for ASCII-only input and
/// Unicode-aware lowercase conversion for non-ASCII input.
///
/// Unicode lowercase conversion may change the number of
/// characters or bytes in the resulting string.
///
/// This operation performs lowercase conversion rather than
/// full Unicode case folding.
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

/// Lazily initialized regular expression for mention detection.
///
/// Matches an `@` character followed by one or more Unicode
/// letters, combining marks, numbers, or underscores.
///
/// No word-boundary restriction is imposed before the `@`.
static MENTION_REGEX: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"@[\p{L}\p{M}\p{N}_]+").unwrap());

/// Lazily initialized regular expression for hashtag detection.
///
/// Matches a `#` character followed by one or more Unicode
/// letters, combining marks, numbers, or underscores.
///
/// A standalone `#` without matching following characters
/// is not removed by this expression.
static HASHTAG_REGEX: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"#[\p{L}\p{M}\p{N}_]+").unwrap());

/// Remove combining marks after canonical Unicode decomposition.
///
/// # Arguments
///
/// * `text` - Input Unicode string.
///
/// # Returns
///
/// An owned string with combining marks removed.
///
/// # Behavior
///
/// The input is decomposed using Unicode Normalization Form D
/// (NFD). Characters recognized as combining marks are then
/// removed.
///
/// For example, `café` becomes `cafe`.
///
/// This operation removes combining marks rather than performing
/// general transliteration. Characters that do not decompose into
/// a base character and combining marks may remain unchanged.
///
/// Combining marks used by non-Latin writing systems may also
/// be removed.
///
/// The result is not explicitly recomposed into NFC.
///
/// # Performance
///
/// ASCII-only input bypasses Unicode decomposition.
pub fn strip_accents(text: &str) -> String {
    if text.is_ascii() {
        return text.to_owned();
    }

    text.nfd()
        .filter(|c| !unicode_normalization::char::is_combining_mark(*c))
        .collect()
}

/// Remove Unicode control characters while preserving common
/// formatting characters.
///
/// # Arguments
///
/// * `text` - Input string containing optional control characters.
///
/// # Returns
///
/// An owned string with disallowed control characters removed.
///
/// # Behavior
///
/// Removes characters recognized by `char::is_control`, except:
///
/// - Line feed (`\n`).
/// - Carriage return (`\r`).
/// - Horizontal tab (`\t`).
///
/// Unicode format characters that are not classified as control
/// characters are not necessarily removed.
///
/// # Performance
///
/// Filters an owned copy of the input in place.
pub fn remove_control_chars(text: &str) -> String {
    let mut result = text.to_owned();

    result.retain(|c| !c.is_control() || matches!(c, '\n' | '\r' | '\t'));

    result
}

/// Remove social media mention patterns from text.
///
/// # Arguments
///
/// * `text` - Input string containing optional mentions.
///
/// # Returns
///
/// An owned string with recognized mention matches removed.
///
/// # Behavior
///
/// Matches an `@` followed by Unicode letters, combining marks,
/// numbers, or underscores.
///
/// For example, `Hello @username` becomes `Hello `.
///
/// The expression is not specific to any social media platform.
/// It may also match portions of email addresses.
///
/// When combining email and mention removal, email removal
/// should therefore execute first, as it does in the cleaning
/// pipeline.
///
/// # Performance
///
/// Inputs without an `@` character bypass regex matching.
pub fn remove_mentions(text: &str) -> String {
    if !text.contains('@') {
        return text.to_owned();
    }

    MENTION_REGEX.replace_all(text, "").into_owned()
}

/// Remove hashtag patterns from text.
///
/// # Arguments
///
/// * `text` - Input string containing optional hashtags.
///
/// # Returns
///
/// An owned string with recognized hashtag matches removed.
///
/// # Behavior
///
/// Matches a `#` followed by Unicode letters, combining marks,
/// numbers, or underscores.
///
/// For example, `Hello #world` becomes `Hello `.
///
/// Standalone hash characters and surrounding whitespace are
/// preserved unless matched by another transformation.
///
/// # Performance
///
/// Inputs without a `#` character bypass regex matching.
pub fn remove_hashtags(text: &str) -> String {
    if !text.contains('#') {
        return text.to_owned();
    }

    HASHTAG_REGEX.replace_all(text, "").into_owned()
}

/// Normalize selected typographic quotation marks to ASCII quotes.
///
/// # Arguments
///
/// * `text` - Input string containing optional typographic quotes.
///
/// # Returns
///
/// An owned string with supported quotation marks normalized.
///
/// # Behavior
///
/// The following Unicode characters are converted to ASCII
/// single quotes (`'`):
///
/// - U+2018: Left single quotation mark.
/// - U+2019: Right single quotation mark.
/// - U+201A: Single low-9 quotation mark.
/// - U+201B: Single high-reversed-9 quotation mark.
///
/// The following characters are converted to ASCII double
/// quotes (`"`):
///
/// - U+201C: Left double quotation mark.
/// - U+201D: Right double quotation mark.
/// - U+201E: Double low-9 quotation mark.
/// - U+201F: Double high-reversed-9 quotation mark.
/// - U+00AB: Left-pointing double angle quotation mark.
/// - U+00BB: Right-pointing double angle quotation mark.
///
/// All other characters remain unchanged.
pub fn normalize_quotes(text: &str) -> String {
    text.chars()
        .map(|c| match c {
            '\u{2018}' | '\u{2019}' | '\u{201A}' | '\u{201B}' => '\'',

            '\u{201C}' | '\u{201D}' | '\u{201E}' | '\u{201F}' | '\u{00AB}' | '\u{00BB}' => '"',

            _ => c,
        })
        .collect()
}

/// Normalize selected Unicode dash characters to ASCII hyphens.
///
/// # Arguments
///
/// * `text` - Input string containing optional Unicode dashes.
///
/// # Returns
///
/// An owned string with supported dash characters replaced by
/// the ASCII hyphen-minus (`-`).
///
/// # Behavior
///
/// Normalizes the following Unicode characters:
///
/// - U+2010 through U+2015: Hyphen and dash variants.
/// - U+2212: Minus sign.
/// - U+FE63: Small hyphen-minus.
/// - U+FF0D: Fullwidth hyphen-minus.
///
/// All other characters remain unchanged.
///
/// This transformation does not insert or remove surrounding
/// whitespace.
pub fn normalize_dashes(text: &str) -> String {
    text.chars()
        .map(|c| match c {
            '\u{2010}'..='\u{2015}' | '\u{2212}' | '\u{FE63}' | '\u{FF0D}' => '-',

            _ => c,
        })
        .collect()
}

// ==========================================
// HTML and emoji cleaning filters
// ==========================================

/// Lazily initialized selector for HTML elements whose contents
/// should be excluded from extracted text.
///
/// Matches `script`, `style`, and `template` elements.
///
/// The selector is parsed on first access and reused across
/// subsequent HTML cleaning operations.
static HIDDEN_HTML_SELECTOR: LazyLock<Selector> =
    LazyLock::new(|| Selector::parse("script, style, template").unwrap());

/// Determine whether an HTML element introduces a text boundary.
///
/// # Arguments
///
/// * `name` - HTML element name.
///
/// # Returns
///
/// `true` when the element belongs to the predefined collection
/// of structural and text-separating HTML elements.
///
/// # Behavior
///
/// These elements introduce whitespace boundaries during HTML
/// text extraction, preventing adjacent text blocks from being
/// concatenated without separation.
///
/// The classification is based on a fixed element-name list
/// rather than computed CSS display properties.
fn is_block_element(name: &str) -> bool {
    matches!(
        name,
        "address"
            | "article"
            | "aside"
            | "blockquote"
            | "br"
            | "caption"
            | "dd"
            | "details"
            | "div"
            | "dl"
            | "dt"
            | "fieldset"
            | "figcaption"
            | "figure"
            | "footer"
            | "form"
            | "h1"
            | "h2"
            | "h3"
            | "h4"
            | "h5"
            | "h6"
            | "header"
            | "hr"
            | "li"
            | "main"
            | "nav"
            | "ol"
            | "p"
            | "pre"
            | "section"
            | "summary"
            | "table"
            | "tbody"
            | "td"
            | "th"
            | "thead"
            | "tfoot"
            | "tr"
            | "ul"
    )
}

/// Append a whitespace boundary to extracted HTML text.
///
/// # Arguments
///
/// * `result` - Mutable output string.
///
/// # Behavior
///
/// Appends a single ASCII space only when the output is nonempty
/// and its final character is not already whitespace.
///
/// This prevents adjacent HTML text blocks from being joined
/// while avoiding redundant boundary whitespace.
fn push_html_boundary(result: &mut String) {
    if result
        .chars()
        .next_back()
        .is_some_and(|c| !c.is_whitespace())
    {
        result.push(' ');
    }
}

/// Remove HTML markup and extract text from an HTML fragment.
///
/// Uses an HTML parser rather than regular expressions to process
/// markup, decode HTML entities, and traverse the document tree.
///
/// # Arguments
///
/// * `text` - Input string containing HTML or plain text.
///
/// # Returns
///
/// An owned string containing extracted text.
///
/// # Behavior
///
/// - Parses the input as an HTML fragment.
/// - Decodes HTML character references through the parser.
/// - Excludes selected `script`, `style`, and `template` nodes.
/// - Preserves text from inline elements.
/// - Introduces whitespace boundaries around recognized
///   structural elements.
/// - Ignores non-text nodes that do not require traversal.
/// - Trims leading and trailing whitespace after HTML extraction.
///
/// Plain text without `<` or `&` is returned unchanged,
/// including its original surrounding whitespace.
///
/// Internal whitespace is not fully normalized. Use
/// [`normalize_whitespace`] when additional normalization is
/// required.
///
/// # Limitations
///
/// This function extracts text rather than reproducing browser
/// rendering behavior. It does not evaluate CSS visibility,
/// execute JavaScript, or reproduce a browser's layout.
///
/// It is not intended to serve as an HTML security sanitizer.
///
/// # Performance
///
/// Plain text bypasses the HTML parser when markup and entity
/// indicators are absent.
///
/// Hidden node IDs are collected before tree mutation.
///
/// Document traversal uses an explicit stack rather than
/// recursive function calls, avoiding traversal-related
/// call-stack growth for deeply nested documents.
pub fn remove_html(text: &str) -> String {
    // Fast path for plain text without potential markup
    // or HTML character references.
    if !text.contains('<') && !text.contains('&') {
        return text.to_owned();
    }

    let mut document = Html::parse_fragment(text);

    // Collect node IDs before modifying the document tree
    // to separate immutable selection from mutable access.
    let hidden_nodes: Vec<_> = document
        .select(&HIDDEN_HTML_SELECTOR)
        .map(|element| element.id())
        .collect();

    // Exclude script, style, and template content from
    // subsequent text extraction.
    for id in hidden_nodes {
        if let Some(mut node) = document.tree.get_mut(id) {
            node.detach();
        }
    }

    let mut result = String::with_capacity(text.len());

    // Traverse the parsed document using an explicit stack
    // instead of recursive function calls.
    let root = document.root_element();

    // Each stack entry contains a node and a flag indicating
    // whether it represents the element's closing boundary.
    let mut stack = vec![(*root, false)];

    while let Some((node, closing)) = stack.pop() {
        match node.value() {
            Node::Text(text) => {
                // Append decoded text content directly.
                result.push_str(&text.text);
            }

            Node::Element(element) => {
                let block = is_block_element(element.name());

                // Introduce a boundary when entering or
                // leaving a recognized structural element.
                if block {
                    push_html_boundary(&mut result);
                }

                if !closing {
                    // Schedule the closing boundary before
                    // adding children to the LIFO stack.
                    if block {
                        stack.push((node, true));
                    }

                    // Push children in reverse order so that
                    // traversal preserves document order.
                    for child in node.children().rev() {
                        stack.push((child, false));
                    }
                }
            }

            // Other node types do not contribute text.
            _ => {}
        }
    }

    // Remove whitespace introduced at the outer boundaries
    // of the extracted text.
    result.trim().to_owned()
}

/// Remove recognized Unicode emoji grapheme clusters.
///
/// Processes text as extended grapheme clusters rather than
/// individual Unicode code points.
///
/// This allows recognized multi-code-point emoji sequences to
/// be removed as complete units.
///
/// # Arguments
///
/// * `text` - Input string containing optional Unicode emojis.
///
/// # Returns
///
/// An owned string containing grapheme clusters that are not
/// recognized as emojis by the emoji lookup library.
///
/// # Behavior
///
/// Supports recognized emoji sequences, including:
///
/// - Standard individual emojis.
/// - Regional-indicator flag sequences.
/// - Skin-tone modifier sequences.
/// - Recognized zero-width-joiner emoji sequences.
/// - Other recognized multi-code-point emoji sequences.
///
/// Non-emoji grapheme clusters are preserved.
///
/// Emoji recognition depends on the data supported by the
/// installed `emojis` crate. Unrecognized sequences may remain
/// in the output.
///
/// Whitespace surrounding removed emojis is not automatically
/// normalized.
///
/// # Performance
///
/// ASCII-only input bypasses grapheme segmentation and emoji
/// lookup.
///
/// Output capacity is reserved using the input's byte length,
/// and recognized emoji clusters are skipped during traversal.
pub fn remove_emojis(text: &str) -> String {
    // ASCII-only text cannot contain complete recognized
    // Unicode emoji sequences.
    if text.is_ascii() {
        return text.to_owned();
    }

    let mut result = String::with_capacity(text.len());

    // Process complete extended grapheme clusters so that
    // recognized multi-code-point emojis are removed together.
    for grapheme in text.graphemes(true) {
        if emojis::get(grapheme).is_none() {
            result.push_str(grapheme);
        }
    }

    result
}
