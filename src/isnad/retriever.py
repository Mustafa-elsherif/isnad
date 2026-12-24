"""Two-stage retrieval: fast lexical candidates, then a learned order."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .bm25 import BM25
from .classical import BOOK_FEATURES, passage_facts
from .corpus import Passage
from .fusion import reciprocal_rank_fusion, top_k
from .linear import LinearRanker
from .reranker import FEATURES, pair_features
from .tokenize import char_ngrams, terms

# Chapters whose heading fits the question, looked at besides the best passages.
CHAPTERS = 12
MODES = ("stem", "char", "hybrid", "rerank")


@dataclass(frozen=True, slots=True)
class Hit:
    passage: Passage
    score: float
    rank: int


class Retriever:
    def __init__(
        self,
        passages: Sequence[Passage],
        reranker: LinearRanker | None = None,
        candidates: int = 30,
        classical: bool | None = None,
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
        self.classical = bool(self.passages[0].book) if classical is None else classical
        self.heading_index = (
            BM25(terms).fit([p.title for p in passages]) if self.classical else None
        )
        self._pair = lru_cache(maxsize=50_000)(self._pair_features)

    def _pair_features(self, query: str, index: int) -> tuple[float, ...]:
        passage = self.passages[index]
        facts = pair_features(query, passage.title, passage.text)
        if self.classical:
            facts += passage_facts(query, passage.title, passage.text, passage.nth)
        return tuple(facts)

    def _signals(self, query: str) -> tuple[np.ndarray, np.ndarray]:
        return self.stem_index.scores(query), self.char_index.scores(query)

    def features(self, query: str) -> tuple[np.ndarray, np.ndarray]:
        """Candidate indices and their feature matrix."""
        stem, char = self._signals(query)
        half = self.candidates
        order = reciprocal_rank_fusion([top_k(stem, half), top_k(char, half)], len(stem))
        chosen = top_k(order, self.candidates)
        if self.heading_index:
            chosen = np.concatenate([chosen, self._openings(query, set(chosen.tolist()))])
        if not chosen.size:
            width = len(FEATURES) + (len(BOOK_FEATURES) if self.classical else 0)
            return chosen, np.zeros((0, width))
        rows = []
        # A stable sort gives equal scores the same order everywhere, the browser included.
        ranks = [
            1 / (1 + np.argsort(np.argsort(-s[chosen], kind="stable"), kind="stable"))
            for s in (stem, char)
        ]
        for n, index in enumerate(chosen):
            rows.append(
                [
                    stem[index] / max(stem[chosen].max(), 1e-9),
                    char[index] / max(char[chosen].max(), 1e-9),
                    ranks[0][n],
                    ranks[1][n],
                    *self._pair(query, int(index)),
                ]
            )
        return chosen, np.asarray(rows, dtype=float)

    def _openings(self, query: str, already: set[int]) -> np.ndarray:
        """The first passages of the chapters whose headings are nearest to the question."""
        scores = self.heading_index.scores(query)
        early = (int(i) for i in top_k(scores, len(scores)) if self.passages[i].nth < 3)
        fresh = [i for i in early if i not in already]
        return np.asarray(fresh[:CHAPTERS], dtype=np.int64)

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
            stem, char = self._signals(query)
            if mode == "hybrid":
                values = reciprocal_rank_fusion([top_k(stem, 100), top_k(char, 100)], len(stem))
            else:
                values = {"stem": stem, "char": char}[mode]
            pairs = [(int(i), float(values[i])) for i in top_k(values, k)]
        return [Hit(self.passages[i], s, rank) for rank, (i, s) in enumerate(pairs, 1)]
