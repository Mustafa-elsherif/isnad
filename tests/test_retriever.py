import json

import numpy as np
import pytest

from isnad.corpus import Passage
from isnad.reranker import FEATURES, Reranker, pair_features
from isnad.retriever import Retriever

PASSAGES = [
    Passage("cairo", "القاهرة", "القاهرة هي عاصمة جمهورية مصر العربية."),
    Passage("nile", "نهر النيل", "يمر نهر النيل بمصر والسودان ويصب في البحر المتوسط."),
    Passage("riyadh", "الرياض", "الرياض عاصمة المملكة العربية السعودية."),
    Passage("mahfouz", "نجيب محفوظ", "ولد نجيب محفوظ سنة 1911 وحصل على جائزة نوبل سنة 1988."),
]


def groups(n=12, seed=0):
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        x = rng.normal(size=(5, len(FEATURES)))
        x[2, 0] += 5
        out.append((x, 2))
    return out


@pytest.mark.parametrize("mode", ["stem", "char", "hybrid"])
def test_every_lexical_mode_finds_the_passage(mode):
    assert Retriever(PASSAGES).search("أين يصب نهر النيل؟", mode=mode)[0].passage.id == "nile"


def test_no_overlap_gives_no_hits():
    assert Retriever(PASSAGES).search("xyz", mode="stem") == []


def test_reranker_learns_the_useful_feature():
    model = Reranker().fit(groups())
    assert int(np.argmax(np.abs(model.weights))) == 0
    x, right = groups(1, seed=9)[0]
    assert int(np.argmax(model.score(x))) == right


def test_reranker_round_trip(tmp_path):
    model = Reranker().fit(groups())
    model.save(tmp_path / "m.json")
    x = groups(1)[0][0]
    assert np.allclose(Reranker.load(tmp_path / "m.json").score(x), model.score(x))


def test_foreign_or_broken_models_are_refused(tmp_path):
    path = tmp_path / "m.json"
    path.write_text(json.dumps({"features": ["other"]}))
    with pytest.raises(ValueError, match="different feature"):
        Reranker.load(path)
    path.write_text(
        json.dumps({"features": list(FEATURES), "weights": [1], "mean": [0], "scale": [1]})
    )
    with pytest.raises(ValueError, match="malformed"):
        Reranker.load(path)


def test_missing_year_is_flagged():
    flagged = pair_features("ماذا حدث سنة 1950؟", "ت", "حدث ذلك سنة 1960")
    assert flagged[4] == 1.0


def test_rerank_mode_without_a_model_is_an_error():
    with pytest.raises(ValueError, match="trained"):
        Retriever(PASSAGES).search("مصر", mode="rerank")


def test_rerank_mode_returns_ranked_hits():
    hits = Retriever(PASSAGES, Reranker().fit(groups())).search("عاصمة مصر", k=2)
    assert [h.rank for h in hits] == [1, 2]
    assert hits[0].score >= hits[1].score
