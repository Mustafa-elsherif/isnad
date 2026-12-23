import math

import numpy as np
import pytest

from isnad.bm25 import BM25
from isnad.tokenize import terms

DOCS = ["القاهرة عاصمة مصر", "الرياض عاصمة السعودية", "النيل نهر في مصر"]


def test_matches_the_textbook_formula():
    index = BM25(str.split, k1=1.2, b=0.75).fit(["a b", "a a c"])
    idf = math.log1p((2 - 1 + 0.5) / (1 + 0.5))
    norm = 1.2 * (1 - 0.75 + 0.75 * 2 / 2.5)
    assert index.scores("b") == pytest.approx([idf * 2.2 / (1 + norm), 0.0])


def test_best_match_comes_first():
    index = BM25(terms).fit(DOCS)
    assert int(np.argmax(index.scores("ما هي عاصمة السعودية؟"))) == 1


def test_unknown_terms_score_zero():
    assert not BM25(terms).fit(DOCS).scores("طوكيو").any()


def test_empty_corpus_is_rejected():
    with pytest.raises(ValueError, match="empty"):
        BM25(terms).fit([])
