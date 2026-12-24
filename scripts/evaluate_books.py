"""Ask three old books a hundred questions and count the quotes that hold the answer.

The questions were written from general knowledge of Egypt's history before any answer was seen.
Fifty helped to choose settings. The other fifty were asked once, and theirs is the result.

A quote counts when it holds an expected name, date or word. A right quote that puts it another way
is therefore counted as wrong, and now and then a lucky word as right.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from isnad.books import read_collection
from isnad.engine import Engine
from isnad.metrics import bootstrap_interval, holds_answer

ROOT = Path(__file__).resolve().parent.parent


def summary(values: list[float]) -> dict:
    low, high = bootstrap_interval(values, [str(i) for i in range(len(values))])
    return {"mean": round(float(np.mean(values)), 3), "ci95": [round(low, 3), round(high, 3)]}


def judge(engine: Engine, questions: list[dict], show: bool = False) -> dict:
    first, third, sure = [], [], []
    for q in questions:
        answer = engine.ask(q["question"])
        held = [holds_answer(e.text, q["answers"]) for e in answer.evidence]
        first.append(float(held[0]))
        third.append(float(any(held)))
        sure.append(answer.status == "confident")
        if show:
            e = answer.evidence[0]
            mark = "+" if held[0] else "~" if any(held) else "-"
            print(f"{mark} {q['question']} {e.passage.page_at(e.start)} {e.text[:160]!r}")
    known = [f for f, s in zip(first, sure, strict=True) if s]
    engine.first_quotes = first
    return {
        "first quote": summary(first),
        "one of three quotes": summary(third),
        "sure of itself": sum(sure),
        "right when sure": round(float(np.mean(known)), 3) if known else None,
    }


def main() -> None:
    passages = read_collection(ROOT / "web" / "books")
    engines = {
        "ranker trained on modern text": Engine(passages, classical=False),
        "ranker that also learned from the books": Engine(passages),
    }
    sets = {
        name: json.loads((ROOT / "data" / f"shelf_{name}.json").read_text(encoding="utf-8"))
        for name in ("dev", "test")
    }
    report = {"passages": len(passages)} | {
        split: {"questions": len(asked)}
        | {name: judge(e, asked, "--show" in sys.argv) for name, e in engines.items()}
        for split, asked in sets.items()
    }
    before, after = (e.first_quotes for e in engines.values())  # Of the last set, the test.
    report["test"]["gain in first quotes"] = summary(
        [b - a for a, b in zip(before, after, strict=True)]
    )
    text = json.dumps(report, ensure_ascii=False, indent=2)
    (ROOT / "docs" / "books_results.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
