"""Train the reranker and the sentence reader on Arabic-SQuAD."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from isnad.benchmark import load_benchmark
from isnad.metrics import contains_answer
from isnad.reader import SentenceReader
from isnad.reranker import Reranker
from isnad.retriever import Retriever

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--out", type=Path, default=ROOT / "src" / "isnad" / "models")
    parser.add_argument("--size", type=int, default=4000)
    args = parser.parse_args()
    bench = load_benchmark(args.data, args.size)
    retriever = Retriever(bench.passages)
    position = {p.id: i for i, p in enumerate(retriever.passages)}

    rank_groups, read_groups = [], []
    for question in bench.train:
        chosen, features = retriever.features(question.text)
        right = np.flatnonzero(chosen == position[question.passage_id])
        if right.size and len(chosen) > 1:
            rank_groups.append((features, int(right[0])))
        passage = retriever.by_id[question.passage_id]
        spans, rows = SentenceReader.candidates(question.text, passage)
        holds = [
            i for i, (a, b) in enumerate(spans)
            if contains_answer(passage.text[a:b], question.answers)
        ]
        # More than one match means the label is ambiguous, so skip it.
        if len(holds) == 1 and len(spans) > 1:
            read_groups.append((rows, holds[0]))

    args.out.mkdir(parents=True, exist_ok=True)
    Reranker().fit(rank_groups).save(args.out / "reranker.json")
    SentenceReader().fit(read_groups).save(args.out / "reader.json")
    print(f"reranker: {len(rank_groups)} questions, reader: {len(read_groups)} questions")


if __name__ == "__main__":
    main()
