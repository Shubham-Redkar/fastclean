//! FastClean: Rust-powered text cleaning for Python.
//!
//! FastClean provides Unicode-aware text filters, configurable cleaning
//! pipelines, custom regular expression transformations, and sequential
//! and parallel batch processing.
//!
//! # Python API
//!
//! The module exposes four main categories of functionality:
//!
//! - Individual text cleaning and normalization filters.
//! - Configurable single-string and batch cleaning pipelines.
//! - Standalone custom regex removal and replacement functions.
//! - A reusable Cleaner class with precompiled custom regex rules.
//!
//! # Architecture
//!
//! - `filters`: Built-in text cleaning transformations.
//! - `cleaner`: Shared configuration and cleaning pipeline.
//! - `custom_regex`: Regex compilation and ordered transformations.
//! - `batch`: Sequential and parallel batch processing.
//!
//! # Performance
//!
//! The implementation uses copy-on-write processing, allocation reuse,
//! lazily initialized built-in regular expressions, compile-time
//! pipeline specialization, and Rayon-based parallel processing.
//!
//! Batch operations release the Python GIL during Rust processing.
//! Reusable Cleaner instances avoid repeated configuration construction
//! and custom regex compilation.

mod batch;
mod cleaner;
mod custom_regex;
mod filters;

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

// ==========================================
// Individual text filters
// ==========================================

/// Remove recognized URLs from a string.
///
/// Matches HTTP, HTTPS, and www-prefixed URLs using a
/// case-insensitive regular expression.
///
/// Trailing punctuation may be included in URL matches.
/// Surrounding whitespace is not automatically normalized.
///
/// Args:
///     text (str): Input string containing optional URLs.
///
/// Returns:
///     str: Text with recognized URLs removed.
///
/// Examples:
///
/// ```python
/// >>> remove_urls("Visit https://example.com")
/// 'Visit '
/// ```
#[pyfunction]
fn remove_urls(text: &str) -> String {
    filters::remove_urls(text)
}

/// Remove recognized email addresses from a string.
///
/// Supports common email address formats. This function is
/// intended for text cleaning rather than email validation.
///
/// Surrounding whitespace is preserved.
///
/// Args:
///     text (str): Input string containing optional email addresses.
///
/// Returns:
///     str: Text with recognized email addresses removed.
///
/// Examples:
///
/// ```python
/// >>> remove_emails("Contact user@example.com")
/// 'Contact '
/// ```
#[pyfunction]
fn remove_emails(text: &str) -> String {
    filters::remove_emails(text)
}

/// Remove Unicode punctuation characters from a string.
///
/// Removes characters belonging to Unicode punctuation
/// categories rather than only ASCII punctuation.
///
/// Removed characters are not replaced with spaces.
/// Other Unicode symbols may remain unchanged.
///
/// Args:
///     text (str): Input string.
///
/// Returns:
///     str: Text with punctuation characters removed.
///
/// Examples:
///
/// ```python
/// >>> remove_punctuation("Hello, world!")
/// 'Hello world'
/// ```
#[pyfunction]
fn remove_punctuation(text: &str) -> String {
    filters::remove_punctuation(text)
}

/// Remove Unicode numeric characters from a string.
///
/// Numeric character detection is Unicode-aware and is not
/// restricted to ASCII digits.
///
/// Non-numeric characters, including punctuation and mathematical
/// operators, are preserved.
///
/// Args:
///     text (str): Input string.
///
/// Returns:
///     str: Text with numeric characters removed.
///
/// Examples:
///
/// ```python
/// >>> remove_numbers("Order123")
/// 'Order'
/// ```
#[pyfunction]
fn remove_numbers(text: &str) -> String {
    filters::remove_numbers(text)
}

/// Normalize whitespace in a string.
///
/// Collapses consecutive Unicode whitespace characters into
/// single ASCII spaces and removes leading and trailing
/// whitespace.
///
/// Empty and whitespace-only inputs produce an empty string.
///
/// Args:
///     text (str): Input string.
///
/// Returns:
///     str: Text with normalized whitespace.
///
/// Examples:
///
/// ```python
/// >>> normalize_whitespace("  hello   world  ")
/// 'hello world'
/// ```
#[pyfunction]
fn normalize_whitespace(text: &str) -> String {
    filters::normalize_whitespace(text)
}

/// Normalize Unicode text to Normalization Form C (NFC).
///
/// Converts canonically equivalent Unicode representations
/// into their NFC-normalized form.
///
/// This operation does not perform compatibility normalization,
/// accent stripping, or lowercase conversion.
///
/// Args:
///     text (str): Input Unicode string.
///
/// Returns:
///     str: NFC-normalized text.
///
/// Examples:
///
/// ```python
/// >>> normalize_unicode("e\u0301")
/// 'é'
/// ```
#[pyfunction]
fn normalize_unicode(text: &str) -> String {
    filters::normalize_unicode(text)
}

