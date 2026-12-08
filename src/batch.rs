use rayon::prelude::*;

use crate::cleaner::{CleanOptions, clean_owned};

const PARALLEL_THRESHOLD: usize = 1024;

pub fn clean_batch(texts: Vec<String>, options: &CleanOptions, parallel: bool) -> Vec<String> {
    if parallel && texts.len() >= PARALLEL_THRESHOLD {
        texts
            .into_par_iter()
            .map(|text| clean_owned(text, options))
            .collect()
    } else {
        texts
            .into_iter()
            .map(|text| clean_owned(text, options))
            .collect()
    }
}
