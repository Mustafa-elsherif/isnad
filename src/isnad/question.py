"""What kind of answer a question expects."""

from __future__ import annotations

import re
from enum import StrEnum

from .tokenize import words


class AnswerType(StrEnum):
    TIME = "time"
    NUMBER = "number"
    PLACE = "place"
    PERSON = "person"
    REASON = "reason"
    OTHER = "other"


_CUES = {
    AnswerType.TIME: {"متي", "تاريخ", "سنه", "عام"},
    AnswerType.NUMBER: {"كم", "عدد", "مساحه", "نسبه", "طول"},
    AnswerType.PLACE: {"اين"},
    AnswerType.PERSON: {"من"},
    AnswerType.REASON: {"لماذا", "سبب"},
}
_MONTHS = set(
    "يناير فبراير مارس ابريل مايو يونيو يوليو اغسطس سبتمبر اكتوبر نوفمبر ديسمبر".split()
)
_PLACE = {"في", "مدينه", "دوله", "شمال", "جنوب", "شرق", "غرب", "قرب", "تقع", "يقع"}
_REASON = {"بسبب", "لان", "نتيجه", "ادي", "لذلك", "بهدف"}
_YEAR = re.compile(r"^(?:1\d{3}|20\d{2})$")


def answer_type(question: str) -> AnswerType:
    tokens = words(question)
    # "من" also means "from", so it only signals a person at the start.
    if tokens[:1] == ["من"]:
        return AnswerType.PERSON
    for kind in (AnswerType.TIME, AnswerType.NUMBER, AnswerType.PLACE, AnswerType.REASON):
        if _CUES[kind] & set(tokens):
            return kind
    return AnswerType.OTHER


def type_match(kind: AnswerType, text: str) -> float:
    """1.0 when ``text`` holds the kind of thing the question asks for."""
    tokens = set(words(text))
    if kind is AnswerType.TIME:
        return float(bool(tokens & _MONTHS) or any(_YEAR.match(t) for t in tokens))
    if kind is AnswerType.NUMBER:
        return float(any(any(ch.isdigit() for ch in t) for t in tokens))
    if kind is AnswerType.PLACE:
        return float(bool(tokens & _PLACE))
    if kind is AnswerType.REASON:
        return float(bool(tokens & _REASON))
    return 0.0
