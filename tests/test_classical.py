import pytest

from isnad.chunk import sentences
from isnad.classical import deed_of, heading_match, passage_facts, sentence_facts, subject_of
from isnad.corpus import Passage
from isnad.question import AnswerType, type_match
from isnad.tokenize import terms

FOUNDED = "هذا الجامع أول مسجد أسس بالقاهرة، والذي أنشأه القائد جوهر."
SERMON = "وانقطعت الخطبة من الجامع الأزهر في أيام صلاح الدين بن أيوب."


@pytest.mark.parametrize(
    ("asked", "told"),
    [
        ("من بنى الجامع الأزهر؟", "أنشأه"),
        ("من بنى الجامع الأزهر؟", "وأسسه"),
        ("لماذا سميت الفسطاط؟", "عرفت"),
        ("أين دفنت السيدة نفيسة؟", "قبرها"),
        ("كم طول الهرم؟", "ذراعا"),
    ],
)
def test_a_deed_is_told_in_other_words_than_it_is_asked_in(asked, told):
    deed = deed_of(asked)
    assert deed is not None
    assert deed.told.match(terms(told, stemming=False)[0])


def test_what_a_question_is_about_leaves_the_deed_out():
    question = "من بنى الجامع الأزهر؟"
    assert subject_of(question, deed_of(question)) == set(terms("الجامع الأزهر"))


def test_a_heading_fits_whole_in_part_or_not_at_all():
    subject = set(terms("الجامع الأزهر"))
    assert heading_match(subject, "ذكر الجامع الأزهر") == 1.0
    assert 0 < heading_match(subject, "منظرة الجامع الأزهر") < 1
    assert heading_match(subject, "باب زويلة") == 0.0


def test_the_opening_of_the_right_chapter_has_the_better_facts():
    question = "من بنى الجامع الأزهر؟"
    opening = passage_facts(question, "الجامع الأزهر", FOUNDED, 0)
    later = passage_facts(question, "جامع الحاكم", SERMON, 3)
    assert all(a >= b for a, b in zip(opening, later, strict=True))
    assert opening != later
    told, points_back, _ = sentence_facts(question, "الجامع الأزهر", FOUNDED)
    assert (told, points_back) == (1.0, 1.0)


def test_son_of_is_not_mistaken_for_built():
    assert "بن" not in terms("صلاح الدين بن أيوب")
    assert terms("من بنى الجامع؟")[0] not in terms(SERMON)


def test_old_books_write_their_dates_and_numbers_in_words():
    assert type_match(AnswerType.TIME, "وذلك في سنة ست وخمسين وثلثمائة") == 1.0
    assert type_match(AnswerType.TIME, "في سلخ ربيع الآخر") == 1.0
    assert type_match(AnswerType.NUMBER, "وطوله مائة ألف ذراع") == 1.0
    assert type_match(AnswerType.PERSON, "أنشأه أحمد بن طولون") == 1.0


def test_a_new_line_ends_a_sentence():
    text = "وفارق، وياح،\nوكان مصر أكبرهم"
    assert [text[a:b] for a, b in sentences(text)] == ["وفارق، وياح،", "وكان مصر أكبرهم"]


def test_a_page_is_named_only_where_there_is_one():
    p = Passage("p", "t", "أ ب ج", "كتاب", ((0, 2, 95), (4, 2, 96)))
    assert (p.page_at(0), p.page_at(4)) == ("2:95", "2:96")
    assert Passage("p", "t", "x").page_at(0) == ""
