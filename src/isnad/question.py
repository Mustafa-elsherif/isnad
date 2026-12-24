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
_MONTHS = set("يناير فبراير مارس ابريل مايو يونيو يوليو اغسطس سبتمبر اكتوبر نوفمبر ديسمبر".split())
# Older books date by the Hijri calendar and write their numbers out in words.
_HIJRI = set("محرم المحرم صفر ربيع جمادي رجب شعبان رمضان شوال القعده الحجه".split())
_HUNDREDS = re.compile(r"ماي(?:ه|تين|تان)$")
_COUNTS = set(
    "الف الاف مليون ملايين مليار عشرون عشرين ثلاثون ثلاثين اربعون اربعين خمسون خمسين ستون ستين "
    "سبعون سبعين ثمانون ثمانين تسعون تسعين".split()
)
_NAMED = {"بن", "ابن", "بنت", "ابو", "ابي", "ابا"}
_PLACE = {"في", "مدينه", "دوله", "شمال", "جنوب", "شرق", "غرب", "قرب", "تقع", "يقع"}
_REASON = {"بسبب", "لان", "نتيجه", "ادي", "لذلك", "بهدف", "سببه", "وسبب", "لاجل"}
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
    hundreds = any(_HUNDREDS.search(t) for t in tokens)
    if kind is AnswerType.TIME:
        written = hundreds and "سنه" in tokens
        dated = bool(tokens & (_MONTHS | _HIJRI)) or any(_YEAR.match(t) for t in tokens)
        return float(dated or written)
    if kind is AnswerType.NUMBER:
        counted = hundreds or bool(tokens & _COUNTS)
        return float(counted or any(any(ch.isdigit() for ch in t) for t in tokens))
    if kind is AnswerType.PERSON:
        return float(bool(tokens & _NAMED))
    if kind is AnswerType.PLACE:
        return float(bool(tokens & _PLACE))
    if kind is AnswerType.REASON:
        return float(bool(tokens & _REASON))
    return 0.0
