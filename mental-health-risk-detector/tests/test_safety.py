from mh.safety import detect_crisis_language


def test_detects_common_phrases():
    assert detect_crisis_language("Sometimes I want to die.")
    assert detect_crisis_language("I don't want to wake up anymore")
    assert detect_crisis_language("thinking about suicide")
    assert detect_crisis_language("everyone would be better off without me")


def test_ignores_ordinary_text():
    assert detect_crisis_language("I'm dying to see that movie") == []
    assert detect_crisis_language("Had a lovely day at the beach") == []
    assert detect_crisis_language("") == []
