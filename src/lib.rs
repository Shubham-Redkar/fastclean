mod batch;
mod cleaner;
mod filters;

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

#[pyfunction]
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
    emojis=false
))]
#[allow(clippy::too_many_arguments)]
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
) -> String {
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
    };

    cleaner::clean(text, &options)
}

// ==========================================
// Parallel batch cleaning
// ==========================================

#[pyfunction]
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
    parallel=true
))]
#[allow(clippy::too_many_arguments)]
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
    parallel: bool,
) -> Vec<String> {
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
    };

    py.detach(move || batch::clean_batch(texts, &options, parallel))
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

    Ok(())
}
