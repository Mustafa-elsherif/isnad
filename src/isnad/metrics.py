"""Retrieval and answer metrics, with intervals so small gains are not oversold."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence

import numpy as np

from .tokenize import words


def reciprocal_rank(ranked: Sequence[str], relevant: str, k: int = 10) -> float:
    for rank, item in enumerate(ranked[:k], 1):
        if item == relevant:
            return 1.0 / rank
    return 0.0


def token_f1(prediction: str, reference: str) -> float:
    a, b = words(prediction), words(reference)
    if not a or not b:
        return float(a == b)
    shared = sum((Counter(a) & Counter(b)).values())
    return 2 * shared / (len(a) + len(b))


def contains_answer(prediction: str, references: Sequence[str]) -> bool:
    haystack = f" {' '.join(words(prediction))} "
    return any(f" {' '.join(words(r))} " in haystack for r in references if words(r))


def holds_answer(prediction: str, references: Sequence[str]) -> bool:
    """Like ``contains_answer``, for text where "and", "by" and "his" are written onto the word."""
    haystack = " ".join(words(prediction))
    return any(" ".join(words(r)) in haystack for r in references if words(r))


def bootstrap_interval(
    values: Sequence[float], clusters: Sequence[str], rounds: int = 2000, seed: int = 7
) -> tuple[float, float]:
    """95% interval that resamples whole clusters.

    Several questions share one passage, so treating them as independent would
    make the interval too narrow.
    """
    data = np.asarray(values, dtype=float)
    _, group = np.unique(np.asarray(clusters), return_inverse=True)
    sums = np.bincount(group, weights=data)
    counts = np.bincount(group)
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(sums), size=(rounds, len(sums)))
    means = sums[picks].sum(1) / counts[picks].sum(1)
    low, high = np.percentile(means, [2.5, 97.5])
    return float(low), float(high)
