"""تطبيع العربي، الكلمات المفتاحية، والتشابه."""
from discovery.normalize import (contains_phrase, key_of, normalize, similarity,
                                 token_set, tokens)


def test_diacritics_and_tatweel_removed():
    assert normalize("الــشَـيْك") == "الشيك"


def test_alef_ya_ta_marbuta_unified():
    assert normalize("إيجار") == normalize("ايجار") == normalize("أيجار")
    assert normalize("مستشفى") == normalize("مستشفي")
    assert normalize("نفقة") == normalize("نفقه")


def test_digits_normalized():
    assert normalize("المادة ٩٥") == "الماده 95"


def test_punctuation_and_spaces_collapsed():
    assert normalize("الشيك؟!  بدون   رصيد") == "الشيك بدون رصيد"


def test_tokens_drop_stopwords_and_prefixes():
    toks = tokens("إيه عقوبة الشيك بدون رصيد في القانون المصري")
    assert "عقوبه" in toks
    assert "شيك" in toks
    assert "في" not in toks
    assert "ايه" not in toks


def test_similar_titles_group():
    assert similarity("عقوبة الشيك بدون رصيد", "الشيك بدون رصيد عقوبتها") >= 0.7
    assert similarity("عقوبة الشيك بدون رصيد", "حضانة الأولاد") < 0.3


def test_key_is_order_independent():
    assert key_of("الشيك بدون رصيد") == key_of("رصيد بدون الشيك")


def test_contains_phrase_is_whole_word():
    assert contains_phrase("قضية رقم 1234 لسنة 2026", "قضية رقم")
    assert not contains_phrase("الزوجية مشكلة", "زوجي")
