"""Classical Arabic books, with the printed page of every word kept.

The books come from the OpenITI corpus, whose files mark headings, paragraphs and the end of each
printed page. ``read_openiti`` turns such a file into a ``Book``: one string of clean text, and
where in it the chapters, pages and passages lie. A quote from a book can then be cited the way a
scholar would cite it, by volume and page.
"""

from __future__ import annotations

import gzip
import json
import re
from bisect import bisect_right
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .chunk import sentences
from .corpus import Passage, read_jsonl

_HEADER_END = "#META#Header#End#"
_PAGE = re.compile(r"PageV(\d+)P(\d+)")
_PAGE_OR_TEXT = re.compile(r"(PageV\d+P\d+)")
_MILESTONE = re.compile(r"\s*\bms[A-Z]?\d+\b\s*")
_NOTE = re.compile(r"\s*(?:\(\d{1,3}\)|«\d{1,3}»)|\*")
_HEADING = re.compile(r"^### (\|+|\$+) ?(.*)$")
_CLOSED = re.compile(r"[.!?؟؛:»\"﴾)\]]$")
MAX_SENTENCE = 360
MAX_PASSAGE = 800


@dataclass(slots=True)
class Book:
    id: str
    title: str
    author: str
    died: int  # Hijri year
    text: str = ""
    # (start, level, title), (end, volume, page) and (start, end), each in order.
    chapters: list[tuple[int, int, str]] = field(default_factory=list)
    pages: list[tuple[int, int, int]] = field(default_factory=list)
    passages: list[tuple[int, int]] = field(default_factory=list)

    def page_at(self, offset: int) -> tuple[int, int] | None:
        """The volume and page that hold the character at ``offset``."""
        i = bisect_right(self.pages, offset, key=lambda p: p[0])
        return self.pages[i][1:] if i < len(self.pages) else None

    def chapter_at(self, offset: int) -> str:
        i = bisect_right(self.chapters, offset, key=lambda c: c[0])
        return self.chapters[i - 1][2] if i else ""

    def to_passages(self) -> list[Passage]:
        out: list[Passage] = []
        chapter, nth = -1, 0
        for n, (start, end) in enumerate(self.passages):
            here = bisect_right(self.chapters, start, key=lambda c: c[0])
            chapter, nth = here, nth + 1 if here == chapter else 0
            inside = [(max(e, start), v, p) for e, v, p in self.pages if start < e < end]
            first = self.page_at(start)
            turns = [(0, *first)] if first else []
            for e, _, _ in inside:
                after = self.page_at(e)
                if after:
                    turns.append((e - start, *after))
            out.append(
                Passage(
                    f"{self.id}:{n}",
                    self.chapter_at(start),
                    self.text[start:end],
                    f"{self.author}، {self.title}",
                    tuple(turns),
                    nth,
                )
            )
        return out


def _clean(text: str) -> str:
    text = _NOTE.sub("", _MILESTONE.sub(" ", text))
    text = text.replace("{", "﴿").replace("}", "﴾").replace("%~%", "…").replace("%", "")
    return re.sub(r"\s+([،؛.:؟!])", r"\1", re.sub(r"[ \t]+", " ", text)).strip()


