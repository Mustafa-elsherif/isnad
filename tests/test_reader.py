import numpy as np

from isnad.corpus import Passage
from isnad.reader import SENTENCE_FEATURES, SentenceReader
from isnad.retriever import Hit

PASSAGE = Passage("m", "نجيب محفوظ", "روائي مصري كبير. وُلد نجيب محفوظ سنة ١٩١١. كتب الثلاثية.")


def reader():
    model = SentenceReader()
    model.weights = np.array([2.0, 0, 1, 1, 0, 0, 0, 0.5])
    return model


def test_picks_the_answering_sentence():
    best = reader().read("متى ولد نجيب محفوظ؟", [Hit(PASSAGE, 1.0, 1)])[0]
    assert "١٩١١" in best.text


def test_quotes_are_verbatim():
    for item in reader().read("متى ولد نجيب محفوظ؟", [Hit(PASSAGE, 1.0, 1)]):
        assert PASSAGE.text[item.start : item.end] == item.text


def test_feature_rows_match_the_feature_list():
    spans, rows = SentenceReader.candidates("من كتب الثلاثية؟", PASSAGE)
    assert rows.shape == (len(spans), len(SENTENCE_FEATURES))


def test_no_hits_no_evidence():
    assert reader().read("سؤال", []) == []
