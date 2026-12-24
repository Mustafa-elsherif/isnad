"""Pick the sentence that answers a question and point at its exact position."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from .chunk import sentences
from .classical import BOOK_SENTENCE_FEATURES, sentence_facts
from .corpus import Passage
from .linear import LinearRanker
from .question import AnswerType, answer_type, type_match
from .retriever import Hit
from .tokenize import char_ngrams, terms, words

SENTENCE_FEATURES = (
    "coverage", "novel_coverage", "neighbour_coverage", "ngram_coverage",
    "type_match", "type_missing", "first_sentence", "position", "log_length", "passage_rank",
)  # fmt: skip


@dataclass(frozen=True, slots=True)
class Evidence:
    """A verbatim quote: ``passage.text[start:end] == text`` always holds."""

    passage: Passage
    start: int
    end: int
    score: float

    @property
    def text(self) -> str:
        return self.passage.text[self.start : self.end]


class SentenceReader(LinearRanker):
    features = SENTENCE_FEATURES

    @staticmethod
    def candidates(question: str, passage: Passage, rank: int = 1) -> tuple[list, np.ndarray]:
        spans = sentences(passage.text)
        kind = answer_type(question)
        q_terms, q_grams = set(terms(question)), set(char_ngrams(question))
        texts = [passage.text[a:b] for a, b in spans]
        covered = [q_terms & set(terms(t)) for t in texts]
        size = max(len(q_terms), 1)
        # The title already names the subject, so a sentence should earn credit
        # for the words that ask something about it.
        novel = q_terms - set(terms(passage.title))
        checkable = kind not in {AnswerType.PERSON, AnswerType.OTHER}
        rows = []
        for i, text in enumerate(texts):
            around = covered[i].union(*covered[max(i - 1, 0) : i + 2])
            grams = set(char_ngrams(text))
            matched = type_match(kind, text)
            rows.append(
                [
                    len(covered[i]) / size,
                    len(covered[i] & novel) / max(len(novel), 1),
                    len(around) / size,
                    len(q_grams & grams) / max(len(q_grams), 1),
                    matched,
                    float(checkable and not matched),
                    float(i == 0),
                    i / len(texts),
                    float(np.log1p(len(words(text)))),
                    1 / rank,
                ]
            )
        return spans, np.asarray(rows, dtype=float).reshape(-1, len(SENTENCE_FEATURES))

    def read(self, question: str, hits: Sequence[Hit], k: int = 3) -> list[Evidence]:
        found: list[Evidence] = []
        query_words = words(question)
        for hit in hits:
            spans, features = self.candidates(question, hit.passage, hit.rank)
            for (start, end), score in zip(spans, self.score(features), strict=True):
                sentence = hit.passage.text[start:end]
                if sentence.rstrip().endswith(("؟", "?")) and words(sentence) == query_words:
                    continue
                found.append(Evidence(hit.passage, start, end, float(score)))
        return sorted(found, key=lambda e: -e.score)[:k]


class BookSentenceReader(SentenceReader):
    features = SENTENCE_FEATURES + BOOK_SENTENCE_FEATURES

    @staticmethod
    def candidates(question: str, passage: Passage, rank: int = 1) -> tuple[list, np.ndarray]:
        spans, rows = SentenceReader.candidates(question, passage, rank)
        more = [sentence_facts(question, passage.title, passage.text[a:b]) for a, b in spans]
        facts = np.asarray(more, dtype=float).reshape(-1, len(BOOK_SENTENCE_FEATURES))
        return spans, np.hstack([rows, facts])