/// Convert a string to lowercase.
///
/// Uses ASCII lowercase conversion for ASCII-only text and
/// Unicode-aware lowercase conversion for other input.
///
/// This operation performs lowercase conversion rather than
/// full Unicode case folding.
///
/// Args:
///     text (str): Input string.
///
/// Returns:
///     str: Lowercase text.
///
/// Examples:
///
/// ```python
/// >>> lowercase("HELLO World")
/// 'hello world'
/// ```
#[pyfunction]
fn lowercase(text: &str) -> String {
    filters::lowercase(text)
}

// ==========================================
// Single text cleaning
// ==========================================

/// Clean a single string using a configurable transformation pipeline.
///
/// Combines built-in text filters and optional custom regular
/// expression transformations into one cleaning operation.
///
/// All configuration arguments are keyword-only. Built-in filters
/// are disabled by default, and custom regex rules are optional.
///
/// Args:
///     text (str): Input string to clean.
///     urls (bool): Remove recognized URLs. Defaults to False.
///     emails (bool): Remove recognized email addresses. Defaults to False.
///     punctuation (bool): Remove Unicode punctuation. Defaults to False.
///     numbers (bool): Remove Unicode numeric characters. Defaults to False.
///     whitespace (bool): Normalize whitespace. Defaults to False.
///     unicode (bool): Apply NFC normalization. Defaults to False.
///     lowercase (bool): Convert text to lowercase. Defaults to False.
///     accents (bool): Remove combining marks after NFD decomposition.
///         Defaults to False.
///     control_chars (bool): Remove control characters while preserving
///         newline, carriage return, and tab. Defaults to False.
///     mentions (bool): Remove social media mention patterns.
///         Defaults to False.
///     hashtags (bool): Remove hashtag patterns. Defaults to False.
///     quotes (bool): Normalize supported typographic quotation marks.
///         Defaults to False.
///     dashes (bool): Normalize supported Unicode dash characters.
///         Defaults to False.
///     html (bool): Extract text from HTML fragments. Defaults to False.
///     emojis (bool): Remove recognized emoji grapheme clusters.
///         Defaults to False.
///     custom_regex (list[tuple[str, str]] or None): Ordered pattern and
///         replacement pairs using Rust regex syntax. Defaults to None.
///
/// Returns:
///     str: Text after all enabled transformations have been applied.
///
/// Raises:
///     ValueError: If a custom regex pattern cannot be compiled.
///         The error identifies the failing rule by its zero-based index.
///
/// Notes:
///     Transformations execute in a fixed order:
///
///     1. HTML removal.
///     2. Unicode normalization.
///     3. Control character removal.
///     4. Emoji removal.
///     5. URL removal.
///     6. Email removal.
///     7. Mention removal.
///     8. Hashtag removal.
///     9. Accent stripping.
///     10. Quote normalization.
///     11. Dash normalization.
///     12. Custom regex transformations.
///     13. Punctuation and number removal.
///     14. Lowercase conversion.
///     15. Whitespace normalization.
///
///     Custom regex rules execute in the supplied order and are
///     compiled during each function invocation.
///
///     Use Cleaner when repeatedly applying the same configuration,
///     particularly when custom regex rules are involved.
///
/// Examples:
///
/// ```python
/// >>> clean(
/// ...     "  HELLO World! 123  ",
/// ...     lowercase=True,
/// ...     punctuation=True,
/// ...     numbers=True,
/// ...     whitespace=True,
/// ... )
/// 'hello world'
///
/// >>> clean(
/// ...     "Order 123",
/// ...     custom_regex=[(r"Order (\d+)", "ID-${1}")],
/// ... )
/// 'ID-123'
/// ```
#[pyfunction]
#[allow(clippy::too_many_arguments)]
#[pyo3(signature = (
    text,
    *,
    urls=false,
    emails=false,
    punctuation=false,
    numbers=false,
    whitespace=false,
    unicode=false,
    lowercase=false,
    accents=false,
    control_chars=false,
    mentions=false,
    hashtags=false,
    quotes=false,
    dashes=false,
    html=false,
    emojis=false,
    custom_regex=None
))]
fn clean(
    text: &str,
    urls: bool,
    emails: bool,
    punctuation: bool,
    numbers: bool,
    whitespace: bool,
    unicode: bool,
    lowercase: bool,
    accents: bool,
    control_chars: bool,
    mentions: bool,
    hashtags: bool,
    quotes: bool,
    dashes: bool,
    html: bool,
    emojis: bool,
    custom_regex: Option<Vec<(String, String)>>,
) -> PyResult<String> {
    let options = cleaner::CleanOptions {
        urls,
        emails,
        punctuation,
        numbers,
        whitespace,
        unicode,
        lowercase,
        accents,
        control_chars,
        mentions,
        hashtags,
        quotes,
        dashes,
        html,
        emojis,
        custom_regex: compile_custom_rules(custom_regex)?,
    };

    Ok(cleaner::clean(text, &options))
}

