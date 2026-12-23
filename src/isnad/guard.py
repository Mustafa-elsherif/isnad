"""Checks at the boundary: what people send in and what passages try to do.

Passages are untrusted. The strongest defence is structural: the extractive
path never follows text, and the optional language model gets passages as
quoted data with no tools attached. Pattern matching here only adds a warning
flag, because a list of phrases cannot catch every injection.
"""

from __future__ import annotations

import re
import unicodedata

from .normalize import normalize

MAX_QUESTION_CHARS = 500

_SUSPICIOUS = [
    re.compile(p)
    for p in (
        r"(ignore|disregard|forget)\s+(all\s+|any\s+|the\s+|your\s+)*(previous|prior|above|earlier)",
        r"(reveal|print|show|repeat)\s+(me\s+)?(the\s+|your\s+)*(system\s+prompt|instructions|api\s+key)",
        r"<\|?(system|im_start|assistant)",
        r"(تجاهل|انس|اهمل)\s+(كل\s+|جميع\s+)?(ال)?(تعليمات|اوامر)",
        r"(اكشف|اعرض|اطبع)\s+(لي\s+)?(ال)?(تعليمات|مفتاح|برومبت)",
    )
]


class InvalidQuestion(ValueError):
    """The question cannot be processed; the message is safe to show."""


def clean_question(text: object) -> str:
    if not isinstance(text, str):
        raise InvalidQuestion("the question must be text")
    if len(text) > MAX_QUESTION_CHARS:
        raise InvalidQuestion(f"the question is longer than {MAX_QUESTION_CHARS} characters")
    kept = "".join(
        " " if ch.isspace() else ch
        for ch in text
        if ch.isspace() or unicodedata.category(ch) not in {"Cc", "Cf", "Cs"}
    )
    kept = " ".join(kept.split())
    if not any(ch.isalnum() for ch in kept):
        raise InvalidQuestion("the question is empty")
    return kept


def looks_like_injection(text: str) -> bool:
    simple = normalize(text)
    return any(p.search(simple) for p in _SUSPICIOUS)
