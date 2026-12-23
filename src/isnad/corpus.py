"""Passages, questions and the loaders that produce them."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Passage:
    id: str
    title: str
    text: str


@dataclass(frozen=True, slots=True)
class Question:
    id: str
    text: str
    passage_id: str
    answers: tuple[str, ...]


def passage_id(text: str) -> str:
    """Content-derived id: the same passage in two files gets one id."""
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def load_squad(path: str | Path) -> tuple[list[Passage], list[Question]]:
    """Read a SQuAD-format file, merging repeated passages."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    passages: dict[str, Passage] = {}
    questions: list[Question] = []
    for article in payload["data"]:
        for paragraph in article["paragraphs"]:
            text = paragraph["context"].strip()
            if not text:
                continue
            pid = passage_id(text)
            passages.setdefault(pid, Passage(pid, article.get("title", ""), text))
            for qa in paragraph["qas"]:
                answers = tuple(a["text"] for a in qa["answers"] if a["text"].strip())
                if answers and qa["question"].strip():
                    questions.append(Question(str(qa["id"]), qa["question"], pid, answers))
    return list(passages.values()), questions


def write_jsonl(passages: list[Passage], path: str | Path) -> None:
    with Path(path).open("w", encoding="utf-8") as fh:
        for p in passages:
            fh.write(json.dumps(asdict(p), ensure_ascii=False) + "\n")


def read_jsonl(path: str | Path) -> list[Passage]:
    with Path(path).open(encoding="utf-8") as fh:
        return [Passage(**json.loads(line)) for line in fh if line.strip()]
