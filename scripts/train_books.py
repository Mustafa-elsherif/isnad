"""Train the rankers for old books without a single labelled question about them.

The books label themselves. A chapter called "the mosque of X" that says "this mosque was founded by
Y in the year Z" answers three questions, and this script writes them: who built it, when, and where
it stands. The questions name the subject in full or in part, as people do.

Such questions know headings and deeds and nothing else, so the 4,000 questions about modern text
are learned from as well, and count for more. Fifty questions written by hand choose the two numbers
that the rest cannot teach. Fifty others, in data/shelf_test.json, only ever measure the result.
"""

from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np

from isnad.benchmark import load_benchmark
from isnad.books import read_collection
from isnad.classical import DEEDS
from isnad.metrics import contains_answer, holds_answer
from isnad.reader import BookSentenceReader
from isnad.reranker import BookReranker
from isnad.retriever import Retriever
from isnad.tokenize import words

ROOT = Path(__file__).resolve().parent.parent
BUILD, NAME, DIE, BORN, _, STAND, _ = DEEDS
PLACES = (
    "جامع مدرسه مسجد دير دار كنيسه رحبه حمام حاره خط سوق سويقه باب زاويه قيساريه حكر خانقاه رباط "
    "قنطره قناطر بركه خوخه منظره قصر خزانه مصلي درب فندق خان وكاله اصطبل بستان جزيره خليج بير حوض "
    "مارستان قلعه مدينه مشهد تربه قبه ميدان خطه عيد جبل ديوان"
).split()
_MARKS = re.compile(r"«\d+»|[*\d«»]|^(?:ذكر|وأما|خبر)\s+")
_YEAR = re.compile(r"ماي(?:ه|تين|تان)$")
# How much a question that the books wrote counts, beside one that a person wrote.
TRUST = 0.3


def dated(tokens: list[str]) -> bool:
    return "سنه" in tokens and any(_YEAR.search(t) for t in tokens)


def loosely(name: str, rng: random.Random) -> str:
    """The subject as someone might type it: in full, or without one of its words."""
    parts = name.split()
    if len(parts) > 2 and rng.random() < 0.5:
        parts.pop(rng.randrange(1, len(parts)))
    elif len(parts) == 2 and rng.random() < 0.25:
        parts = parts[1:]
    return " ".join(parts)


def written(passages, rng: random.Random):
    """Questions that the opening of a chapter answers: (question, passage, sentence)."""
    for i, passage in enumerate(passages):
        if passage.nth:
            continue
        name = _MARKS.sub("", _MARKS.sub("", passage.title)).strip(" :،")
        first = words(name)[:1]
        if not first or not 1 <= len(name.split()) <= 7:
            continue
        place = first[0].removeprefix("ال") in PLACES
        near = [passages[j] for j in range(i, min(i + 3, len(passages)))]
        near = [p for p in near if p.title == passage.title and p.book == passage.book]
        spans = [
            (p, n, words(p.text[a:b]))
            for p in near
            for n, (a, b) in enumerate(BookSentenceReader.candidates("", p)[0])
        ]

        def ask(forms, test, spans=spans, name=name):
            for p, n, tokens in spans:
                if test(tokens):
                    yield rng.choice(forms).format(loosely(name, rng)), p, n
                    return

        def told(deed, tokens):
            return any(deed.told.match(t) for t in tokens)

        if place:
            who = ["من بنى {}؟", "من أنشأ {}؟", "من الذي بنى {}؟", "من أسس {}؟", "من عمر {}؟"]
            when = ["متى بني {}؟", "في أي سنة أنشئ {}؟", "متى أنشئ {}؟", "ما تاريخ بناء {}؟"]
            why = ["لماذا سمي {} بهذا الاسم؟", "ما سبب تسمية {}؟", "إلى من ينسب {}؟"]
            where = ["أين يقع {}؟", "أين كان {}؟", "أين {}؟", "ما موضع {}؟"]
            yield from ask(who, lambda t: told(BUILD, t))
            yield from ask(when, lambda t: told(BUILD, t) and dated(t))
            yield from ask(why, lambda t: told(NAME, t))
            yield from ask(where, lambda t: told(STAND, t))
        else:
            yield from ask(["متى توفي {}؟", "متى مات {}؟"], lambda t: told(DIE, t) and dated(t))
            yield from ask(["متى ولد {}؟"], lambda t: told(BORN, t) and dated(t))
        if rng.random() < 0.35:
            yield from ask(["ما {}؟", "ماذا قيل عن {}؟", "من هو {}؟"][place - 1 :], lambda t: True)


