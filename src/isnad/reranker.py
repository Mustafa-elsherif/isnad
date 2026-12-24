"""A small learned model that reorders the first-stage candidates.

It is logistic regression over readable features, so its weights can be
inspected and argued with.
"""

from __future__ import annotations

import numpy as np

from .classical import BOOK_FEATURES
from .linear import LinearRanker
from .tokenize import stem, terms, words

FEATURES = (
    "stem_score", "char_score", "stem_rank", "char_rank",
    "coverage", "exact_coverage", "title_coverage", "bigram_coverage",
    "number_missing", "proximity", "log_length",
)  # fmt: skip


def _coverage(query: set, target: set) -> float:
    return len(query & target) / len(query) if query else 0.0


def _proximity(query: set[str], tokens: list[str]) -> float:
    """Share of query terms inside the densest 20-token window."""
    if not query:
        return 0.0
    hits = [i for i, t in enumerate(tokens) if t in query]
    best = 0
    for n, start in enumerate(hits):
        window = {tokens[i] for i in hits[n:] if i < start + 20}
        best = max(best, len(window))
    return best / len(query)


def pair_features(query: str, title: str, text: str) -> list[float]:
    """Features that depend only on the query and one passage."""
    q_terms, p_terms = terms(query), terms(text)
    q_set, p_set = set(q_terms), set(p_terms)
    q_words, p_words = words(query), words(text)
    q_exact = set(terms(query, stemming=False))
    q_bigrams = set(zip(q_terms, q_terms[1:], strict=False))
    p_bigrams = set(zip(p_terms, p_terms[1:], strict=False))
    numbers = {w for w in q_words if w.isdigit()}
    return [
        _coverage(q_set, p_set),
        _coverage(q_exact, set(p_words)),
        _coverage({stem(w) for w in terms(title, stemming=False)}, q_set),
        _coverage(q_bigrams, p_bigrams),
        float(bool(numbers - set(p_words) - set(words(title)))),
        _proximity(q_set, p_terms),
        float(np.log1p(len(p_terms))),
    ]


class Reranker(LinearRanker):
    features = FEATURES


class BookReranker(LinearRanker):
    """For chapters of old books, which are named once and then called "this"."""

    features = FEATURES + BOOK_FEATURES
