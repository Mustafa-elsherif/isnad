"""Does the page's engine give the answers of the Python one?

Asks both every question of a set, and counts how often the same passage comes first, the same
sentence is quoted, and by how much the scores differ. Needs Node.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from isnad.benchmark import load_benchmark
from isnad.books import read_collection
from isnad.engine import Engine

ROOT = Path(__file__).resolve().parent.parent
ASK = """
import { readFileSync, writeFileSync } from "node:fs";
import { Engine } from "ENGINE";
const [,, input, output, models] = process.argv;
const { passages, questions, classical } = JSON.parse(readFileSync(input));
const started = performance.now();
const engine = new Engine(passages, JSON.parse(readFileSync(models)), { classical });
const ready = performance.now();
const answers = questions.map((q) => {
  const { status, evidence, hits } = engine.ask(q);
  return { status, first: hits[0]?.passage.id, score: hits[0]?.score,
    quotes: evidence.map((e) => [e.passage.id, e.start, e.end, e.score]) };
});
const done = performance.now();
writeFileSync(output, JSON.stringify({ answers, index: ready - started,
  ask: (done - ready) / questions.length }));
"""


def compare(passages, questions: list[str], name: str) -> dict:
    engine = Engine(passages)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        given = {
            "passages": [
                {"id": p.id, "title": p.title, "text": p.text, "nth": p.nth} for p in passages
            ],
            "questions": questions,
            "classical": bool(passages[0].book),
        }
        (work / "in.json").write_text(json.dumps(given, ensure_ascii=False), "utf-8")
        module = (ROOT / "web/engine/engine.mjs").as_uri()
        (work / "ask.mjs").write_text(ASK.replace("ENGINE", module), "utf-8")
        node = shutil.which("node") or sys.exit("this needs Node")
        subprocess.run(  # noqa: S603 - our own script, and no shell
            [node, work / "ask.mjs", work / "in.json", work / "out.json",
             ROOT / "web/engine/models.json"],
            check=True,
        )  # fmt: skip
        other = json.loads((work / "out.json").read_text("utf-8"))
    same = {"passage": 0, "quote": 0, "status": 0, "three quotes": 0}
    apart = 0.0
    for question, theirs in zip(questions, other["answers"], strict=True):
        ours = engine.ask(question)
        hits = engine.search(question, 1)
        quotes = [(e.passage.id, e.start, e.end) for e in ours.evidence]
        found = [tuple(q[:3]) for q in theirs["quotes"]]
        same["passage"] += bool(hits) and hits[0].passage.id == theirs["first"]
        same["quote"] += quotes[:1] == found[:1]
        same["three quotes"] += quotes == found
        same["status"] += ours.status == theirs["status"]
        if hits:
            apart = max(apart, abs(hits[0].score - theirs["score"]))
        if quotes != found:
            print(f"  {name}: {question}\n    python {quotes}\n    page   {found}", file=sys.stderr)
    return {
        "questions": len(questions),
        **same,
        "largest difference in score": round(apart, 6),
        "page: index seconds": round(other["index"] / 1000, 2),
        "page: ms per question": round(other["ask"], 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", action="store_true", help="also the 615 test questions")
    args = parser.parse_args()
    asked = [
        q
        for name in ("shelf_dev", "shelf_test")
        for q in json.loads((ROOT / "data" / f"{name}.json").read_text("utf-8"))
    ]
    report = {
        "books": compare(
            read_collection(ROOT / "web/books"), [q["question"] for q in asked], "books"
        )
    }
    if args.benchmark:
        bench = load_benchmark(ROOT / "data/raw")
        report["benchmark"] = compare(bench.passages, [q.text for q in bench.test], "benchmark")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