// ==========================================
// Parallel batch cleaning
// ==========================================

/// Clean a batch of strings using a shared transformation configuration.
///
/// Applies the same configurable cleaning pipeline to every input
/// string while preserving the original input ordering.
///
/// Supports sequential and parallel execution.
///
/// Args:
///     texts (list[str]): Input strings to clean.
///     urls (bool): Remove recognized URLs. Defaults to False.
///     emails (bool): Remove recognized email addresses. Defaults to False.
///     punctuation (bool): Remove Unicode punctuation. Defaults to False.
///     numbers (bool): Remove Unicode numeric characters. Defaults to False.
///     whitespace (bool): Normalize whitespace. Defaults to False.
///     unicode (bool): Apply NFC normalization. Defaults to False.
///     lowercase (bool): Convert text to lowercase. Defaults to False.
///     accents (bool): Remove combining marks after NFD decomposition.
///         Defaults to False.
///     control_chars (bool): Remove control characters while preserving
///         newline, carriage return, and tab. Defaults to False.
///     mentions (bool): Remove social media mention patterns.
///         Defaults to False.
///     hashtags (bool): Remove hashtag patterns. Defaults to False.
///     quotes (bool): Normalize supported typographic quotation marks.
///         Defaults to False.
///     dashes (bool): Normalize supported Unicode dash characters.
///         Defaults to False.
///     html (bool): Extract text from HTML fragments. Defaults to False.
///     emojis (bool): Remove recognized emoji grapheme clusters.
///         Defaults to False.
///     custom_regex (list[tuple[str, str]] or None): Ordered pattern and
///         replacement pairs using Rust regex syntax. Defaults to None.
///     parallel (bool): Permit parallel processing. Defaults to True.
///
/// Returns:
///     list[str]: Cleaned strings in the same order as the input.
///
/// Raises:
///     ValueError: If a custom regex pattern cannot be compiled.
///         The error identifies the failing rule by its zero-based index.
///
/// Notes:
///     Uses the same transformation order as clean().
///
///     Custom regex rules are compiled once per invocation and reused
///     across all strings in the batch.
///
///     Parallel processing is used when parallel=True and the batch
///     contains at least 1,024 strings. Smaller batches are processed
///     sequentially.
///
///     Setting parallel=False forces sequential processing.
///
///     The Python GIL is released during Rust-side batch processing.
///
///     Use Cleaner for repeated batches with the same configuration.
///
/// Examples:
///
/// ```python
/// >>> clean_batch(
/// ...     [" HELLO! ", " WORLD! "],
/// ...     lowercase=True,
/// ...     punctuation=True,
/// ...     whitespace=True,
/// ... )
/// ['hello', 'world']
///
/// >>> clean_batch(
/// ...     ["Order 123", "Order 456"],
/// ...     custom_regex=[(r"Order (\d+)", "ID-${1}")],
/// ...     parallel=False,
/// ... )
/// ['ID-123', 'ID-456']
/// ```
#[pyfunction]
#[allow(clippy::too_many_arguments)]
#[pyo3(signature = (
    texts,
    *,
    urls=false,
    emails=false,
    punctuation=false,
    numbers=false,
    whitespace=false,
    unicode=false,
    lowercase=false,
    accents=false,
    control_chars=false,
    mentions=false,
    hashtags=false,
    quotes=false,
    dashes=false,
    html=false,
    emojis=false,
    custom_regex=None,
    parallel=true
))]
fn clean_batch(
    py: Python<'_>,
    texts: Vec<String>,
    urls: bool,
    emails: bool,
    punctuation: bool,
    numbers: bool,
    whitespace: bool,
    unicode: bool,
    lowercase: bool,
    accents: bool,
    control_chars: bool,
    mentions: bool,
    hashtags: bool,
    quotes: bool,
    dashes: bool,
    html: bool,
    emojis: bool,
    custom_regex: Option<Vec<(String, String)>>,
    parallel: bool,
) -> PyResult<Vec<String>> {
    // Detach from the Python interpreter while constructing the
    // cleaning configuration and processing the batch in Rust.
    py.detach(move || {
        let options = cleaner::CleanOptions {
            urls,
            emails,
            punctuation,
            numbers,
            whitespace,
            unicode,
            lowercase,
            accents,
            control_chars,
            mentions,
            hashtags,
            quotes,
            dashes,
            html,
            emojis,
            custom_regex: compile_custom_rules(custom_regex)?,
        };

        Ok(batch::clean_batch(texts, &options, parallel))
    })
}

