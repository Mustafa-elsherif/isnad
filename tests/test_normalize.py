import pytest

from isnad.normalize import normalize, normalize_with_offsets


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("أحمد إلى آدم", "احمد الي ادم"),
        ("مَدْرَسَةٌ", "مدرسه"),
        ("كتـــاب", "كتاب"),
        ("سنة ١٩٧٣", "سنه 1973"),
        ("ASCII", "ascii"),
        ("", ""),
    ],
)
def test_normalize(raw, expected):
    assert normalize(raw) == expected


def test_offsets_point_at_the_source_character():
    raw = "قالَ أَحْمَد"
    norm, offsets = normalize_with_offsets(raw)
    assert len(norm) == len(offsets)
    assert raw[offsets[norm.index("احمد")]] == "أ"


def test_normalisation_is_idempotent():
    once = normalize("المُؤْمِنونَ في القُرى")
    assert normalize(once) == once


def test_invisible_characters_are_removed():
    assert normalize("مص\u200bر\u202e") == "مصر"
