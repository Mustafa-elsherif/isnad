"""Download the public evaluation data at a pinned commit and verify every file."""

from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

COMMIT = "1229d34aa2b7a0b9a2e4858c9268e68f45d7e3c4"
BASE = f"https://raw.githubusercontent.com/husseinmozannar/SOQAL/{COMMIT}/data"
FILES = {
    "arcd-train.json":
        "6a973fda9f0b066e0547a85a3396e7294fa917e24b6efd7ce430769033a6ce15",
    "arcd-test.json":
        "b4ba4fb4227841bbce71e01b3eaecb33e9f17a08cde1ec91e5bc335da2c75135",
    "Arabic-SQuAD.json":
        "b60a3bf0f71ec884bc286e6c0a1336bdc7e5f89c6a3d63a723e4c5129c373a9a",
}
TARGET = Path(__file__).resolve().parent.parent / "data" / "raw"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    TARGET.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        path = TARGET / name
        if not path.exists():
            partial = path.with_suffix(".part")
            urllib.request.urlretrieve(f"{BASE}/{name}", partial)
            partial.replace(path)
        if digest(path) != expected:
            path.unlink()
            print(f"{name}: checksum mismatch, file removed", file=sys.stderr)
            return 1
        print(f"{name}: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