// ==========================================
// Advanced text-cleaning filters
// ==========================================

/// Remove combining marks after canonical Unicode decomposition.
///
/// Decomposes text using Unicode Normalization Form D (NFD)
/// and removes combining marks.
///
/// This operation is not general transliteration. Characters
/// that do not decompose into a base character and combining
/// marks may remain unchanged.
///
/// Combining marks in non-Latin writing systems may also be
/// removed. The result is not explicitly recomposed into NFC.
///
/// Args:
///     text (str): Input Unicode string.
///
/// Returns:
///     str: Text with combining marks removed.
///
/// Examples:
///
/// ```python
/// >>> strip_accents("café")
/// 'cafe'
/// ```
#[pyfunction]
fn strip_accents(text: &str) -> String {
    filters::strip_accents(text)
}

/// Remove Unicode control characters while preserving formatting.
///
/// Preserves newline, carriage return, and horizontal tab
/// characters. Other characters recognized as control characters
/// are removed.
///
/// Unicode format characters that are not classified as control
/// characters may remain unchanged.
///
/// Args:
///     text (str): Input string.
///
/// Returns:
///     str: Text with disallowed control characters removed.
///
/// Examples:
///
/// ```python
/// >>> remove_control_chars("Hello\x00World")
/// 'HelloWorld'
///
/// >>> remove_control_chars("Hello\nWorld")
/// 'Hello\nWorld'
/// ```
#[pyfunction]
fn remove_control_chars(text: &str) -> String {
    filters::remove_control_chars(text)
}

/// Remove social media mention patterns from a string.
///
/// Matches an @ character followed by Unicode letters,
/// combining marks, numbers, or underscores.
///
/// This function is not specific to any social media platform
/// and may also match portions of email addresses.
///
/// When combining email and mention removal, remove emails
/// first, as the configurable cleaning pipeline does.
///
/// Args:
///     text (str): Input string containing optional mentions.
///
/// Returns:
///     str: Text with recognized mentions removed.
///
/// Examples:
///
/// ```python
/// >>> remove_mentions("Hello @username")
/// 'Hello '
/// ```
#[pyfunction]
fn remove_mentions(text: &str) -> String {
    filters::remove_mentions(text)
}

/// Remove hashtag patterns from a string.
///
/// Matches a hash character followed by Unicode letters,
/// combining marks, numbers, or underscores.
///
/// Standalone hash characters without matching following
/// characters are preserved.
///
/// Args:
///     text (str): Input string containing optional hashtags.
///
/// Returns:
///     str: Text with recognized hashtags removed.
///
/// Examples:
///
/// ```python
/// >>> remove_hashtags("Hello #world")
/// 'Hello '
/// ```
#[pyfunction]
fn remove_hashtags(text: &str) -> String {
    filters::remove_hashtags(text)
}

/// Normalize supported typographic quotation marks to ASCII quotes.
///
/// Converts selected curly single quotes, curly double quotes,
/// low quotation marks, and double angle quotation marks into
/// their corresponding ASCII quotation marks.
///
/// Unsupported quotation characters remain unchanged.
///
/// Args:
///     text (str): Input string containing optional typographic quotes.
///
/// Returns:
///     str: Text with supported quotation marks normalized.
///
/// Examples:
///
/// ```python
/// >>> normalize_quotes("“Hello”")
/// '"Hello"'
/// ```
#[pyfunction]
fn normalize_quotes(text: &str) -> String {
    filters::normalize_quotes(text)
}

/// Normalize supported Unicode dash characters to ASCII hyphens.
///
/// Converts selected Unicode hyphens, en dashes, em dashes,
/// minus signs, and related variants into the ASCII
/// hyphen-minus character.
///
/// Surrounding whitespace is preserved.
///
/// Args:
///     text (str): Input string containing optional Unicode dashes.
///
/// Returns:
///     str: Text with supported dash characters normalized.
///
/// Examples:
///
/// ```python
/// >>> normalize_dashes("hello—world")
/// 'hello-world'
/// ```
#[pyfunction]
fn normalize_dashes(text: &str) -> String {
    filters::normalize_dashes(text)
}

// ==========================================
// HTML and emoji cleaning filters
// ==========================================

