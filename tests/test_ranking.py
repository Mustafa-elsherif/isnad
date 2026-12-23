import numpy as np
import pytest

from isnad.dense import LatentIndex
from isnad.fusion import reciprocal_rank_fusion, top_k


def test_top_k_breaks_ties_by_position():
    assert top_k(np.array([1.0, 3.0, 3.0, 2.0]), 3).tolist() == [1, 2, 3]


def test_top_k_never_returns_unmatched_items():
    assert top_k(np.array([0.0, 2.0, 0.0]), 3).tolist() == [1]
    assert top_k(np.array([1.0]), 0).size == 0


def test_agreement_beats_a_single_first_place():
    fused = reciprocal_rank_fusion([np.array([0, 1]), np.array([2, 1])], 3)
    assert int(np.argmax(fused)) == 1


def test_fusion_needs_matching_weights():
    with pytest.raises(ValueError, match="weight"):
        reciprocal_rank_fusion([np.array([0])], 1, weights=[1.0, 2.0])


def test_latent_index_prefers_the_related_passage():
    docs = ["سيارة محرك وقود", "محرك سيارة سريع", "طبيب مستشفى دواء", "دواء طبيب مريض"]
    scores = LatentIndex(dimensions=2).fit(docs).scores("مريض مستشفى")
    assert int(np.argmax(scores)) in {2, 3}


def test_latent_index_needs_enough_text():
    with pytest.raises(ValueError, match="small"):
        LatentIndex().fit(["كلمة"])
