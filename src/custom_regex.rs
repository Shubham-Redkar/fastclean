//! Custom regular expression transformations.
//!
//! This module provides the underlying regex functionality used by
//! standalone regex operations, batch processing, configurable
//! cleaning pipelines, and reusable Cleaner instances.
//!
//! Regular expressions are implemented using the Rust `regex` crate.
//! Patterns are compiled before execution and can be reused across
//! multiple strings without recompilation.
//!
//! # Features
//!
//! - Custom regular expression compilation.
//! - Removal of all matching text.
//! - Replacement with capture group expansion.
//! - Ordered collections of compiled transformation rules.
//! - Indexed error reporting during rule compilation.
//! - Copy-on-write processing to reduce unnecessary allocations.
//!
//! # Regex syntax
//!
//! Patterns follow the syntax supported by the Rust regex engine.
//! Features such as look-around assertions and pattern backreferences
//! are not supported.
//!
//! Replacement strings support capture group expansion, including
//! numbered references such as `${1}` and named references such
//! as `${name}`.

use regex::Regex;
use std::borrow::Cow;

/// A compiled custom regular expression transformation.
///
/// Stores a compiled regular expression together with its associated
/// replacement string.
///
/// A rule can be applied repeatedly without recompiling its pattern.
/// This allows cleaning pipelines and reusable Cleaner instances to
/// share compiled rules across multiple operations.
///
/// An empty replacement string removes all matching text.
#[derive(Debug, Clone)]
pub struct RegexRule {
    /// Compiled regular expression used to identify matching text.
    regex: Regex,

    /// Replacement text, optionally containing capture group references.
    replacement: String,
}

impl RegexRule {
    /// Compile a regular expression and store its replacement string.
    ///
    /// The pattern is compiled once during rule construction.
    /// Subsequent calls to [`Self::apply`] reuse the compiled expression.
    ///
    /// # Arguments
    ///
    /// * `pattern` - Regular expression pattern to compile.
    /// * `replacement` - Owned replacement string supporting Rust-style
    ///   capture group expansion.
    ///
    /// # Returns
    ///
    /// A compiled transformation rule containing the regular expression
    /// and its associated replacement.
    ///
    /// # Errors
    ///
    /// Returns [`regex::Error`] if the pattern cannot be compiled,
    /// including invalid syntax or unsupported regex constructs.
    pub fn new(pattern: &str, replacement: String) -> Result<Self, regex::Error> {
        Ok(Self {
            regex: compile_regex(pattern)?,
            replacement,
        })
    }

    /// Apply this compiled transformation rule to the supplied text.
    ///
    /// Replaces all non-overlapping matches using the replacement
    /// string stored during rule construction.
    ///
    /// # Arguments
    ///
    /// * `text` - Borrowed input string to transform.
    ///
    /// # Returns
    ///
    /// A [`Cow`] containing the transformed text:
    ///
    /// - `Cow::Borrowed` when no match is found.
    /// - `Cow::Owned` when matching text is replaced.
    ///
    /// # Performance
    ///
    /// Reuses the previously compiled regular expression without
    /// recompilation. Borrowed results allow callers to preserve
    /// existing string allocations when no replacement is needed.
    pub fn apply<'a>(&self, text: &'a str) -> Cow<'a, str> {
        replace_regex(text, &self.regex, &self.replacement)
    }
}

/// Compile a custom regular expression.
///
/// Provides a shared compilation entry point for standalone regex
/// operations and configurable transformation rules.
///
/// # Arguments
///
/// * `pattern` - Regular expression pattern using Rust regex syntax.
///
/// # Returns
///
/// A compiled [`Regex`] that can be reused across multiple operations.
///
/// # Errors
///
/// Returns [`regex::Error`] if the pattern cannot be compiled.
///
/// Python-facing bindings are responsible for converting compilation
/// errors into the appropriate Python exceptions.
pub fn compile_regex(pattern: &str) -> Result<Regex, regex::Error> {
    Regex::new(pattern)
}

/// Remove all matches of a compiled regular expression.
///
/// Performs regex replacement using an empty replacement string,
/// effectively removing every non-overlapping match from the input.
///
/// # Arguments
///
/// * `text` - Borrowed input string.
/// * `regex` - Previously compiled regular expression.
///
/// # Returns
///
/// A [`Cow`] containing the resulting text.
///
/// If no match is found, the original text is returned as borrowed
/// data without allocating a replacement string.
///
/// # Performance
///
/// The supplied regular expression is reused without recompilation.
pub fn remove_regex<'a>(text: &'a str, regex: &Regex) -> Cow<'a, str> {
    regex.replace_all(text, "")
}