/// Extract text from HTML fragments and decode HTML entities.
///
/// Uses an HTML parser to remove markup and extract text.
/// Excludes selected script, style, and template content,
/// preserves inline text, and introduces whitespace boundaries
/// around recognized structural elements.
///
/// Plain text without markup or entity indicators is returned
/// unchanged.
///
/// Args:
///     text (str): Input HTML fragment or plain text.
///
/// Returns:
///     str: Extracted text.
///
/// Notes:
///     Leading and trailing whitespace is trimmed after HTML
///     parsing. Internal whitespace is not fully normalized.
///
///     Use normalize_whitespace() for additional whitespace
///     normalization.
///
///     This function does not evaluate CSS visibility, execute
///     JavaScript, or reproduce browser rendering behavior.
///
///     It is a text extraction utility, not an HTML security
///     sanitizer.
///
/// Examples:
///
/// ```python
/// >>> remove_html("<p>Hello <b>world</b></p>")
/// 'Hello world'
///
/// >>> remove_html("Tom &amp; Jerry")
/// 'Tom & Jerry'
/// ```
#[pyfunction]
fn remove_html(text: &str) -> String {
    filters::remove_html(text)
}

/// Remove recognized Unicode emoji grapheme clusters.
///
/// Processes extended grapheme clusters to remove recognized
/// individual emojis and multi-code-point emoji sequences.
///
/// Supports recognized flags, skin-tone modifiers, and
/// zero-width-joiner emoji sequences.
///
/// Args:
///     text (str): Input string containing optional emojis.
///
/// Returns:
///     str: Text with recognized emoji clusters removed.
///
/// Notes:
///     Emoji recognition depends on the installed emoji data.
///     Unrecognized sequences may remain unchanged.
///
///     Surrounding whitespace is not automatically normalized.
///
/// Examples:
///
/// ```python
/// >>> remove_emojis("Hello😀")
/// 'Hello'
/// ```
#[pyfunction]
fn remove_emojis(text: &str) -> String {
    filters::remove_emojis(text)
}

// ==========================================
// Standalone custom regex operations
// ==========================================

/// Remove all non-overlapping matches of a regular expression.
///
/// Compiles the supplied pattern using the Rust regex engine
/// and replaces every match with an empty string.
///
/// Args:
///     text (str): Input string.
///     pattern (str): Regular expression using Rust regex syntax.
///
/// Returns:
///     str: Text with all matching substrings removed.
///
/// Raises:
///     ValueError: If the regular expression cannot be compiled.
///
/// Notes:
///
/// The pattern is compiled during each function invocation.
///
/// Rust regex syntax does not support every feature of
/// Python's `re` module, including look-around assertions
/// and pattern backreferences.
///
/// Examples:
///
/// ```python
/// >>> remove_regex("Order 123", r"\d+")
/// 'Order '
/// ```
#[pyfunction]
fn remove_regex(text: &str, pattern: &str) -> PyResult<String> {
    let regex = custom_regex::compile_regex(pattern)
        .map_err(|err| PyValueError::new_err(format!("Invalid regex pattern: {err}")))?;

    Ok(custom_regex::remove_regex(text, &regex).into_owned())
}

/// Replace all non-overlapping matches of a regular expression.
///
/// Compiles the supplied pattern and replaces every match
/// using the specified replacement string.
///
/// Args:
///     text (str): Input string.
///     pattern (str): Regular expression using Rust regex syntax.
///     replacement (str): Replacement text, optionally containing
///         Rust-style capture group references.
///
/// Returns:
///     str: Text after all matching substrings have been replaced.
///
/// Raises:
///     ValueError: If the regular expression cannot be compiled.
///
/// Notes:
///     The pattern is compiled during each function invocation.
///
///     Replacement strings support:
///
///     - ${0} for the complete match.
///     - ${1}, ${2}, etc. for numbered capture groups.
///     - ${name} for named capture groups.
///     - $$ for a literal dollar sign.
///
///     An empty replacement string removes matching text.
///
/// Examples:
///
/// ```python
/// >>> replace_regex("Order 123", r"Order (\d+)", "ID-${1}")
/// 'ID-123'
///
/// >>> replace_regex("abc123", r"\d+", "NUMBER")
/// 'abcNUMBER'
/// ```
#[pyfunction]
fn replace_regex(text: &str, pattern: &str, replacement: &str) -> PyResult<String> {
    let regex = custom_regex::compile_regex(pattern)
        .map_err(|err| PyValueError::new_err(format!("Invalid regex pattern: {err}")))?;

    Ok(custom_regex::replace_regex(text, &regex, replacement).into_owned())
}

// ==========================================
// Batch custom regex operations
// ==========================================

