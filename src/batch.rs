//! Sequential and parallel batch text processing.
//!
//! This module provides batch operations for the configurable text
//! cleaning pipeline and standalone regular expression transformations.
//!
//! Rayon is used to distribute sufficiently large workloads across
//! multiple worker threads. Smaller batches are processed sequentially
//! to avoid unnecessary parallel execution overhead.
//!
//! All batch operations preserve input ordering and consume owned
//! strings, allowing existing allocations to be reused where possible.

use crate::cleaner::{CleanOptions, clean_owned};
use crate::custom_regex;
use rayon::prelude::*;
use regex::Regex;
use std::borrow::Cow;

/// Minimum number of strings required to enable parallel processing.
///
/// Batches containing fewer than 1,024 strings are processed
/// sequentially, even when parallel execution is requested.
///
/// This threshold avoids unnecessary thread scheduling and work
/// distribution overhead for smaller workloads.
const PARALLEL_THRESHOLD: usize = 1024;

/// Clean a batch of strings using the supplied cleaning configuration.
///
/// Selects a specialized execution path based on whether custom regex
/// rules are present. This avoids executing the custom regex stage
/// for workloads that use only built-in filters.
///
/// # Arguments
///
/// * `texts` - Owned collection of input strings.
/// * `options` - Cleaning configuration shared across the entire batch.
/// * `parallel` - Whether parallel processing is permitted.
///
/// # Returns
///
/// A vector of cleaned strings in the same order as the input.
///
/// # Performance
///
/// The cleaning configuration is borrowed rather than cloned.
/// Custom regex rules, when present, are already compiled and are
/// reused across all strings in the batch.
///
/// Parallel execution is used only when requested and the batch
/// contains at least [`PARALLEL_THRESHOLD`] strings.
pub fn clean_batch(texts: Vec<String>, options: &CleanOptions, parallel: bool) -> Vec<String> {
    if options.custom_regex.is_empty() {
        clean_batch_internal::<false>(texts, options, parallel)
    } else {
        clean_batch_internal::<true>(texts, options, parallel)
    }
}

/// Execute a batch using a compile-time specialized cleaning pipeline.
///
/// The `CUSTOM_REGEX` constant determines whether the cleaning
/// pipeline includes custom regex transformations. Const-generic
/// specialization allows the compiler to eliminate the unused regex
/// stage from built-in-only workloads.
///
/// # Arguments
///
/// * `texts` - Owned collection of input strings.
/// * `options` - Shared cleaning configuration.
/// * `parallel` - Whether parallel execution is permitted.
///
/// # Returns
///
/// A vector containing the cleaned strings in their original order.
fn clean_batch_internal<const CUSTOM_REGEX: bool>(
    texts: Vec<String>,
    options: &CleanOptions,
    parallel: bool,
) -> Vec<String> {
    // Use parallel iteration only for sufficiently large batches
    // when parallel processing has been explicitly permitted.
    if parallel && texts.len() >= PARALLEL_THRESHOLD {
        texts
            .into_par_iter()
            .map(|text| clean_owned::<CUSTOM_REGEX>(text, options))
            .collect()
    } else {
        // Sequential processing avoids parallel scheduling overhead
        // and is also used when the caller disables parallel execution.
        texts
            .into_iter()
            .map(|text| clean_owned::<CUSTOM_REGEX>(text, options))
            .collect()
    }
}

/// Apply a compiled regex replacement to an owned string.
///
/// Uses copy-on-write behavior to determine whether the replacement
/// operation produced a new string.
///
/// # Arguments
///
/// * `text` - Owned input string.
/// * `regex` - Previously compiled regular expression.
/// * `replacement` - Replacement text, which may contain capture
///   group references supported by the Rust regex engine.
///
/// # Returns
///
/// The transformed string, or the original owned string when no
/// match is found.
///
/// # Performance
///
/// Reuses the original allocation when the regex operation returns
/// borrowed data, avoiding an unnecessary string copy.
fn replace_regex_owned(text: String, regex: &Regex, replacement: &str) -> String {
    match custom_regex::replace_regex(&text, regex, replacement) {
        Cow::Borrowed(_) => text,
        Cow::Owned(result) => result,
    }
}

/// Remove all regex matches from a batch of strings.
///
/// Delegates to [`replace_regex_batch`] using an empty replacement
/// string, allowing removal and replacement operations to share
/// the same batch processing implementation.
///
/// # Arguments
///
/// * `texts` - Owned collection of input strings.
/// * `regex` - Previously compiled regular expression.
/// * `parallel` - Whether parallel processing is permitted.
///
/// # Returns
///
/// A vector of strings with all regex matches removed.
/// Input ordering is preserved.
///
/// # Performance
///
/// The compiled regular expression is reused across the entire
/// batch without recompilation for individual strings.
pub fn remove_regex_batch(texts: Vec<String>, regex: &Regex, parallel: bool) -> Vec<String> {
    replace_regex_batch(texts, regex, "", parallel)
}

/// Replace all regex matches in a batch of strings.
///
/// Applies a previously compiled regular expression to every
/// input string using the supplied replacement text.
///
/// Supports both sequential and parallel execution while
/// preserving input ordering.
///
/// # Arguments
///
/// * `texts` - Owned collection of input strings.
/// * `regex` - Previously compiled regular expression.
/// * `replacement` - Replacement text supporting Rust-style
///   capture group expansion, such as `${1}`.
/// * `parallel` - Whether parallel processing is permitted.
///
/// # Returns
///
/// A vector of transformed strings in the same order as the input.
///
/// # Performance
///
/// The compiled regex and replacement string are shared across
/// the entire batch. Original string allocations are reused
/// whenever the regex operation produces borrowed data.
///
/// Parallel processing is enabled only when requested and the
/// batch contains at least [`PARALLEL_THRESHOLD`] strings.
pub fn replace_regex_batch(
    texts: Vec<String>,
    regex: &Regex,
    replacement: &str,
    parallel: bool,
) -> Vec<String> {
    if parallel && texts.len() >= PARALLEL_THRESHOLD {
        texts
            .into_par_iter()
            .map(|text| replace_regex_owned(text, regex, replacement))
            .collect()
    } else {
        texts
            .into_iter()
            .map(|text| replace_regex_owned(text, regex, replacement))
            .collect()
    }
}
