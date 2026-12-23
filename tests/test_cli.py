import json

import pytest

from isnad.cli import main


@pytest.fixture
def folder(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "طه حسين.txt").write_text("طه حسين أديب مصري. ولد سنة 1889 في المنيا.", "utf-8")
    (docs / "النيل.md").write_text("يصب نهر النيل في البحر المتوسط.", "utf-8")
    return docs


def test_index_then_ask(folder, tmp_path, capsys):
    out = str(tmp_path / "c.jsonl")
    assert main(["index", str(folder), "--out", out]) == 0
    capsys.readouterr()
    assert main(["ask", out, "متى ولد طه حسين؟", "--json"]) == 0
    assert "1889" in json.loads(capsys.readouterr().out)["answers"][0]["sources"][0]["quote"]


def test_links_cannot_escape_the_folder(folder, tmp_path):
    (tmp_path / "secret.txt").write_text("كلمة سرية خاصة.", "utf-8")
    (folder / "link.txt").symlink_to(tmp_path / "secret.txt")
    out = tmp_path / "c.jsonl"
    main(["index", str(folder), "--out", str(out)])
    assert "سرية" not in out.read_text("utf-8")


def test_empty_folder_fails(tmp_path):
    assert main(["index", str(tmp_path), "--out", str(tmp_path / "c")]) == 1