/// Remove all regex matches from a batch of strings.
///
/// Compiles the supplied regular expression once and reuses
/// it across every input string.
///
/// Args:
///     texts (list[str]): Input strings to process.
///     pattern (str): Regular expression using Rust regex syntax.
///     parallel (bool): Permit parallel processing. Defaults to True.
///
/// Returns:
///     list[str]: Transformed strings in the original input order.
///
/// Raises:
///     ValueError: If the regular expression cannot be compiled.
///
/// Notes:
///     Parallel processing is used when requested and the batch
///     contains at least 1,024 strings.
///
///     Setting parallel=False forces sequential processing.
///
///     The Python GIL is released during Rust-side processing.
///
/// Examples:
///
/// ```python
/// >>> remove_regex_batch(["abc123", "xyz456"], r"\d+")
/// ['abc', 'xyz']
/// ```
#[pyfunction]
#[pyo3(signature = (texts, pattern, *, parallel=true))]
fn remove_regex_batch(
    py: Python<'_>,
    texts: Vec<String>,
    pattern: String,
    parallel: bool,
) -> PyResult<Vec<String>> {
    // Compile the pattern once outside the per-string processing
    // loop while detached from the Python interpreter.
    py.detach(move || {
        let regex = custom_regex::compile_regex(&pattern)
            .map_err(|err| PyValueError::new_err(format!("Invalid regex pattern: {err}")))?;

        Ok(batch::remove_regex_batch(texts, &regex, parallel))
    })
}

/// Replace all regex matches in a batch of strings.
///
/// Compiles the supplied pattern once and applies the same
/// replacement operation to every input string.
///
/// Supports Rust-style capture group expansion and sequential
/// or parallel execution.
///
/// Args:
///     texts (list[str]): Input strings to process.
///     pattern (str): Regular expression using Rust regex syntax.
///     replacement (str): Replacement text, optionally containing
///         capture group references such as ${1}.
///     parallel (bool): Permit parallel processing. Defaults to True.
///
/// Returns:
///     list[str]: Transformed strings in the original input order.
///
/// Raises:
///     ValueError: If the regular expression cannot be compiled.
///
/// Notes:
///     The compiled regex and replacement string are reused
///     across the entire batch.
///
///     Parallel processing is used when requested and the batch
///     contains at least 1,024 strings.
///
///     Setting parallel=False forces sequential processing.
///
///     The Python GIL is released during Rust-side processing.
///
/// Examples:
///
/// ```python
/// >>> replace_regex_batch(
/// ...     ["Order 123", "Order 456"],
/// ...     r"Order (\d+)",
/// ...     "ID-${1}",
/// ... )
/// ['ID-123', 'ID-456']
/// ```
#[pyfunction]
#[pyo3(signature = (
    texts,
    pattern,
    replacement,
    *,
    parallel=true
))]
fn replace_regex_batch(
    py: Python<'_>,
    texts: Vec<String>,
    pattern: String,
    replacement: String,
    parallel: bool,
) -> PyResult<Vec<String>> {
    py.detach(move || {
        let regex = custom_regex::compile_regex(&pattern)
            .map_err(|err| PyValueError::new_err(format!("Invalid regex pattern: {err}")))?;

        Ok(batch::replace_regex_batch(
            texts,
            &regex,
            &replacement,
            parallel,
        ))
    })
}

// ==========================================
// Internal configuration helpers
// ==========================================

/// Compile optional custom regex rules for Python-facing operations.
///
/// Converts optional pattern and replacement pairs into compiled
/// transformation rules while preserving their supplied order.
///
/// # Arguments
///
/// * `rules` - Optional collection of `(pattern, replacement)` pairs.
///
/// # Returns
///
/// A vector of compiled regex transformation rules.
///
/// A missing or empty rule collection produces an empty vector.
///
/// # Errors
///
/// Returns a Python `ValueError` if a pattern cannot be compiled.
///
/// The exception message includes the zero-based index of the
/// first failing rule, allowing callers to identify the invalid
/// pattern in the supplied configuration.
///
/// # Usage
///
/// Shared by the functional cleaning API and reusable Cleaner
/// constructor to maintain consistent compilation and error behavior.
fn compile_custom_rules(
    rules: Option<Vec<(String, String)>>,
) -> PyResult<Vec<custom_regex::RegexRule>> {
    custom_regex::compile_rules(rules.unwrap_or_default()).map_err(|(index, err)| {
        PyValueError::new_err(format!(
            "Invalid regex pattern at custom_regex[{index}]: {err}"
        ))
    })
}

// ==========================================
// Reusable cleaner
// ==========================================

