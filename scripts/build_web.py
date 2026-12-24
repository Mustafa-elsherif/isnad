"""Make the page's shelf: three books about Egypt from the OpenITI corpus, and the trained models.

The texts are fetched at pinned commits and checked before they are read, so this always writes
the same files. Everything the page needs is then in ``web``.
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

from isnad.books import Book, read_openiti, save_book
from isnad.classical import DEEDS, EMPTY, POINTING
from isnad.engine import CONFIDENT_IN_BOOKS, CONFIDENT_SCORE
from isnad.retriever import CHAPTERS

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
WEB = ROOT / "web"
SHELF = [
    (
        Book("ifada", "الإفادة والاعتبار", "عبد اللطيف البغدادي", 629),
        "0650AH/5bb0f1f2827da43da64a2b8d6b05180bf722fca0/data/0629CabdLatifBaghdadi/"
        "0629CabdLatifBaghdadi.IfadaWaIctibar/"
        "0629CabdLatifBaghdadi.IfadaWaIctibar.Shamela0037031-ara1",
        "964beaa83594a83097dc3eff7f2240c06d43cc1ee998073a8d2513a0d4d4877b",
    ),
    (
        Book("khitat", "المواعظ والاعتبار بذكر الخطط والآثار", "المقريزي", 845),
        "0850AH/c0fc55c9525a8eaf48adac0257c9c465181fa509/data/0845Maqrizi/"
        "0845Maqrizi.Mawaciz/0845Maqrizi.Mawaciz.MAB02082022-ara1.completed",
        "2262b8833a5fe81ebafe0699d025b57f9d48245b650f890d409447cbb727dffa",
    ),
    (
        Book("husn", "حسن المحاضرة في تاريخ مصر والقاهرة", "السيوطي", 911),
        "0925AH/d09b86e88061df914c2ed4e0e5d733d339ce5381/data/0911Suyuti/"
        "0911Suyuti.HusnMuhadara/0911Suyuti.HusnMuhadara.Shamela0003283-ara1.completed",
        "e4c1c68da9edb0054dc459150e94000dd7d3ba852487797587b70ecd8d9fa462",
    ),
]


def fetch(address: str, expected: str) -> str:
    path = RAW / address.rsplit("/", 1)[1]
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(path.name + ".part")
        urllib.request.urlretrieve(f"https://raw.githubusercontent.com/OpenITI/{address}", partial)
        partial.replace(path)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        path.unlink()
        sys.exit(f"{path.name}: this is not the file that was read before, so it was removed")
    return data.decode("utf-8")


def main() -> None:
    (WEB / "books").mkdir(parents=True, exist_ok=True)
    shelf = []
    for book, address, expected in SHELF:
        read_openiti(fetch(address, expected), book)
        path = WEB / "books" / f"{book.id}.json.gz"
        save_book(book, path)
        shelf.append(
            {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "died": book.died,
                "words": len(book.text.split()),
                "pages": len(book.pages),
                "passages": len(book.passages),
                "bytes": path.stat().st_size,
                "source": f"https://github.com/OpenITI/{address.replace('/', '/blob/', 1)}",
            }
        )
        print(f"{book.id}: {shelf[-1]['words']:,} words, {shelf[-1]['passages']:,} passages")

    def trained(prefix: str, confident: float) -> dict:
        folder = ROOT / "src/isnad/models"
        return {
            name: json.loads((folder / f"{prefix}{name}.json").read_text(encoding="utf-8"))
            for name in ("reranker", "reader")
        } | {"confident": confident}

    models = {
        "candidates": 30,
        "chapters": CHAPTERS,
        "modern": trained("", CONFIDENT_SCORE),
        "books": trained("books_", CONFIDENT_IN_BOOKS),
        "words": {
            "deeds": [[d.asked.pattern, d.told.pattern] for d in DEEDS],
            "pointing": sorted(POINTING),
            "empty": sorted(EMPTY),
        },
    }
    for path, data in (("books/shelf.json", shelf), ("engine/models.json", models)):
        text = json.dumps(data, ensure_ascii=False, indent=1)
        (WEB / path).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
