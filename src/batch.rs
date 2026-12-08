use crate::cleaner::{CleanOptions, clean_owned};
use crate::custom_regex;
use rayon::prelude::*;
use regex::Regex;
use std::borrow::Cow;

const PARALLEL_THRESHOLD: usize = 1024;

pub fn clean_batch(texts: Vec<String>, options: &CleanOptions, parallel: bool) -> Vec<String> {
    if options.custom_regex.is_empty() {
        clean_batch_internal::<false>(texts, options, parallel)
    } else {
        clean_batch_internal::<true>(texts, options, parallel)
    }
}

fn clean_batch_internal<const CUSTOM_REGEX: bool>(
    texts: Vec<String>,
    options: &CleanOptions,
    parallel: bool,
) -> Vec<String> {
    if parallel && texts.len() >= PARALLEL_THRESHOLD {
        texts
            .into_par_iter()
            .map(|text| clean_owned::<CUSTOM_REGEX>(text, options))
            .collect()
    } else {
        texts
            .into_iter()
            .map(|text| clean_owned::<CUSTOM_REGEX>(text, options))
            .collect()
    }
}

/// Apply a compiled regex replacement to an owned string.
///
/// Reuse the original allocation when no match is found.
fn replace_regex_owned(text: String, regex: &Regex, replacement: &str) -> String {
    match custom_regex::replace_regex(&text, regex, replacement) {
        Cow::Borrowed(_) => text,
        Cow::Owned(result) => result,
    }
}

/// Remove all regex matches from a batch of strings.
pub fn remove_regex_batch(texts: Vec<String>, regex: &Regex, parallel: bool) -> Vec<String> {
    replace_regex_batch(texts, regex, "", parallel)
}

/// Replace all regex matches in a batch of strings.
///
/// The compiled regex is reused across the entire batch.
/// Input ordering is preserved.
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
