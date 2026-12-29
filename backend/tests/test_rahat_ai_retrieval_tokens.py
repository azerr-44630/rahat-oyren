from app.services.rahat_ai.retrieval import _tokens


def test_azerbaijani_dotted_capital_i_is_one_token():
    assert _tokens("İki", language="az") == ["iki"]


def test_azerbaijani_dotless_capital_i_maps_to_dotless_lowercase():
    assert _tokens("Işıq", language="az") == ["ışıq"]


def test_non_azerbaijani_capital_i_keeps_default_casefold_behavior():
    assert _tokens("Internet", language="en") == ["internet"]


def test_azerbaijani_inflected_word_matches_its_base_form():
    inflected = _tokens("vurmanı", language="az")
    base = _tokens("vurma", language="az")
    assert "vurma" in inflected
    assert "vurma" in base


def test_azerbaijani_plural_inflection_matches_base_form():
    inflected = _tokens("kəsrləri", language="az")
    assert "kəsr" in inflected


def test_azerbaijani_plural_genitive_matches_base_form():
    inflected = _tokens("kitabların", language="az")
    assert "kitab" in inflected


def test_azerbaijani_ablative_inflection_matches_base_form():
    inflected = _tokens("riyaziyyatdan", language="az")
    assert "riyaziyyat" in inflected