/// Reusable text cleaner with immutable configuration.
///
/// Stores built-in filter options and precompiled custom regex
/// transformation rules for repeated cleaning operations.
///
/// Unlike the functional cleaning API, a Cleaner instance compiles
/// its custom regex patterns during construction and reuses them
/// across subsequent method calls.
///
/// All configuration arguments are keyword-only.
///
/// Args:
///     urls (bool): Remove recognized URLs. Defaults to False.
///     emails (bool): Remove recognized email addresses. Defaults to False.
///     punctuation (bool): Remove Unicode punctuation. Defaults to False.
///     numbers (bool): Remove Unicode numeric characters. Defaults to False.
///     whitespace (bool): Normalize whitespace. Defaults to False.
///     unicode (bool): Apply NFC normalization. Defaults to False.
///     lowercase (bool): Convert text to lowercase. Defaults to False.
///     accents (bool): Remove combining marks after NFD decomposition.
///         Defaults to False.
///     control_chars (bool): Remove control characters while preserving
///         newline, carriage return, and tab. Defaults to False.
///     mentions (bool): Remove social media mention patterns.
///         Defaults to False.
///     hashtags (bool): Remove hashtag patterns. Defaults to False.
///     quotes (bool): Normalize supported typographic quotation marks.
///         Defaults to False.
///     dashes (bool): Normalize supported Unicode dash characters.
///         Defaults to False.
///     html (bool): Extract text from HTML fragments. Defaults to False.
///     emojis (bool): Remove recognized emoji grapheme clusters.
///         Defaults to False.
///     custom_regex (list[tuple[str, str]] or None): Ordered pattern and
///         replacement pairs using Rust regex syntax. Defaults to None.
///
/// Raises:
///     ValueError: If a custom regex pattern cannot be compiled.
///         The error identifies the failing rule by its zero-based index.
///
/// Notes:
///     Configuration cannot be modified after construction.
///     Create a new Cleaner instance when different options are required.
///
///     Uses the same transformation order and cleaning implementation
///     as the functional clean() and clean_batch() APIs.
///
///     The stored configuration is borrowed during processing rather
///     than cloned for each invocation.
///
///     Cleaner is particularly useful for repeated custom regex
///     transformations and repeated batches with identical settings.
///
/// Examples:
///
/// ```python
/// >>> cleaner = Cleaner(lowercase=True, whitespace=True)
/// >>> cleaner.clean("  HELLO World  ")
/// 'hello world'
///
/// >>> cleaner.clean_batch([" HELLO ", " WORLD "])
/// ['hello', 'world']
///
/// >>> cleaner = Cleaner(
/// ...     custom_regex=[(r"Order (\d+)", "ID-${1}")],
/// ...     lowercase=True,
/// ... )
/// >>> cleaner.clean("Order 123")
/// 'id-123'
/// >>> cleaner.clean("Order 456")
/// 'id-456'
/// ```
#[pyclass(frozen, module = "fastclean")]
struct Cleaner {
    /// Stored cleaning configuration and compiled regex rules.
    ///
    /// Owned by the Cleaner instance and borrowed by subsequent
    /// cleaning operations.
    options: cleaner::CleanOptions,
}

#[pymethods]
impl Cleaner {
    /// Construct a reusable Cleaner with the selected configuration.
    ///
    /// All built-in filters are disabled by default. Custom regex
    /// patterns are compiled during construction and stored together
    /// with their replacement strings.
    ///
    /// The resulting configuration is immutable and can be reused
    /// across multiple single-string and batch cleaning operations.
    ///
    /// Raises:
    ///     ValueError: If a supplied custom regex pattern cannot
    ///         be compiled.
    #[new]
    #[allow(clippy::too_many_arguments)]
    #[pyo3(signature = (
        *,
        urls=false,
        emails=false,
        punctuation=false,
        numbers=false,
        whitespace=false,
        unicode=false,
        lowercase=false,
        accents=false,
        control_chars=false,
        mentions=false,
        hashtags=false,
        quotes=false,
        dashes=false,
        html=false,
        emojis=false,
        custom_regex=None
    ))]
    fn new(
        urls: bool,
        emails: bool,
        punctuation: bool,
        numbers: bool,
        whitespace: bool,
        unicode: bool,
        lowercase: bool,
        accents: bool,
        control_chars: bool,
        mentions: bool,
        hashtags: bool,
        quotes: bool,
        dashes: bool,
        html: bool,
        emojis: bool,
        custom_regex: Option<Vec<(String, String)>>,
    ) -> PyResult<Self> {
        // Construct the configuration once and compile all custom
        // regex rules before returning the reusable instance.
        let options = cleaner::CleanOptions {
            urls,
            emails,
            punctuation,
            numbers,
            whitespace,
            unicode,
            lowercase,
            accents,
            control_chars,
            mentions,
            hashtags,
            quotes,
            dashes,
            html,
            emojis,
            custom_regex: compile_custom_rules(custom_regex)?,
        };

        Ok(Self { options })
    }

    /// Clean a single string using the stored configuration.
    ///
    /// Applies the configured built-in filters and precompiled
    /// custom regex rules without rebuilding the configuration.
    ///
    /// Args:
    ///     text (str): Input string to clean.
    ///
    /// Returns:
    ///     str: Text after all configured transformations.
    ///
    /// Notes:
    ///     Custom regex patterns are not recompiled during this
    ///     operation.
    ///
    ///     Produces the same cleaning result as the functional
    ///     clean() API with equivalent configuration.
    ///
    /// Examples:
    ///
    /// ```python
    /// >>> cleaner = Cleaner(lowercase=True)
    /// >>> cleaner.clean("HELLO")
    /// 'hello'
    /// ```
    fn clean(&self, text: &str) -> String {
        cleaner::clean(text, &self.options)
    }

    /// Clean a batch of strings using the stored configuration.
    ///
    /// Applies the same built-in filters and precompiled custom
    /// regex rules to every input string.
    ///
    /// Args:
    ///     texts (list[str]): Input strings to clean.
    ///     parallel (bool): Permit parallel processing.
    ///         Defaults to True.
    ///
    /// Returns:
    ///     list[str]: Cleaned strings in the original input order.
    ///
    /// Notes:
    ///     Reuses the stored configuration and compiled regex rules
    ///     without cloning the configuration or recompiling patterns.
    ///
    ///     Parallel processing is used when requested and the batch
    ///     contains at least 1,024 strings.
    ///
    ///     Smaller batches are processed sequentially.
    ///
    ///     Setting parallel=False forces sequential processing.
    ///
    ///     The Python GIL is released during Rust-side batch
    ///     processing.
    ///
    /// Examples:
    ///
    /// ```python
    /// >>> cleaner = Cleaner(
    /// ...     lowercase=True,
    /// ...     whitespace=True,
    /// ... )
    /// >>> cleaner.clean_batch([" HELLO ", " WORLD "])
    /// ['hello', 'world']
    ///
    /// >>> cleaner.clean_batch(
    /// ...     ["HELLO", "WORLD"],
    /// ...     parallel=False,
    /// ... )
    /// ['hello', 'world']
    /// ```
    #[pyo3(signature = (texts, *, parallel=true))]
    fn clean_batch(&self, py: Python<'_>, texts: Vec<String>, parallel: bool) -> Vec<String> {
        // Borrow the immutable configuration instead of cloning
        // it for each batch invocation.
        let options = &self.options;

        // Release the Python GIL while Rust processes the batch.
        py.detach(move || batch::clean_batch(texts, options, parallel))
    }
}

