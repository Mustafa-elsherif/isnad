"""Generate the static evidence explorer from the packaged Python engine."""

import json
from pathlib import Path

from isnad.engine import Engine

root = Path(__file__).resolve().parents[1]
collection = root / "examples/collection.jsonl"
engine = Engine.from_jsonl(collection)
questions = [
    "متى تسقى النباتات؟",
    "لماذا يجب إصلاح الصنبور؟",
    "متى تكون كلمة المرور قوية؟",
    "ما هو التحقق بخطوتين؟",
    "كم مرة نختبر كاشف الدخان؟",
]
passages = [json.loads(line) for line in collection.read_text().splitlines()]
runs = [engine.ask(question).to_dict() for question in questions]
for run in runs:
    for source in run["sources"]:
        text = next(p["text"] for p in passages if p["id"] == source["passage_id"])
        if text[source["start"] : source["end"]] != source["quote"]:
            raise ValueError("Quote does not match source")
(root / "web/demo.json").write_text(
    json.dumps(dict(passages=passages, runs=runs), ensure_ascii=False, indent=2) + "\n"
)
