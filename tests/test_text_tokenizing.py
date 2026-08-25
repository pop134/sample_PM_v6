"""Normalisation shared by indexing and querying."""

from app.core.text import fold, keyword_blob, tokenize


def test_folding_strips_case_and_accents():
    assert fold("Purée") == "puree"


def test_tokenizing_splits_on_punctuation_and_lowercases():
    assert tokenize("Slow-roast TOMATO & basil!") == ["slow", "roast", "tomato", "basil"]


def test_stop_words_are_dropped():
    assert tokenize("a pie of the day") == ["pie", "day"]


def test_empty_text_yields_no_tokens():
    assert tokenize(None) == []
    assert tokenize("   ") == []


def test_blob_deduplicates_and_pads_for_whole_word_matching():
    blob = keyword_blob("Tomato soup", "tomato bread")

    assert blob == " tomato soup bread "
    # The padding is what lets a query anchor on whole words.
    assert " tomato " in blob
    assert " toma " not in blob


def test_blob_of_nothing_is_still_padded():
    assert keyword_blob(None, "") == " "