/// Replace all matches of a compiled regular expression.
///
/// Replaces every non-overlapping match using the supplied
/// replacement string.
///
/// # Arguments
///
/// * `text` - Borrowed input string.
/// * `regex` - Previously compiled regular expression.
/// * `replacement` - Replacement text supporting Rust-style capture
///   group expansion.
///
/// # Returns
///
/// A [`Cow`] containing the transformed text.
///
/// Returns borrowed input when no match is found, allowing callers
/// to avoid unnecessary string allocations.
///
/// # Replacement syntax
///
/// The replacement string supports:
///
/// - `${0}` for the complete match.
/// - `${1}`, `${2}`, and subsequent numbered capture groups.
/// - `${name}` for named capture groups.
/// - `$$` for a literal dollar sign.
/// - An empty string to remove matching text.
///
/// For example, the pattern `Order (\d+)` with the replacement
/// `ID-${1}` transforms `Order 123` into `ID-123`.
///
/// # Performance
///
/// The regular expression is supplied in compiled form and is not
/// recompiled during replacement.
pub fn replace_regex<'a>(text: &'a str, regex: &Regex, replacement: &str) -> Cow<'a, str> {
    regex.replace_all(text, replacement)
}

/// Compile an ordered collection of custom regex transformation rules.
///
/// Converts pattern and replacement pairs into compiled [`RegexRule`]
/// instances while preserving their original order.
///
/// # Arguments
///
/// * `rules` - Owned collection of `(pattern, replacement)` pairs.
///
/// # Returns
///
/// A vector of compiled transformation rules in the same order
/// as the supplied collection.
///
/// An empty input collection produces an empty rule vector.
///
/// # Errors
///
/// Returns a tuple containing:
///
/// - The zero-based index of the first rule that fails compilation.
/// - The corresponding [`regex::Error`].
///
/// Compilation stops at the first failing rule. No partially compiled
/// rule collection is returned.
///
/// Indexed error reporting allows Python-facing bindings to identify
/// the specific custom regex rule responsible for a compilation failure.
///
/// # Performance
///
/// Each pattern is compiled once during this operation. The resulting
/// rules can be reused across subsequent cleaning operations.
///
/// Replacement strings are moved into their corresponding rules
/// rather than cloned.
pub fn compile_rules(
    rules: Vec<(String, String)>,
) -> Result<Vec<RegexRule>, (usize, regex::Error)> {
    rules
        .into_iter()
        .enumerate()
        .map(|(index, (pattern, replacement))| {
            RegexRule::new(&pattern, replacement).map_err(|err| (index, err))
        })
        .collect()
}

/// Apply compiled regex rules in their supplied order.
///
/// Each rule operates on the result of the preceding rule, allowing
/// multiple transformations to be composed into a single pipeline.
///
/// Rule ordering is significant because an earlier replacement may
/// introduce or remove text matched by a later rule.
///
/// # Arguments
///
/// * `text` - Input text represented as borrowed or owned data.
/// * `rules` - Borrowed slice of previously compiled transformation rules.
///
/// # Returns
///
/// A [`Cow`] containing the final transformed text after all rules
/// have been applied.
///
/// If the rule collection is empty, the original text is returned
/// without modification.
///
/// # Transformation order
///
/// For example, consider the following ordered rules:
///
/// 1. Replace `Order (\d+)` with `ID-${1}`.
/// 2. Replace `ID-` with `REF-`.
///
/// The input `Order 123` becomes `ID-123` after the first rule and
/// `REF-123` after the second rule.
///
/// # Performance
///
/// All rules are already compiled and are borrowed rather than cloned.
///
/// When a rule returns borrowed data, the current string representation
/// and any existing allocation are preserved.
///
/// When a rule returns owned data, the current representation is
/// replaced with the newly transformed string.
pub fn apply_rules<'a>(mut text: Cow<'a, str>, rules: &[RegexRule]) -> Cow<'a, str> {
    for rule in rules {
        // Replace the current representation only when the rule
        // produces an owned result. A borrowed result indicates
        // that no match was found.
        if let Cow::Owned(result) = rule.apply(text.as_ref()) {
            text = Cow::Owned(result);
        }
    }

    text
}
