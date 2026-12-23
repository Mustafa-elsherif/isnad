"""Two-stage retrieval: fast lexical candidates, then a learned order."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .bm25 import BM25
from .corpus import Passage
from .dense import LatentIndex
from .fusion import reciprocal_rank_fusion, top_k
from .reranker import Reranker, pair_features
from .tokenize import char_ngrams, terms

MODES = ("stem", "char", "latent", "hybrid", "rerank")


@dataclass(frozen=True, slots=True)
class Hit:
    passage: Passage
    score: float
    rank: int


class Retriever:
    def __init__(
        self,
        passages: Sequence[Passage],
        reranker: Reranker | None = None,
        dimensions: int = 256,
        candidates: int = 30,
    ) -> None:
        if not passages:
            raise ValueError("at least one passage is needed")
        self.passages = list(passages)
        self.by_id = {p.id: p for p in self.passages}
        self.candidates = candidates
        self.reranker = reranker
        texts = [f"{p.title}\n{p.text}" for p in self.passages]
        self.stem_index = BM25(terms).fit(texts)
        self.char_index = BM25(char_ngrams).fit(texts)
        try:
            self.latent_index: LatentIndex | None = LatentIndex(dimensions).fit(texts)
        except ValueError:  # Tiny collections have nothing to decompose.
            self.latent_index = None
        self._pair = lru_cache(maxsize=50_000)(self._pair_features)

    def _pair_features(self, query: str, index: int) -> tuple[float, ...]:
        passage = self.passages[index]
        return tuple(pair_features(query, passage.title, passage.text))

    def _signals(self, query: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        empty = np.zeros(len(self.passages), dtype=np.float32)
        latent = self.latent_index.scores(query) if self.latent_index else empty
        return self.stem_index.scores(query), self.char_index.scores(query), latent

    def features(self, query: str) -> tuple[np.ndarray, np.ndarray]:
        """Candidate indices and their feature matrix."""
        stem, char, latent = self._signals(query)
        half = self.candidates
        order = reciprocal_rank_fusion([top_k(stem, half), top_k(char, half)], len(stem))
        chosen = top_k(order, self.candidates)
        if not chosen.size:
            return chosen, np.zeros((0, 12))
        rows = []
        ranks = [1 / (1 + np.argsort(np.argsort(-s[chosen]))) for s in (stem, char)]
        for n, index in enumerate(chosen):
            rows.append(
                [
                    stem[index] / max(stem[chosen].max(), 1e-9),
                    char[index] / max(char[chosen].max(), 1e-9),
                    latent[index],
                    ranks[0][n],
                    ranks[1][n],
                    *self._pair(query, int(index)),
                ]
            )
        return chosen, np.asarray(rows, dtype=float)

    def search(self, query: str, k: int = 5, mode: str | None = None) -> list[Hit]:
        mode = mode or ("rerank" if self.reranker else "char")
        if mode not in MODES:
            raise ValueError(f"unknown mode: {mode}")
        if mode == "rerank":
            if self.reranker is None:
                raise ValueError("rerank mode needs a trained reranker")
            chosen, features = self.features(query)
            values = self.reranker.score(features)
            order = np.lexsort((chosen, -values))[:k]
            pairs = [(int(chosen[i]), float(values[i])) for i in order]
        else:
            stem, char, latent = self._signals(query)
            if mode == "hybrid":
                values = reciprocal_rank_fusion([top_k(stem, 100), top_k(char, 100)], len(stem))
            else:
                values = {"stem": stem, "char": char, "latent": latent}[mode]
            pairs = [(int(i), float(values[i])) for i in top_k(values, k)]
        return [Hit(self.passages[i], s, rank) for rank, (i, s) in enumerate(pairs, 1)]
