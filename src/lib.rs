mod batch;
mod cleaner;
mod custom_regex;
mod filters;

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

// ==========================================
// Individual text filters
// ==========================================

#[pyfunction]
fn remove_urls(text: &str) -> String {
    filters::remove_urls(text)
}

#[pyfunction]
fn remove_emails(text: &str) -> String {
    filters::remove_emails(text)
}

#[pyfunction]
fn remove_punctuation(text: &str) -> String {
    filters::remove_punctuation(text)
}

#[pyfunction]
fn remove_numbers(text: &str) -> String {
    filters::remove_numbers(text)
}

#[pyfunction]
fn normalize_whitespace(text: &str) -> String {
    filters::normalize_whitespace(text)
}

#[pyfunction]
fn normalize_unicode(text: &str) -> String {
    filters::normalize_unicode(text)
}

#[pyfunction]
fn lowercase(text: &str) -> String {
    filters::lowercase(text)
}

// ==========================================
// Single text cleaning
// ==========================================

/// Clean a single string using built-in filters
/// and optional custom regex transformations.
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

/// Clean a batch of strings using built-in filters
/// and optional compiled custom regex rules.
///
/// Supports sequential and parallel execution.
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

#[pyfunction]
fn strip_accents(text: &str) -> String {
    filters::strip_accents(text)
}

#[pyfunction]
fn remove_control_chars(text: &str) -> String {
    filters::remove_control_chars(text)
}

#[pyfunction]
fn remove_mentions(text: &str) -> String {
    filters::remove_mentions(text)
}

#[pyfunction]
fn remove_hashtags(text: &str) -> String {
    filters::remove_hashtags(text)
}

#[pyfunction]
fn normalize_quotes(text: &str) -> String {
    filters::normalize_quotes(text)
}

#[pyfunction]
fn normalize_dashes(text: &str) -> String {
    filters::normalize_dashes(text)
}

#[pyfunction]
fn remove_html(text: &str) -> String {
    filters::remove_html(text)
}

#[pyfunction]
fn remove_emojis(text: &str) -> String {
    filters::remove_emojis(text)
}

/// Remove all matches of a custom regular expression.
#[pyfunction]
fn remove_regex(text: &str, pattern: &str) -> PyResult<String> {
    let regex = custom_regex::compile_regex(pattern)
        .map_err(|err| PyValueError::new_err(format!("Invalid regex pattern: {err}")))?;

    Ok(custom_regex::remove_regex(text, &regex).into_owned())
}

/// Replace all matches of a custom regular expression.
#[pyfunction]
fn replace_regex(text: &str, pattern: &str, replacement: &str) -> PyResult<String> {
    let regex = custom_regex::compile_regex(pattern)
        .map_err(|err| PyValueError::new_err(format!("Invalid regex pattern: {err}")))?;

    Ok(custom_regex::replace_regex(text, &regex, replacement).into_owned())
}

/// Remove all regex matches from a batch of strings.
///
/// The pattern is compiled once and reused across
/// the entire batch.
#[pyfunction]
#[pyo3(signature = (texts, pattern, *, parallel=true))]
fn remove_regex_batch(
    py: Python<'_>,
    texts: Vec<String>,
    pattern: String,
    parallel: bool,
) -> PyResult<Vec<String>> {
    py.detach(move || {
        let regex = custom_regex::compile_regex(&pattern)
            .map_err(|err| PyValueError::new_err(format!("Invalid regex pattern: {err}")))?;

        Ok(batch::remove_regex_batch(texts, &regex, parallel))
    })
}

/// Replace all regex matches in a batch of strings.
///
/// Supports capture group expansion and parallel
/// execution with a single compiled regex.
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

/// Compile optional custom regex rules and convert
/// compilation errors into Python exceptions.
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
// Python module registration
// ==========================================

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

    m.add_function(wrap_pyfunction!(remove_html, m)?)?;
    m.add_function(wrap_pyfunction!(remove_emojis, m)?)?;

    m.add_function(wrap_pyfunction!(remove_regex, m)?)?;
    m.add_function(wrap_pyfunction!(replace_regex, m)?)?;

    m.add_function(wrap_pyfunction!(remove_regex_batch, m)?)?;
    m.add_function(wrap_pyfunction!(replace_regex_batch, m)?)?;

    Ok(())
}
