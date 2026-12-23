import pytest

from isnad.question import AnswerType, answer_type, type_match


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("متى ولد نجيب محفوظ؟", AnswerType.TIME),
        ("كم عدد سكان مصر؟", AnswerType.NUMBER),
        ("أين تقع البتراء؟", AnswerType.PLACE),
        ("من هو حمزة؟", AnswerType.PERSON),
        ("لماذا سميت بذلك؟", AnswerType.REASON),
        ("ما هي عاصمة مصر؟", AnswerType.OTHER),
        ("ما أول من بنى المدينة؟", AnswerType.OTHER),
    ],
)
def test_answer_type(question, expected):
    assert answer_type(question) is expected


def test_time_needs_a_date_not_any_number():
    assert type_match(AnswerType.TIME, "ولد سنة ١٩١١") == 1.0
    assert type_match(AnswerType.TIME, "عدده 12 فردا") == 0.0
