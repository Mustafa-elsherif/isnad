import json

from isnad.benchmark import load_benchmark


def article(title, n):
    return {
        "title": title,
        "paragraphs": [
            {
                "context": f"{title} نص {n}",
                "qas": [
                    {
                        "id": f"{title}{n}",
                        "question": "ما هو؟",
                        "answers": [{"text": "نص", "answer_start": 0}],
                    }
                ],
            }
        ],
    }


def test_articles_seen_in_development_never_reach_the_test_set(tmp_path):
    files = {
        "Arabic-SQuAD.json": [article("تدريب", 1)],
        "arcd-train.json": [article("مشترك", 1)],
        "arcd-test.json": [article("مشترك", 2), article("جديد", 1)],
    }
    for name, data in files.items():
        (tmp_path / name).write_text(json.dumps({"data": data}), encoding="utf-8")
    bench = load_benchmark(tmp_path)
    assert [q.id for q in bench.test] == ["جديد1"]
    # The excluded passage still belongs to the search pool.
    assert len(bench.passages) == 4
