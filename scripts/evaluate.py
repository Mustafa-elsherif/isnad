"""Score every retrieval mode and the reader; write results.json."""

from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

from isnad.benchmark import load_benchmark
from isnad.metrics import bootstrap_interval, contains_answer, reciprocal_rank, token_f1
from isnad.reader import SentenceReader
from isnad.reranker import Reranker
from isnad.retriever import MODES, Hit, Retriever

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "src" / "isnad" / "models"


def summary(values, clusters) -> dict:
    low, high = bootstrap_interval(values, clusters)
    return {"mean": round(float(np.mean(values)), 4), "ci95": [round(low, 4), round(high, 4)]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "results.json")
    args = parser.parse_args()
    bench = load_benchmark(args.data)
    started = time.perf_counter()
    retriever = Retriever(bench.passages, Reranker.load(MODELS / "reranker.json"))
    report: dict = {
        "passages": len(bench.passages),
        "index_seconds": round(time.perf_counter() - started, 1),
        "python": platform.python_version(),
    }
    reader = SentenceReader.load(MODELS / "reader.json")

    for split, questions in (("dev", bench.dev), ("test", bench.test)):
        clusters = [q.passage_id for q in questions]
        block: dict = {"questions": len(questions), "retrieval": {}}
        first: dict[str, list[float]] = {}
        hits_by_question: list[list[Hit]] = []
        for mode in MODES:
            retriever._pair.cache_clear()
            started = time.perf_counter()
            results = [retriever.search(q.text, 11, mode) for q in questions]
            elapsed = (time.perf_counter() - started) / len(questions) * 1000
            ids = [[h.passage.id for h in r] for r in results]
            first[mode] = [
                float(r[:1] == [q.passage_id]) for r, q in zip(ids, questions, strict=True)
            ]
            block["retrieval"][mode] = {
                "recall@1": summary(first[mode], clusters),
                "recall@5": summary(
                    [float(q.passage_id in r[:5]) for r, q in zip(ids, questions, strict=True)],
                    clusters,
                ),
                "mrr@10": summary(
                    [reciprocal_rank(r, q.passage_id) for r, q in zip(ids, questions, strict=True)],
                    clusters,
                ),
                "ms_per_query": round(elapsed, 1),
            }
            if mode == "rerank":
                hits_by_question = results
        gain = [a - b for a, b in zip(first["rerank"], first["char"], strict=True)]
        block["rerank_minus_char_recall@1"] = summary(gain, clusters)

        answers: dict[str, dict] = {}
        for name in ("gold_passage", "end_to_end"):
            best, top3, f1, lead = [], [], [], []
            for q, hits in zip(questions, hits_by_question, strict=True):
                gold = [Hit(retriever.by_id[q.passage_id], 0.0, 1)]
                source = gold if name == "gold_passage" else hits[:5]
                found = reader.read(q.text, source, 3)
                texts = [e.text for e in found]
                best.append(float(bool(texts) and contains_answer(texts[0], q.answers)))
                top3.append(float(any(contains_answer(t, q.answers) for t in texts)))
                f1.append(
                    max((token_f1(texts[0], a) for a in q.answers), default=0.0) if texts else 0.0
                )
                opening = SentenceReader.candidates(q.text, source[0].passage)[0] if source else []
                lead.append(
                    float(
                        bool(opening)
                        and contains_answer(source[0].passage.text[slice(*opening[0])], q.answers)
                    )
                )
            answers[name] = {
                "sentence_has_answer@1": summary(best, clusters),
                "sentence_has_answer@3": summary(top3, clusters),
                "first_sentence_baseline": summary(lead, clusters),
                "token_f1": summary(f1, clusters),
            }
        block["reader"] = answers

        # Can the score tell answerable questions from ones whose passage is missing?
        present = [h[0].score if h else -99.0 for h in hits_by_question]
        absent = []
        for q, hits in zip(questions, hits_by_question, strict=True):
            rest = [h.score for h in hits if h.passage.id != q.passage_id]
            absent.append(rest[0] if rest else -99.0)
        labels = [1] * len(present) + [0] * len(absent)
        block["abstention_auroc"] = round(float(roc_auc_score(labels, present + absent)), 4)
        if split == "dev":
            order = np.sort(absent)
            threshold = float(order[int(0.8 * len(order))])
            report["threshold"] = round(threshold, 4)
        kept = np.asarray(present) >= report["threshold"]
        refused = np.asarray(absent) < report["threshold"]
        block["at_threshold"] = {
            "answerable_kept": round(float(kept.mean()), 4),
            "unanswerable_refused": round(float(refused.mean()), 4),
        }
        report[split] = block
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
