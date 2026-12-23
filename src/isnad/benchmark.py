"""The evaluation setup, defined once so training and testing cannot drift apart."""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path

from .corpus import Passage, Question, load_squad


@dataclass(frozen=True)
class Benchmark:
    passages: list[Passage]
    train: list[Question]
    dev: list[Question]
    test: list[Question]


def load_benchmark(folder: str | Path, train_size: int = 4000, seed: int = 7) -> Benchmark:
    """Train on Arabic-SQuAD, choose settings on ARCD train, report on ARCD test.

    The two ARCD files share a few articles, so test questions about any article
    seen in the development file are removed.
    """
    folder = Path(folder)
    squad_passages, squad_questions = load_squad(folder / "Arabic-SQuAD.json")
    dev_passages, dev = load_squad(folder / "arcd-train.json")
    test_passages, test = load_squad(folder / "arcd-test.json")
    pool: dict[str, Passage] = {}
    for p in [*dev_passages, *test_passages, *squad_passages]:
        pool.setdefault(p.id, p)
    seen = {p.title for p in dev_passages}
    held_out = {p.id for p in test_passages if p.title not in seen} - {p.id for p in dev_passages}
    rng = random.Random(seed)  # noqa: S311 - sampling, not security
    train = rng.sample(squad_questions, min(train_size, len(squad_questions)))
    return Benchmark(list(pool.values()), train, dev, [q for q in test if q.passage_id in held_out])
