"""The public entry point: ask a question, get a quoted and located answer."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from .books import read_collection
from .corpus import Passage
from .guard import clean_question, looks_like_injection
from .llm import rewrite
from .reader import BookSentenceReader, Evidence, SentenceReader
from .reranker import BookReranker, Reranker
from .retriever import Hit, Retriever

# 80th percentile of the top score when the right passage is absent, measured
# on the development questions by scripts/evaluate.py.
CONFIDENT_SCORE = 6.1334
# The same for old books, measured by scripts/train_books.py on the questions it writes.
CONFIDENT_IN_BOOKS = 8.9830


@dataclass(frozen=True, slots=True)
class Answer:
    question: str
    text: str
    status: str  # "confident", "uncertain" or "not_found"
    evidence: tuple[Evidence, ...]
    generated: bool = False

    def to_dict(self) -> dict:
        return {
            "question": self.question,
            "answer": self.text,
            "status": self.status,
            "generated": self.generated,
            "sources": [
                {
                    "number": n,
                    "passage_id": e.passage.id,
                    "title": e.passage.title,
                    "book": e.passage.book,
                    "page": e.passage.page_at(e.start),
                    "quote": e.text,
                    "start": e.start,
                    "end": e.end,
                    "suspicious": looks_like_injection(e.passage.text),
                }
                for n, e in enumerate(self.evidence, 1)
            ],
        }


class Engine:
    def __init__(
        self,
        passages: Sequence[Passage],
        chat: Callable[[str, str], str] | None = None,
        classical: bool | None = None,
    ) -> None:
        models = resources.files("isnad") / "models"
        if classical is None:
            classical = bool(passages) and bool(passages[0].book)
        with resources.as_file(models) as folder:
            if classical:
                reranker = BookReranker.load(folder / "books_reranker.json")
                self.reader = BookSentenceReader.load(folder / "books_reader.json")
            else:
                reranker = Reranker.load(folder / "reranker.json")
                self.reader = SentenceReader.load(folder / "reader.json")
        self.confident = CONFIDENT_IN_BOOKS if classical else CONFIDENT_SCORE
        self.retriever = Retriever(passages, reranker, classical=classical)
        self.chat = chat

    @classmethod
    def open(cls, path: str | Path, chat: Callable[[str, str], str] | None = None) -> Engine:
        """An engine over a ``.jsonl`` collection, one book, or a folder of books."""
        return cls(read_collection(path), chat)

    def search(self, question: str, k: int = 5) -> list[Hit]:
        return self.retriever.search(clean_question(question), max(1, min(k, 20)))

    def ask(self, question: str) -> Answer:
        question = clean_question(question)
        hits = self.retriever.search(question, 5)
        evidence = tuple(self.reader.read(question, hits, 3))
        if not evidence:
            return Answer(question, "", "not_found", ())
        status = "confident" if hits[0].score >= self.confident else "uncertain"
        if self.chat and status == "confident":
            # Suspicious passages are shown to people but never sent to the model.
            safe = tuple(e for e in evidence if not looks_like_injection(e.passage.text))
            text = rewrite(self.chat, question, [e.text for e in safe]) if safe else None
            if text:
                return Answer(question, text, status, safe, generated=True)
        return Answer(question, evidence[0].text, status, evidence)
