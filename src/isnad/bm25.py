"""BM25 over a sparse matrix, so scoring a query is one sparse product."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence

import numpy as np
from scipy import sparse

Analyzer = Callable[[str], list[str]]


class BM25:
    def __init__(self, analyzer: Analyzer, k1: float = 1.2, b: float = 0.75) -> None:
        self.analyzer = analyzer
        self.k1 = k1
        self.b = b
        self.vocabulary: dict[str, int] = {}
        self.matrix = sparse.csc_matrix((0, 0), dtype=np.float32)

    def fit(self, texts: Sequence[str]) -> BM25:
        if not texts:
            raise ValueError("cannot index an empty corpus")
        rows: list[int] = []
        cols: list[int] = []
        counts: list[int] = []
        lengths = np.zeros(len(texts), dtype=np.float32)
        vocabulary: dict[str, int] = {}
        for row, text in enumerate(texts):
            tokens = self.analyzer(text)
            lengths[row] = len(tokens)
            for term, count in Counter(tokens).items():
                rows.append(row)
                cols.append(vocabulary.setdefault(term, len(vocabulary)))
                counts.append(count)
        row_idx, col_idx = np.asarray(rows, int), np.asarray(cols, int)
        tf = np.asarray(counts, np.float32)
        df = np.bincount(col_idx, minlength=len(vocabulary))
        idf = np.log1p((len(texts) - df + 0.5) / (df + 0.5))
        average = max(float(lengths.mean()), 1.0)
        norm = self.k1 * (1 - self.b + self.b * lengths[row_idx] / average)
        weights = idf[col_idx] * tf * (self.k1 + 1) / (tf + norm)
        self.vocabulary = vocabulary
        self.matrix = sparse.csc_matrix(
            (weights.astype(np.float32), (row_idx, col_idx)), shape=(len(texts), len(vocabulary))
        )
        return self

    def scores(self, query: str) -> np.ndarray:
        hits = Counter(t for t in self.analyzer(query) if t in self.vocabulary)
        if not hits:
            return np.zeros(self.matrix.shape[0], dtype=np.float32)
        cols = [self.vocabulary[t] for t in hits]
        weights = np.fromiter(hits.values(), dtype=np.float32)
        return np.asarray(self.matrix[:, cols] @ weights).ravel()
