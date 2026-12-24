"""Tokens, light stemming and character n-grams for Arabic."""

from __future__ import annotations

import re

from .normalize import normalize, normalize_with_offsets

_WORD = re.compile(r"[^\W_]+", re.UNICODE)

STOPWORDS = frozenset(
    normalize(w)
    for w in (
        "في من على إلى عن مع هو هي هم هذا هذه ذلك تلك التي الذي الذين ما ماذا متى أين كيف "
        "كم أي هل لماذا أن إن كان كانت يكون تكون قد لقد لم لن لا أو ثم و ف ب ل ك كل بعض بين "
        "بعد قبل عند حتى إذا كما أما لكن بل غير منذ حيث عام "
        # "son of": the stem of "built" is spelled the same, and names are full of it.
        "بن"
    ).split()
)
_PREFIXES = ("وال", "بال", "كال", "فال", "لل", "ال", "و")
_SUFFIXES = ("ها", "ان", "ات", "ون", "ين", "يه", "ه", "ي")


def stem(token: str) -> str:
    """Strip common affixes in the style of the light10 stemmer.

    A stem always keeps at least two characters after a prefix and after a
    suffix, so short words are left alone.
    """
    for prefix in _PREFIXES:
        minimum = 3 if prefix == "و" else 2
        if token.startswith(prefix) and len(token) - len(prefix) >= minimum:
            token = token[len(prefix) :]
            break
    for suffix in _SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 2:
            token = token[: -len(suffix)]
    return token


def words(text: str) -> list[str]:
    return _WORD.findall(normalize(text))


def terms(text: str, *, stemming: bool = True, stopwords: bool = True) -> list[str]:
    tokens = words(text)
    if stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS]
    return [stem(t) for t in tokens] if stemming else tokens


def spans(text: str) -> list[tuple[str, int, int]]:
    """Normalised words with their [start, end) position in the original text."""
    norm, offsets = normalize_with_offsets(text)
    return [(m.group(), offsets[m.start()], offsets[m.end() - 1] + 1) for m in _WORD.finditer(norm)]


def char_ngrams(text: str, low: int = 3, high: int = 5) -> list[str]:
    grams: list[str] = []
    for word in words(text):
        padded = f"_{word}_"
        for n in range(low, high + 1):
            grams.extend(padded[i : i + n] for i in range(len(padded) - n + 1))
    return grams
