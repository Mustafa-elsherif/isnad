"""A small learned model that reorders the first-stage candidates.

It is logistic regression over readable features, so its weights can be
inspected, and it is stored as JSON: loading a model never runs code.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

from .tokenize import stem, terms, words

FEATURES = (
    "stem_score", "char_score", "latent_score", "stem_rank", "char_rank",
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


class Reranker:
    def __init__(self) -> None:
        self.weights = np.zeros(len(FEATURES))
        self.bias = 0.0
        self.mean = np.zeros(len(FEATURES))
        self.scale = np.ones(len(FEATURES))

    def fit(self, groups: Sequence[tuple[np.ndarray, int]], strength: float = 1.0) -> Reranker:
        """Learn from (candidate features, index of the right passage) pairs.

        Training uses differences between the right passage and each wrong one,
        which targets the order inside a query and ignores easy queries.
        """
        stacked = np.vstack([features for features, _ in groups])
        self.mean = stacked.mean(0)
        self.scale = np.where(stacked.std(0) > 1e-9, stacked.std(0), 1.0)
        differences = []
        for features, right in groups:
            scaled = (features - self.mean) / self.scale
            differences.append(np.delete(scaled[right] - scaled, right, axis=0))
        pairs = np.vstack(differences)
        x = np.vstack([pairs, -pairs])
        y = np.concatenate([np.ones(len(pairs)), np.zeros(len(pairs))])
        model = LogisticRegression(C=strength, fit_intercept=False, max_iter=500).fit(x, y)
        self.weights = model.coef_[0]
        return self

    def score(self, features: np.ndarray) -> np.ndarray:
        return (features - self.mean) / self.scale @ self.weights + self.bias

    def save(self, path: str | Path) -> None:
        payload = {
            "features": list(FEATURES),
            "weights": self.weights.tolist(),
            "bias": self.bias,
            "mean": self.mean.tolist(),
            "scale": self.scale.tolist(),
        }
        Path(path).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> Reranker:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("features") != list(FEATURES):
            raise ValueError("the model was trained with a different feature list")
        model = cls()
        model.weights, model.mean, model.scale = (
            np.asarray(payload[name], dtype=float) for name in ("weights", "mean", "scale")
        )
        model.bias = float(payload["bias"])
        shapes = {model.weights.shape, model.mean.shape, model.scale.shape}
        if shapes != {(len(FEATURES),)} or not np.isfinite(model.weights).all():
            raise ValueError("the model file is malformed")
        return model
