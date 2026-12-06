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