def modern(folder: Path):
    """The questions about modern text, with the passages of each article numbered in order."""
    bench = load_benchmark(folder)
    seen: Counter[str] = Counter()
    passages = []
    for p in bench.passages:
        passages.append(replace(p, book="modern", nth=seen[p.title]))
        seen[p.title] += 1
    return passages, bench.train


def learn(passages, questions):
    """What the two rankers see for each question, and which one was right."""
    retriever = Retriever(passages)
    position = {p.id: i for i, p in enumerate(passages)}
    rank, read = [], []
    for question, home, answers in questions:
        chosen, features = retriever.features(question)
        right = np.flatnonzero(chosen == position[home])
        if right.size and len(chosen) > 1:
            rank.append((features, int(right[0])))
        passage = passages[position[home]]
        spans, rows = BookSentenceReader.candidates(question, passage)
        holds = answers(passage, spans)
        # More than one match means the label is ambiguous, so skip it.
        if len(holds) == 1 and len(spans) > 1:
            read.append((rows, holds[0]))
    return rank, read


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--books", type=Path, default=ROOT / "web" / "books")
    parser.add_argument("--data", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--out", type=Path, default=ROOT / "src" / "isnad" / "models")
    args = parser.parse_args()
    shelf = read_collection(args.books)
    rng = random.Random(7)  # noqa: S311 - sampling, not security
    own = [(q, p.id, lambda _p, _s, n=n: [n]) for q, p, n in written(shelf, rng)]
    texts, asked = modern(args.data)
    theirs = [
        (
            q.text,
            q.passage_id,
            lambda p, spans, a=q.answers: [
                i for i, (x, y) in enumerate(spans) if contains_answer(p.text[x:y], a)
            ],
        )
        for q in asked
    ]
    old, new = learn(shelf, own), learn(texts, theirs)
    print(f"{len(own)} questions written from the books, {len(theirs)} about modern text")
    trusts = [[TRUST] * len(a) + [1.0] * len(b) for a, b in zip(old, new, strict=True)]
    reranker = BookReranker().fit(old[0] + new[0], trust=trusts[0])
    reader = BookSentenceReader().fit(old[1] + new[1], trust=trusts[1])

    retriever = Retriever(shelf, reranker)
    choosing = json.loads((ROOT / "data/shelf_dev.json").read_text(encoding="utf-8"))
    results = [(q, retriever.search(q["question"], 5)) for q in choosing]
    column = reader.features.index("passage_rank")
    reader.mean[column], reader.scale[column] = 0.0, 1.0
    best = (-1.0, 0.0)
    for weight in (0.5, 1.0, 2.0, 3.0, 4.0, 6.0):
        reader.weights[column] = weight
        first = third = 0
        for q, hits in results:
            held = [holds_answer(e.text, q["answers"]) for e in reader.read(q["question"], hits, 3)]
            first += held[0]
            third += any(held)
        print(
            f"passage weight {weight}: first quote {first}, one of three {third}, of {len(results)}"
        )
        best = max(best, (first + third / 2, -weight))
    reader.weights[column] = -best[1]

    # How high can a passage score when the chapter that holds the answer is not there?
    without = []
    for question, home, _ in own[::7]:
        gone = retriever.by_id[home].title
        left = [h for h in retriever.search(question, 40) if h.passage.title != gone]
        without.append(left[0].score if left else -99.0)
    print(f"CONFIDENT_IN_BOOKS = {np.sort(without)[int(0.8 * len(without))]:.4f}")
    reranker.save(args.out / "books_reranker.json")
    reader.save(args.out / "books_reader.json")


if __name__ == "__main__":
    main()
