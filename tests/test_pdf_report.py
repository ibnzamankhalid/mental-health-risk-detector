import pytest

pytest.importorskip("reportlab")

from mh.pdf_report import build_pdf_report  # noqa: E402


def test_pdf_report_full():
    text = "I can't sleep before my exams. Everything feels like too much."
    pdf = build_pdf_report(
        text, 0.82, 0.5,
        weights=[("sleep", 0.12), ("can't", 0.08), ("exams", 0.05), ("feels", -0.02)],
        sentences=[("I can't sleep before my exams.", 0.7), ("Everything feels like too much.", 0.86)],
        crisis=[], country="Bangladesh", metrics={"accuracy": 0.78, "f1": 0.8, "roc_auc": 0.88},
    )
    assert pdf.startswith(b"%PDF") and len(pdf) > 5000


def test_pdf_report_minimal_and_crisis():
    pdf = build_pdf_report("I want to end my life.", 0.95, 0.5, crisis=["end my life"], country="United States")
    assert pdf.startswith(b"%PDF")


def test_pdf_report_long_text():
    text = "I keep thinking about my exams. " * 2000
    sents = [("I keep thinking about my exams.", 0.6)] * 2000
    pdf = build_pdf_report(text, 0.7, 0.5, sentences=sents, excerpt="I keep thinking about my exams.")
    assert pdf.startswith(b"%PDF")
