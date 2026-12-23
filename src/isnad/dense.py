"""Latent semantic vectors learned from the corpus itself.

TF-IDF is projected with a truncated SVD. It needs no download and no GPU, so
the whole index can be rebuilt offline from the text alone.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize as l2

from .tokenize import terms


class LatentIndex:
    def __init__(self, dimensions: int = 256, seed: int = 7) -> None:
        self.dimensions = dimensions
        self.seed = seed
        self.vectors = np.zeros((0, 0), dtype=np.float32)

    def fit(self, texts: Sequence[str]) -> LatentIndex:
        self._tfidf = TfidfVectorizer(analyzer=terms, sublinear_tf=True, dtype=np.float32)
        matrix = self._tfidf.fit_transform(texts)
        size = min(self.dimensions, min(matrix.shape) - 1)
        if size < 1:
            raise ValueError("the corpus is too small for a latent index")
        self._svd = TruncatedSVD(size, random_state=self.seed)
        self.vectors = l2(self._svd.fit_transform(matrix)).astype(np.float32)
        return self

    def scores(self, query: str) -> np.ndarray:
        vector = l2(self._svd.transform(self._tfidf.transform([query])))[0]
        return self.vectors @ vector.astype(np.float32)
