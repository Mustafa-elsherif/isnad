"""Command line: ``isnad ask``, ``isnad index``, ``isnad serve`` and ``isnad mcp``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .agent import Agent
from .chunk import chunk
from .corpus import write_jsonl
from .engine import Engine
from .guard import InvalidQuestion
from .llm import ChatClient


def _index(args: argparse.Namespace) -> int:
    folder = Path(args.folder).resolve()
    passages = {}
    for path in sorted(p for pattern in ("*.txt", "*.md") for p in folder.rglob(pattern)):
        # A link inside the folder must not pull in files from outside it.
        if not path.resolve().is_relative_to(folder):
            continue
        for p in chunk(path.stem, path.read_text(encoding="utf-8", errors="replace")):
            passages[p.id] = p
    if not passages:
        print("no .txt or .md text was found", file=sys.stderr)
        return 1
    write_jsonl(list(passages.values()), args.out)
    print(f"{len(passages)} passages written to {args.out}")
    return 0


def _ask(args: argparse.Namespace) -> int:
    engine = Engine.open(args.collection, ChatClient.from_env())
    try:
        result = Agent(engine).run(args.question)
    except InvalidQuestion as exc:
        print(exc, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        return 0
    for answer in result.answers:
        print(answer.text or "لا توجد إجابة في هذه المجموعة.")
        for n, e in enumerate(answer.evidence, 1):
            volume, _, page = e.passage.page_at(e.start).partition(":")
            place = f"ج {volume}، ص {page}" if page else f"{e.start}-{e.end}"
            book = f"{e.passage.book}، " if e.passage.book else ""
            print(f"  [{n}] {book}{e.passage.title} ({place})")
    return 0


def _serve(args: argparse.Namespace) -> int:
    import uvicorn

    from .api import create_app, key_for

    key = key_for(args.host)
    app = create_app(Engine.open(args.collection, ChatClient.from_env()), key)
    uvicorn.run(app, host=args.host, port=args.port, server_header=False)
    return 0


def _mcp(args: argparse.Namespace) -> int:
    from .mcp_server import build_server

    build_server(Engine.open(args.collection)).run("stdio")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="isnad", description=__doc__)
    commands = parser.add_subparsers(required=True)

    index = commands.add_parser("index", help="turn a folder of text into a collection")
    index.add_argument("folder")
    index.add_argument("--out", default="collection.jsonl")
    index.set_defaults(run=_index)

    ask = commands.add_parser("ask", help="answer one question")
    ask.add_argument("collection", help="a .jsonl file, a book, or a folder of books")
    ask.add_argument("question")
    ask.add_argument("--json", action="store_true")
    ask.set_defaults(run=_ask)

    serve = commands.add_parser("serve", help="start the web page and API")
    serve.add_argument("collection")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.set_defaults(run=_serve)

    mcp = commands.add_parser("mcp", help="start the MCP server on standard input/output")
    mcp.add_argument("collection")
    mcp.set_defaults(run=_mcp)

    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
