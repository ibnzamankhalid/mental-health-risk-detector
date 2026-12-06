from mh import checkin


def test_questions_use_the_users_own_words():
    post = "I have three exams next week and my parents expect top grades. I feel like I'm drowning."
    qs = checkin.build_questions(post, 0.9, [("I have three exams next week and my parents expect top grades.", 0.7),
                                             ("I feel like I'm drowning.", 0.95)])
    assert len(qs) == checkin.MAX_QUESTIONS
    assert "drowning" in qs[0]["text"]                      # quotes their strongest sentence
    assert any("exams" in q["text"] for q in qs)            # refers to their topic
    assert any(q["options"] for q in qs) and any(not q["options"] for q in qs)  # tap + open questions
    assert len({q["id"] for q in qs}) == len(qs)


def test_calm_post_gets_lighter_questions():
    qs = checkin.build_questions("Had a lovely walk with my sister and we cooked dinner together.", 0.05)
    assert all(q["id"] not in {"duration", "intensity"} for q in qs)


def test_scoring_and_combination():
    q = {"id": "x", "dim": "control", "options": [("Most of it", 0.15), ("None at all", 0.95)]}
    assert checkin.score_answer(q, "None at all")["score"] == 0.95
    typed = checkin.score_answer({"id": "o", "dim": "words", "options": []}, "I can't stop worrying at night", 0.8)
    assert typed["score"] == 0.8
    res = checkin.combine(0.5, [checkin.score_answer(q, "None at all"), typed])
    assert abs(res["overall"] - (0.35 * 0.5 + 0.65 * 0.875)) < 1e-9
    assert res["level"] == "High" and res["insights"]


def test_crisis_answer_raises_level():
    q = {"id": "o", "dim": "words", "options": []}
    a = checkin.score_answer(q, "honestly I want to end my life", 0.6)
    assert a["crisis"] and a["score"] >= 0.95
    res = checkin.combine(0.2, [a])
    assert res["crisis"] and res["overall"] >= 0.95
