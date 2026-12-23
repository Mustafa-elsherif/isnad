import pytest

from isnad.agent import MAX_PARTS, MAX_STEPS, Agent, split_question


@pytest.mark.parametrize(
    ("question", "parts"),
    [
        ("متى ولد نجيب محفوظ؟", ["متى ولد نجيب محفوظ"]),
        ("متى ولد نجيب محفوظ وأين توفي؟", ["متى ولد نجيب محفوظ", "أين توفي"]),
        ("ما اسم والد طه حسين؟", ["ما اسم والد طه حسين"]),
        ("أين تقع القاهرة؟ أين يصب النيل؟", ["أين تقع القاهرة", "أين يصب النيل"]),
    ],
)
def test_split(question, parts):
    assert split_question(question) == parts


def test_follow_up_keeps_the_subject(engine):
    result = Agent(engine).run("متى ولد نجيب محفوظ وأين توفي؟")
    assert "1911" in result.answers[0].text
    assert result.answers[1].evidence[0].passage.title == "نجيب محفوظ"
    assert "الجيزة" in result.answers[1].text


def test_work_is_bounded(engine):
    result = Agent(engine).run(" ".join(["أين تقع القاهرة؟"] * 25))
    assert len(result.answers) <= MAX_PARTS
    assert len(result.trace) <= MAX_STEPS


def test_steps_are_reported_as_they_happen(engine):
    seen = []
    result = Agent(engine, seen.append).run("أين يصب نهر النيل؟")
    assert seen == result.trace
    assert [s.action for s in seen] == ["plan", "ask"]
