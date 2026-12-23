from isnad.tokenize import char_ngrams, spans, stem, terms, words


def test_related_forms_share_a_stem():
    assert stem("المهندسون") == stem("مهندسين") == "مهندس"


def test_short_words_survive_stemming():
    assert stem("ال") == "ال"
    assert stem("يد") == "يد"


def test_question_words_are_not_search_terms():
    assert terms("متى ولد نجيب محفوظ؟") == ["ولد", "نجيب", "محفوظ"]


def test_words_drop_punctuation():
    assert words("القاهرة، مصر!") == ["القاهره", "مصر"]


def test_spans_recover_the_original_surface_form():
    text = "عاصمةُ مِصْرَ القاهرةُ."
    assert [text[a:b] for _, a, b in spans(text)][2].startswith("القاهرة")


def test_char_ngrams_mark_word_edges():
    assert "_مص" in char_ngrams("مصر")
