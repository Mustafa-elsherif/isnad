"""Arabic normalisation that remembers where every character came from.

Search needs a simplified spelling, while a citation needs the original text.
``normalize_with_offsets`` returns both the simplified string and, for each of
its characters, the index of the source character it was made from.
"""

from __future__ import annotations

import unicodedata

_MAP = {
    "أ": "ا",
    "إ": "ا",
    "آ": "ا",
    "ٱ": "ا",
    "ى": "ي",
    "ی": "ي",
    "ئ": "ي",
    "ؤ": "و",
    "ة": "ه",
    "ک": "ك",
    "ۀ": "ه",
}
_MAP.update({chr(0x0660 + i): str(i) for i in range(10)})
_MAP.update({chr(0x06F0 + i): str(i) for i in range(10)})
_TATWEEL = "\u0640"


def _dropped(ch: str) -> bool:
    """Diacritics, tatweel and invisible formatting characters carry no search value."""
    return ch == _TATWEEL or unicodedata.category(ch) in {"Mn", "Cf"}


def normalize_with_offsets(text: str) -> tuple[str, list[int]]:
    out: list[str] = []
    offsets: list[int] = []
    for i, ch in enumerate(text):
        if _dropped(ch):
            continue
        for low in _MAP.get(ch, ch).lower():
            if _dropped(low):
                continue
            out.append(low)
            offsets.append(i)
    return "".join(out), offsets


def normalize(text: str) -> str:
    return normalize_with_offsets(text)[0]
