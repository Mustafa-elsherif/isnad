"""What a ranker needs to know about an old book that it does not need for an encyclopedia.

A chapter of these books is named after its subject and then hardly names it again: under the
heading "al-Azhar mosque" the text says "this mosque, which Jawhar founded". And a question asks who
*built*, while the book says *founded*, *raised* or *marked out*. So besides the words themselves,
these features look at whether the heading is what is asked about, how near the passage is to the
start of its chapter, and whether it tells of the deed that the question asks about.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .normalize import normalize
from .tokenize import stem, terms, words

BOOK_FEATURES = ("heading", "opening", "deed", "coverage_with_title")
BOOK_SENTENCE_FEATURES = ("deed", "points_back", "coverage_with_title")


@dataclass(frozen=True, slots=True)
class Deed:
    asked: re.Pattern[str]
    told: re.Pattern[str]


def _any(forms: str, before: str = "") -> re.Pattern[str]:
    return re.compile(f"^{before}(?:{'|'.join(forms.split())})$")


# The words a question uses for a deed, and those the books use to tell of it.
DEEDS = (
    Deed(  # building
        _any("بني بنت بنيت انشا انشات انشي انشيت اسس اسست عمر شيد اختط جدد حفر اقام", "(?:ال)?"),
        _any(
            "بني بناه بناها بناوه بناوها بنايه بنايها بنيت ابتني ابتناه انشا انشاه انشاها "
            "انشاوه انشات انشاته انشي انشيت اسس اسسه اسست عمره عمرها عمرت عمارته عمارتها "
            "شيد شيده اختط اختطه اختطها احدث احدثه استجد استجده ابتدا جدد جدده جددها "
            "حفر حفره حفرها اقام اقامه اقامها",
            "[وف]?",
        ),
    ),
    Deed(  # naming
        _any("سمي سميت سمو يسمي تسمي تسميه ينسب تنسب نسب"),
        _any(
            "سمي سميت سماه سماها سموه سموها عرف عرفت يعرف تعرف قيل يقال تسميه "
            "نسب نسبت نسبه ينسب تنسب",
            "[وف]?",
        ),
    ),
    Deed(  # dying and burying
        _any("دفن دفنت قبر توفي توفيت مات ماتت"),
        _any("دفن دفنت دفنه دفنها قبر قبره قبرها مدفون توفي توفيت مات ماتت وفاته", "[وف]?"),
    ),
    Deed(  # being born
        _any("ولد ولدت"),
        _any("ولد ولدت مولده مولدها", "[وف]?"),
    ),
    Deed(  # burning
        _any("احرق احرقها حرق حريق احترق احترقت"),
        _any("احرق احرقه احرقها حريق احترق احترقت النار بالنار اضرم احراقها", "[وف]?"),
    ),
    Deed(  # standing somewhere
        _any("اين موضع مكان"),
        _any(
            "بجوار بخط خارج داخل فيما تجاه بظاهر بالقرب قريب براس بحاره موضعه موضعها مجاور يجاور",
            "[وف]?",
        ),
    ),
    Deed(  # measuring
        _any("كم طول ارتفاع عرض مساحه عدد"),
        _any(
            "طوله طولها ذراع ذراعا اذرع ارتفاعه ارتفاعها عرضه مساحته الف الاف دينار دينارا "
            "درهم يوما ميلا عدد عدتها عدته مايه",
            "[وف]?",
        ),
    ),
)
POINTING = frozenset("هذا هذه وهذا وهذه المذكور المذكوره وهو وهي".split())
# Words that open a heading and say nothing of its subject.
EMPTY = frozenset(stem(normalize(w)) for w in "ذكر واما خبر فصل الباب الفصل ما كان".split())


def deed_of(question: str) -> Deed | None:
    asked = words(question)
    return next((d for d in DEEDS if any(d.asked.match(w) for w in asked)), None)


def subject_of(question: str, deed: Deed | None) -> set[str]:
    """What is asked about, without the word for what was done to it."""
    left = [w for w in terms(question, stemming=False) if not (deed and deed.asked.match(w))]
    return {stem(w) for w in left}


def heading_match(subject: set[str], title: str) -> float:
    """1.0 when the heading and the question are about the same thing and nothing else."""
    heading = {stem(w) for w in terms(title, stemming=False)} - EMPTY
    shared = len(heading & subject)
    return 2 * shared / (len(heading) + len(subject)) if shared else 0.0


def tells_of(deed: Deed | None, tokens: list[str]) -> float:
    return float(deed is not None and any(deed.told.match(w) for w in tokens))


def covered(query: set[str], title: str, text: str) -> float:
    return len(query & set(terms(f"{title} {text}"))) / len(query) if query else 0.0


def passage_facts(question: str, title: str, text: str, nth: int) -> list[float]:
    """``nth`` counts the passages of a chapter from nought."""
    deed = deed_of(question)
    match = heading_match(subject_of(question, deed), title)
    return [
        match,
        match / (1 + nth),
        tells_of(deed, words(text)),
        covered(set(terms(question)), title, text),
    ]


def sentence_facts(question: str, title: str, sentence: str) -> list[float]:
    deed = deed_of(question)
    tokens = words(sentence)
    pointing = float(not POINTING.isdisjoint(tokens[:6]))
    return [
        tells_of(deed, tokens),
        pointing * heading_match(subject_of(question, deed), title),
        covered(set(terms(question)), title, sentence),
    ]
