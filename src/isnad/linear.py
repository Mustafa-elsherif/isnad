"""Learned linear ranking, saved as JSON so that loading never runs code."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Self

import numpy as np


class LinearRanker:
    """Pairwise logistic regression over a named list of features."""

    features: tuple[str, ...] = ()

    def __init__(self) -> None:
        self.weights = np.zeros(len(self.features))
        self.mean = np.zeros(len(self.features))
        self.scale = np.ones(len(self.features))

    def fit(
        self,
        groups: Sequence[tuple[np.ndarray, int]],
        strength: float = 1.0,
        trust: Sequence[float] | None = None,
    ) -> Self:
        """Learn from (candidate features, index of the right passage) pairs.

        Training uses differences between the right passage and each wrong one,
        which targets the order inside a query and ignores easy queries. ``trust``
        says how much each group counts.
        """
        # Only training needs scikit-learn. Asking questions does not.
        from sklearn.linear_model import LogisticRegression

        stacked = np.vstack([features for features, _ in groups])
        self.mean = stacked.mean(0)
        self.scale = np.where(stacked.std(0) > 1e-9, stacked.std(0), 1.0)
        differences = []
        for features, right in groups:
            scaled = (features - self.mean) / self.scale
            differences.append(np.delete(scaled[right] - scaled, right, axis=0))
        pairs = np.vstack(differences)
        sizes = [len(d) for d in differences]
        each = np.repeat(np.ones(len(groups)) if trust is None else np.asarray(trust), sizes)
        x = np.vstack([pairs, -pairs])
        y = np.concatenate([np.ones(len(pairs)), np.zeros(len(pairs))])
        model = LogisticRegression(C=strength, fit_intercept=False, max_iter=500)
        model.fit(x, y, np.concatenate([each, each]))
        self.weights = model.coef_[0]
        return self

    def score(self, features: np.ndarray) -> np.ndarray:
        return (features - self.mean) / self.scale @ self.weights

    def save(self, path: str | Path) -> None:
        payload = {
            "features": list(self.features),
            "weights": self.weights.tolist(),
            "mean": self.mean.tolist(),
            "scale": self.scale.tolist(),
        }
        Path(path).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> Self:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("features") != list(cls.features):
            raise ValueError("the model was trained with a different feature list")
        model = cls()
        model.weights, model.mean, model.scale = (
            np.asarray(payload[name], dtype=float) for name in ("weights", "mean", "scale")
        )
        shapes = {model.weights.shape, model.mean.shape, model.scale.shape}
        if shapes != {(len(cls.features),)} or not np.isfinite(model.weights).all():
            raise ValueError("the model file is malformed")
        return model
