import json

import pytest

from isnad.chunk import chunk, sentences
from isnad.corpus import load_squad, passage_id, read_jsonl, write_jsonl


@pytest.fixture
def squad_file(tmp_path):
    qa = {"id": 1, "question": "أين تقع؟", "answers": [{"text": "مصر", "answer_start": 0}]}
    blank = {"id": 2, "question": "؟", "answers": []}
    data = {
        "data": [
            {
                "title": "ت",
                "paragraphs": [
                    {"context": "تقع في مصر.", "qas": [qa]},
                    {"context": "تقع في مصر.", "qas": [blank]},
                ],
            }
        ]
    }
    path = tmp_path / "d.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_repeated_passages_are_merged(squad_file):
    passages, questions = load_squad(squad_file)
    assert len(passages) == 1
    assert [q.passage_id for q in questions] == [passage_id("تقع في مصر.")]


def test_jsonl_round_trip(squad_file, tmp_path):
    passages, _ = load_squad(squad_file)
    write_jsonl(passages, tmp_path / "p.jsonl")
    assert read_jsonl(tmp_path / "p.jsonl") == passages


def test_sentence_spans_are_exact():
    text = "الأولى. الثانية؟ الثالثة"
    assert [text[a:b] for a, b in sentences(text)] == ["الأولى.", "الثانية؟", "الثالثة"]


def test_chunks_overlap_and_terminate():
    text = " ".join(f"جملة رقم {i}." for i in range(20))
    parts = chunk("ع", text, max_chars=60)
    assert len(parts) > 2
    assert parts[0].text.split(". ")[-1].rstrip(".") in parts[1].text


def test_sentence_longer_than_the_limit_is_kept_whole():
    assert len(chunk("ع", "كلمة " * 100, max_chars=20)) == 1


def test_bad_limits_are_rejected():
    with pytest.raises(ValueError, match="positive"):
        chunk("ع", "نص", max_chars=0)
