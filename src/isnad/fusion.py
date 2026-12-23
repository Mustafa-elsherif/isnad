"""Ranking helpers shared by every retriever."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np


def top_k(scores: np.ndarray, k: int) -> np.ndarray:
    """Indices of the ``k`` highest positive scores; ties go to the lower index."""
    k = min(k, scores.shape[0])
    if k <= 0:
        return np.empty(0, dtype=np.int64)
    if k < scores.shape[0]:
        threshold = np.partition(scores, -k)[-k]
        candidates = np.flatnonzero(scores >= threshold)
    else:
        candidates = np.arange(scores.shape[0])
    order = candidates[np.lexsort((candidates, -scores[candidates]))][:k]
    return order[scores[order] > 0]


def reciprocal_rank_fusion(
    rankings: Sequence[np.ndarray],
    size: int,
    weights: Sequence[float] | None = None,
    constant: int = 60,
) -> np.ndarray:
    """Combine rankings by rank alone, which avoids comparing unlike scores."""
    weights = weights or [1.0] * len(rankings)
    if len(weights) != len(rankings):
        raise ValueError("one weight is needed per ranking")
    fused = np.zeros(size, dtype=np.float64)
    for ranking, weight in zip(rankings, weights, strict=True):
        fused[ranking] += weight / (constant + 1 + np.arange(len(ranking)))
    return fused