// ==========================================
// Python module registration
// ==========================================

/// Rust-powered text cleaning and normalization for Python.
///
/// Provides individual text filters, configurable cleaning
/// pipelines, parallel batch processing, custom regular expression
/// transformations, and reusable Cleaner instances.
///
/// Main interfaces:
///
///     clean(text, **options)
///         Clean a single string using configurable transformations.
///
///     clean_batch(texts, **options)
///         Clean multiple strings using sequential or parallel processing.
///
///     Cleaner(**options)
///         Reuse a cleaning configuration and compiled regex rules.
///
/// All built-in filters are disabled by default when using
/// the configurable cleaning pipeline.
#[pymodule]
fn fastclean(m: &Bound<'_, PyModule>) -> PyResult<()> {
    // Core filters
    m.add_function(wrap_pyfunction!(remove_urls, m)?)?;
    m.add_function(wrap_pyfunction!(remove_emails, m)?)?;
    m.add_function(wrap_pyfunction!(remove_punctuation, m)?)?;
    m.add_function(wrap_pyfunction!(remove_numbers, m)?)?;
    m.add_function(wrap_pyfunction!(normalize_whitespace, m)?)?;
    m.add_function(wrap_pyfunction!(normalize_unicode, m)?)?;
    m.add_function(wrap_pyfunction!(lowercase, m)?)?;

    // Advanced filters
    m.add_function(wrap_pyfunction!(strip_accents, m)?)?;
    m.add_function(wrap_pyfunction!(remove_control_chars, m)?)?;
    m.add_function(wrap_pyfunction!(remove_mentions, m)?)?;
    m.add_function(wrap_pyfunction!(remove_hashtags, m)?)?;
    m.add_function(wrap_pyfunction!(normalize_quotes, m)?)?;
    m.add_function(wrap_pyfunction!(normalize_dashes, m)?)?;

    // Cleaning pipeline
    m.add_function(wrap_pyfunction!(clean, m)?)?;
    m.add_function(wrap_pyfunction!(clean_batch, m)?)?;

    // Reusable cleaner
    m.add_class::<Cleaner>()?;

    // HTML and emoji filters
    m.add_function(wrap_pyfunction!(remove_html, m)?)?;
    m.add_function(wrap_pyfunction!(remove_emojis, m)?)?;

    // Standalone custom regex operations
    m.add_function(wrap_pyfunction!(remove_regex, m)?)?;
    m.add_function(wrap_pyfunction!(replace_regex, m)?)?;

    // Batch custom regex operations
    m.add_function(wrap_pyfunction!(remove_regex_batch, m)?)?;
    m.add_function(wrap_pyfunction!(replace_regex_batch, m)?)?;

    Ok(())
}
