import pytest

from isnad.metrics import bootstrap_interval, contains_answer, reciprocal_rank, token_f1


def test_reciprocal_rank_respects_the_cutoff():
    assert reciprocal_rank(["a", "b"], "b") == 0.5
    assert reciprocal_rank(["a", "b"], "b", k=1) == 0.0


def test_token_f1():
    assert token_f1("مدينة القاهرة", "القاهرة") == pytest.approx(2 / 3)
    assert token_f1("", "القاهرة") == 0.0


def test_answer_must_match_whole_words():
    assert contains_answer("ولد في مصر عام 1911", ["مِصر"])
    assert not contains_answer("المصريون", ["مصر"])


def test_interval_contains_the_mean_and_widens_with_clustering():
    values = [1.0, 0.0] * 50
    low, high = bootstrap_interval(values, [str(i) for i in range(100)])
    assert low < 0.5 < high
    clustered = bootstrap_interval([1.0] * 50 + [0.0] * 50, [str(i // 10) for i in range(100)])
    assert clustered[1] - clustered[0] > high - low
