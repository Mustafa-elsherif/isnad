import gzip

import pytest

from isnad.books import Book, load_book, read_collection, read_openiti, save_book
from isnad.corpus import Passage, write_jsonl

FILE = """######OpenITI#
#META# 010.AuthorNAME	:: مؤلف
#META#Header#End#

# PageV00P000
### | الباب الأول في
# القاهرة
# هذه المدينة بناها جوهر (1). وكان ms0001 اسمها المنصورية، ثم سماها المعز
~~القاهرة، فبقيت
# PageV01P005
# على ذلك إلى اليوم.
### || ذكر باب زويلة: «2»
# هذا الباب منسوب إلى قبيلة*. قالوا
# ولو نظروا بين الجوانح %~% رأوا سطرا
# {اهبطوا مصرا} PageV01P006
### $ 1- 
# إبراهيم بن أبي يحيى، ولي مصر.
"""


@pytest.fixture
def book():
    return read_openiti(FILE, Book("b", "كتاب", "مؤلف", 845))


def test_marks_of_the_file_do_not_reach_the_text(book):
    for mark in ("#", "~", "ms0001", "Page", "(1)", "«2»", "*", "{"):
        assert mark not in book.text
    assert "﴿اهبطوا مصرا﴾" in book.text
    assert "الجوانح … رأوا" in book.text


def test_a_sentence_that_a_page_cuts_is_whole_again_and_knows_both_pages(book):
    assert "فبقيت على ذلك إلى اليوم." in book.text
    assert book.page_at(book.text.index("فبقيت")) == (1, 5)
    assert book.page_at(book.text.index("على ذلك")) == (1, 6)


def test_headings_are_joined_cleaned_and_kept_out_of_the_text(book):
    titles = [title for _, _, title in book.chapters]
    assert titles == ["الباب الأول في القاهرة", "ذكر باب زويلة", "إبراهيم بن أبي يحيى"]
    assert "الباب الأول" not in book.text
    assert book.chapter_at(book.text.index("منسوب")) == "ذكر باب زويلة"


def test_passages_stay_in_their_chapter_and_carry_the_page_they_begin_on(book):
    passages = book.to_passages()
    assert [(p.title, p.nth) for p in passages] == [
        ("الباب الأول في القاهرة", 0),
        ("ذكر باب زويلة", 0),
        ("إبراهيم بن أبي يحيى", 0),
    ]
    first = passages[0]
    assert first.book == "مؤلف، كتاب"
    assert first.page_at(0) == "1:5"
    assert first.page_at(first.text.index("على ذلك")) == "1:6"
    assert passages[2].page_at(0) == "1:7"


def test_a_long_sentence_breaks_at_a_comma_and_no_letter_moves():
    long = "، ".join(["وكان في هذا الموضع بستان يعرف به"] * 20) + "."
    book = read_openiti(f"#META#Header#End#\n### | باب\n# {long}\n", Book("b", "ك", "م", 1))
    assert book.text.replace("\n", " ") == long
    assert "،\n" in book.text


def test_a_file_without_a_header_is_refused():
    with pytest.raises(ValueError, match="header"):
        read_openiti("### | باب\n# نص\n", Book("b", "ك", "م", 1))


def test_a_book_packs_to_the_same_bytes_every_time(book, tmp_path):
    save_book(book, tmp_path / "a.json.gz")
    save_book(book, tmp_path / "b.json.gz")
    assert (tmp_path / "a.json.gz").read_bytes() == (tmp_path / "b.json.gz").read_bytes()
    assert load_book(tmp_path / "a.json.gz") == book
    assert b"\xd9" in gzip.decompress((tmp_path / "a.json.gz").read_bytes())  # Not escaped.


def test_a_collection_is_a_folder_a_book_or_lines(book, tmp_path):
    (tmp_path / "shelf").mkdir()
    save_book(book, tmp_path / "shelf" / "b.json.gz")
    write_jsonl([Passage("p", "t", "x")], tmp_path / "lines.jsonl")
    assert len(read_collection(tmp_path / "shelf")) == 3
    assert len(read_collection(tmp_path / "shelf" / "b.json.gz")) == 3
    assert read_collection(tmp_path / "lines.jsonl") == [Passage("p", "t", "x")]
    written = (tmp_path / "lines.jsonl").read_text("utf-8")
    assert written == '{"id": "p", "title": "t", "text": "x"}\n'
    write_jsonl(book.to_passages(), tmp_path / "book.jsonl")
    assert read_collection(tmp_path / "book.jsonl") == book.to_passages()
    (tmp_path / "bare").mkdir()
    with pytest.raises(FileNotFoundError):
        read_collection(tmp_path / "bare")