def _breathe(text: str) -> str:
    """Give a very long sentence places to stop, at its commas.

    Books of this age run on for half a page without a full stop, and half a page is not a quote.
    A space becomes a new line, so no letter moves.
    """
    out = list(text)
    for start, end in sentences(text):
        while end - start > MAX_SENTENCE:
            comma = text.find("، ", start + MAX_SENTENCE // 2, start + MAX_SENTENCE)
            if comma < 0:
                comma = text.find("، ", start + MAX_SENTENCE)
            if comma < 0 or comma >= end - MAX_SENTENCE // 4:
                break
            out[comma + 1] = "\n"
            start = comma + 2
    return "".join(out)


def read_openiti(source: str, book: Book) -> Book:
    """Fill ``book`` from the text of an OpenITI file."""
    _, found, body = source.partition(_HEADER_END)
    if not found:
        raise ValueError("this is not an OpenITI text: it has no header")
    parts: list[str] = []
    length = 0
    open_paragraph = False  # A page can end in the middle of a sentence.
    entry = False  # An entry of a biographical dictionary is named by its first words.
    chapters: list[tuple[int, int, str]] = []

    def put(text: str, joiner: str) -> None:
        nonlocal length
        if parts:
            parts.append(joiner)
            length += len(joiner)
        parts.append(text)
        length += len(text)

    for line in re.sub(r"\n~~", " ", body).split("\n"):
        heading = _HEADING.match(line)
        if heading:
            marks, title = heading.groups()
            title = _clean(_PAGE.sub("", title)).strip(" :[]")
            entry = marks[0] == "$"
            open_paragraph = False
            if title and not entry:
                chapters.append((length + (2 if parts else 0), len(marks), title))
            continue
        line = line.removeprefix("# ").removeprefix("#").strip()
        if chapters and chapters[-1][2].endswith(" في") and chapters[-1][0] >= length:
            # "The first chapter, on" and its subject stand on two lines.
            start, level, title = chapters[-1]
            chapters[-1] = (start, level, f"{title} {_clean(line)}")
            continue
        for piece in _PAGE_OR_TEXT.split(line):
            page = _PAGE.fullmatch(piece)
            if page:
                volume, number = int(page[1]), int(page[2])
                if number and (not book.pages or book.pages[-1][0] < length):
                    book.pages.append((length, volume, number))
                elif number and book.pages:
                    book.pages[-1] = (length, volume, number)
                continue
            text = _clean(piece)
            if not text or set(text) <= set("=~-* "):
                continue
            fresh = bool(chapters) and chapters[-1][0] >= length
            if entry:
                name = re.split(r"[،.؛:]", text)[0][:70].strip()
                chapters.append((length + (2 if parts else 0), 3, name))
                entry, fresh = False, True
            put(text, "\n\n" if fresh else " " if open_paragraph else "\n")
            open_paragraph = not _CLOSED.search(text) and "…" not in text
    book.text = _breathe("".join(parts))
    book.chapters = chapters
    if not book.pages or book.pages[-1][0] < len(book.text):
        last = book.pages[-1] if book.pages else (0, 1, 0)
        book.pages.append((len(book.text) + 1, last[1], last[2] + 1))
    book.passages = _passages(book)
    return book


def _passages(book: Book) -> list[tuple[int, int]]:
    """Group whole sentences of one chapter, repeating one between neighbours."""
    edges = [c[0] for c in book.chapters] + [len(book.text)]
    out: list[tuple[int, int]] = []
    start = 0
    for edge in edges:
        spans = [(start + a, start + b) for a, b in sentences(book.text[start:edge])]
        i = 0
        while i < len(spans):
            j = i + 1
            while j < len(spans) and spans[j][1] - spans[i][0] <= MAX_PASSAGE:
                j += 1
            out.append((spans[i][0], spans[j - 1][1]))
            if j == len(spans):
                break
            i = max(j - 1, i + 1)
        start = edge
    return out


def save_book(book: Book, path: str | Path) -> None:
    data = json.dumps(asdict(book), ensure_ascii=False, separators=(",", ":")).encode()
    # No time in the header, so the same text always gives the same file.
    Path(path).write_bytes(gzip.compress(data, 9, mtime=0))


def load_book(path: str | Path) -> Book:
    data = json.loads(gzip.decompress(Path(path).read_bytes()))
    for name in ("chapters", "pages", "passages"):
        data[name] = [tuple(x) for x in data[name]]
    return Book(**data)


def read_collection(path: str | Path) -> list[Passage]:
    """Passages from a ``.jsonl`` file, from one book, or from a folder of books."""
    path = Path(path)
    if path.is_dir():
        found = sorted(path.glob("*.json.gz"))
        if not found:
            raise FileNotFoundError(f"there are no books in {path}")
        return [p for one in found for p in load_book(one).to_passages()]
    return load_book(path).to_passages() if path.name.endswith(".json.gz") else read_jsonl(path)
