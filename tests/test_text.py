from mh.explain import highlight_html
from mh.model import split_sentences
from mh.report import build_report


def test_split_sentences():
    assert split_sentences("I am tired. So tired!\nHelp?") == ["I am tired.", "So tired!", "Help?"]


def test_highlight_escapes_html():
    out = highlight_html("<b>sad</b> day", [("sad", 0.4), ("day", -0.1)])
    assert "<b>sad" not in out and "&lt;b&gt;" in out


def test_report_contains_disclaimer():
    r = build_report("hello", 0.7, 0.5)
    assert "NOT a medical" in r and "70.0%" in r


def test_chunk_text_keeps_every_word():
    from mh.model import PART_WORDS, chunk_text

    text = " ".join(f"Sentence number {i} is about my long day at work." for i in range(200))
    parts = chunk_text(text)
    assert len(parts) > 1
    assert all(len(p.split()) <= PART_WORDS for p in parts)
    assert sum(len(p.split()) for p in parts) == len(text.split())  # nothing is cut off


def test_aggregate_blends_average_and_peak():
    from mh.model import aggregate

    assert aggregate([0.2, 0.2], [50, 50]) == 0.2
    assert abs(aggregate([0.1, 0.9], [90, 10]) - (0.6 * 0.18 + 0.4 * 0.9)) < 1e-9
