"""Sentence splitting and chunking for documents people bring themselves."""

from __future__ import annotations

import re

from .corpus import Passage, passage_id

# A new line ends a sentence whatever stands before it.
_END = re.compile(r"(?<=[.!?؟؛])\s+|\s*\n\s*")


def sentences(text: str) -> list[tuple[int, int]]:
    """[start, end) spans of non-empty sentences in ``text``."""
    result: list[tuple[int, int]] = []
    start = 0
    for boundary in [*(m.span() for m in _END.finditer(text)), (len(text), len(text))]:
        raw = text[start : boundary[0]]
        if raw.strip():
            lead = len(raw) - len(raw.lstrip())
            result.append((start + lead, start + len(raw.rstrip())))
        start = boundary[1]
    return result


def chunk(title: str, text: str, max_chars: int = 700, overlap: int = 1) -> list[Passage]:
    """Group whole sentences into passages, repeating ``overlap`` sentences between them."""
    if max_chars < 1 or overlap < 0:
        raise ValueError("max_chars must be positive and overlap cannot be negative")
    spans = sentences(text)
    out: list[Passage] = []
    i = 0
    while i < len(spans):
        j = i + 1
        while j < len(spans) and spans[j][1] - spans[i][0] <= max_chars:
            j += 1
        body = text[spans[i][0] : spans[j - 1][1]]
        out.append(Passage(passage_id(f"{title}\n{body}"), title, body))
        if j == len(spans):
            break
        i = max(j - overlap, i + 1)
    return out
