use regex::Regex;
use std::borrow::Cow;

/// A compiled custom regex transformation.
#[derive(Debug, Clone)]
pub struct RegexRule {
    regex: Regex,
    replacement: String,
}

impl RegexRule {
    /// Compile a pattern and store its replacement.
    pub fn new(pattern: &str, replacement: String) -> Result<Self, regex::Error> {
        Ok(Self {
            regex: compile_regex(pattern)?,
            replacement,
        })
    }

    /// Apply this rule to the supplied text.
    pub fn apply<'a>(&self, text: &'a str) -> Cow<'a, str> {
        replace_regex(text, &self.regex, &self.replacement)
    }
}

/// Compile a custom regular expression.
pub fn compile_regex(pattern: &str) -> Result<Regex, regex::Error> {
    Regex::new(pattern)
}

/// Remove all matches of a compiled regular expression.
pub fn remove_regex<'a>(text: &'a str, regex: &Regex) -> Cow<'a, str> {
    regex.replace_all(text, "")
}

/// Replace all matches of a compiled regular expression.
///
/// Supports capture group expansion using Rust regex
/// replacement syntax.
pub fn replace_regex<'a>(text: &'a str, regex: &Regex, replacement: &str) -> Cow<'a, str> {
    regex.replace_all(text, replacement)
}

/// Compile an ordered collection of custom regex rules.
///
/// Returns the zero-based index and compilation error
/// if any pattern is invalid.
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
/// Preserve the existing allocation whenever a rule
/// does not match.
pub fn apply_rules<'a>(mut text: Cow<'a, str>, rules: &[RegexRule]) -> Cow<'a, str> {
    for rule in rules {
        if let Cow::Owned(result) = rule.apply(text.as_ref()) {
            text = Cow::Owned(result);
        }
    }

    text
}
