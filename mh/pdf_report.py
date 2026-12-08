"""Professional PDF analysis report (navy & champagne-gold theme) built with ReportLab.

build_pdf_report(...) returns the PDF as bytes, ready for st.download_button.
Everything is generated in memory; nothing is written to disk on the server.
"""

from __future__ import annotations

import html
import io
import math
import re
import uuid
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from . import coach
from .safety import FIND_A_HELPLINE, RESOURCES

MAX_TEXT_CHARS = 3000  # longer texts show an excerpt in the PDF
MAX_SENTENCES = 40     # longest sentence table in the PDF
FONT_DIR = Path(__file__).resolve().parents[1] / "assets" / "fonts"

NAVY = colors.HexColor("#10142a")
NAVY_2 = colors.HexColor("#1b2140")
GOLD = colors.HexColor("#c9a24e")
GOLD_LIGHT = colors.HexColor("#f3e2b3")
IVORY = colors.HexColor("#fbf8f1")
INK = colors.HexColor("#1d2233")
MUTED = colors.HexColor("#6b7186")
LINE = colors.HexColor("#e6e0cf")
ROSE = colors.HexColor("#d9536a")
ROSE_BG = colors.HexColor("#fde9ec")
TEAL = colors.HexColor("#1f9e8f")
TEAL_BG = colors.HexColor("#e3f6f3")
BLUE = colors.HexColor("#2f6fd0")

_FONTS_READY = False


def _fonts():
    global _FONTS_READY
    if _FONTS_READY:
        return
    pdfmetrics.registerFont(TTFont("MS-Sans", str(FONT_DIR / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("MS-Sans-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFont(TTFont("MS-Serif", str(FONT_DIR / "DejaVuSerif.ttf")))
    pdfmetrics.registerFont(TTFont("MS-Serif-Bold", str(FONT_DIR / "DejaVuSerif-Bold.ttf")))
    pdfmetrics.registerFontFamily("MS-Sans", normal="MS-Sans", bold="MS-Sans-Bold", italic="MS-Sans",
                                  boldItalic="MS-Sans-Bold")
    _FONTS_READY = True


def _styles() -> dict:
    return {
        "h": ParagraphStyle("h", fontName="MS-Serif-Bold", fontSize=13.5, leading=18, textColor=NAVY,
                            spaceBefore=10, spaceAfter=6),
        "p": ParagraphStyle("p", fontName="MS-Sans", fontSize=9.3, leading=14, textColor=INK),
        "small": ParagraphStyle("small", fontName="MS-Sans", fontSize=7.8, leading=11, textColor=MUTED),
        "label": ParagraphStyle("label", fontName="MS-Sans-Bold", fontSize=7, leading=9, textColor=MUTED),
        "value": ParagraphStyle("value", fontName="MS-Sans-Bold", fontSize=12.5, leading=15, textColor=NAVY),
        "text": ParagraphStyle("text", fontName="MS-Sans", fontSize=10, leading=17, textColor=INK),
        "cell": ParagraphStyle("cell", fontName="MS-Sans", fontSize=8.6, leading=12, textColor=INK),
        "cellb": ParagraphStyle("cellb", fontName="MS-Sans-Bold", fontSize=8.6, leading=12, textColor=INK),
        "center": ParagraphStyle("center", fontName="MS-Sans", fontSize=8, leading=11, textColor=MUTED,
                                 alignment=TA_CENTER),
        "verdict": ParagraphStyle("verdict", fontName="MS-Serif-Bold", fontSize=15, leading=19, textColor=NAVY,
                                  alignment=TA_LEFT),
    }


# --------------------------------------------------------------------------- #
# Custom flowables
# --------------------------------------------------------------------------- #
class Gauge(Flowable):
    """Semicircle gauge with a threshold tick and the score in the middle."""

    def __init__(self, risk: float, threshold: float, size: float = 52 * mm):
        super().__init__()
        self.risk, self.threshold, self.size = risk, threshold, size
        self.width, self.height = size, size * 0.7

    def draw(self):
        c = self.canv
        r = self.size / 2 - 4
        cx, cy = self.size / 2, 12
        c.setLineCap(0)
        c.setLineWidth(11)
        c.setStrokeColor(LINE)
        c.arc(cx - r, cy - r, cx + r, cy + r, 0, 180)
        col = ROSE if self.risk >= self.threshold else TEAL
        c.setStrokeColor(col)
        c.arc(cx - r, cy - r, cx + r, cy + r, 180, -180 * max(0.005, self.risk))
        ang = math.pi * (1 - self.threshold)
        c.setStrokeColor(NAVY)
        c.setLineWidth(2)
        c.line(cx + (r - 9) * math.cos(ang), cy + (r - 9) * math.sin(ang),
               cx + (r + 9) * math.cos(ang), cy + (r + 9) * math.sin(ang))
        c.setFillColor(NAVY)
        c.setFont("MS-Sans-Bold", 22)
        c.drawCentredString(cx, cy + 10, f"{self.risk * 100:.0f}%")
        c.setFont("MS-Sans", 6.5)
        c.setFillColor(MUTED)
        c.drawCentredString(cx, cy - 1, "STRESS PROBABILITY")
        c.drawCentredString(cx - r, cy - 10, "0")
        c.drawCentredString(cx + r, cy - 10, "100")


class Meter(Flowable):
    """Thin horizontal bar used in tables (sentence scores, word weights)."""

    def __init__(self, value: float, color, width: float = 42 * mm, height: float = 5, marker: float | None = None,
                 centered: bool = False):
        super().__init__()
        self.value, self.color, self.width, self.height = value, color, width, height
        self.marker, self.centered = marker, centered

    def draw(self):
        c = self.canv
        c.setFillColor(colors.HexColor("#eeeae0"))
        c.roundRect(0, 0, self.width, self.height, self.height / 2, stroke=0, fill=1)
        c.setFillColor(self.color)
        if self.centered:  # value in [-1, 1], grows from the middle
            mid = self.width / 2
            w = abs(self.value) * mid
            x = mid if self.value >= 0 else mid - w
            c.roundRect(x, 0, max(w, 1.5), self.height, self.height / 2, stroke=0, fill=1)
            c.setFillColor(MUTED)
            c.rect(mid - 0.3, -1.5, 0.6, self.height + 3, stroke=0, fill=1)
        else:
            c.roundRect(0, 0, max(self.width * self.value, self.height), self.height, self.height / 2, stroke=0, fill=1)
            if self.marker is not None:
                c.setFillColor(NAVY)
                c.rect(self.width * self.marker - 0.5, -1.5, 1, self.height + 3, stroke=0, fill=1)


def _card(content, bg=IVORY, border=LINE, pad=9, width=None):
    t = Table([[content]], colWidths=[width] if width else None)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.6, border),
        ("ROUNDEDCORNERS", [6, 6, 6, 6]),
        ("LEFTPADDING", (0, 0), (-1, -1), pad), ("RIGHTPADDING", (0, 0), (-1, -1), pad),
        ("TOPPADDING", (0, 0), (-1, -1), pad), ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
    ]))
    return t


def _highlight(text: str, weights) -> str:
    """Return ReportLab paragraph markup with LIME words highlighted."""
    wmap = {w.lower(): s for w, s in (weights or [])}
    max_abs = max((abs(s) for s in wmap.values()), default=1.0) or 1.0
    out = []
    for tok in re.split(r"([A-Za-z0-9]+(?:['’][A-Za-z]+)*)", text):
        safe = html.escape(tok).replace("\n", "<br/>")
        s = wmap.get(tok.lower())
        if s is None:  # contractions such as "can't": use the strongest part LIME scored
            parts = [wmap[p] for p in re.split(r"['’]", tok.lower()) if p in wmap and len(p) > 1]
            s = max(parts, key=abs) if parts else None
        if s is None or not tok.strip():
            out.append(safe)
            continue
        strength = min(1.0, abs(s) / max_abs)
        if s > 0:
            hexbg = _mix("#ffffff", "#e7889a", 0.35 + 0.65 * strength)
            out.append(f'<font backColor="{hexbg}" color="#5c0f1e"><b>{safe}</b></font>')
        else:
            hexbg = _mix("#ffffff", "#8fb4ec", 0.35 + 0.65 * strength)
            out.append(f'<font backColor="{hexbg}" color="#0f2f5c"><b>{safe}</b></font>')
    return "".join(out)


def _mix(a: str, b: str, t: float) -> str:
    a_, b_ = colors.HexColor(a), colors.HexColor(b)
    r = a_.red + (b_.red - a_.red) * t
    g = a_.green + (b_.green - a_.green) * t
    bl = a_.blue + (b_.blue - a_.blue) * t
    return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(bl * 255))


def _band(risk: float) -> str:
    return "High" if risk >= 0.8 else "Moderate" if risk >= 0.5 else "Low"


def _interpretation(risk: float, threshold: float, crisis: list[str]) -> str:
    if crisis:
        return ("The text contains phrases associated with self-harm or crisis. Regardless of the model score, "
                "<b>please reach out to a helpline or someone you trust now</b>. Support details are on this report.")
    if risk >= 0.8:
        return ("The language closely resembles posts that people labelled as <b>stressed</b>: strong signals of "
                "pressure, worry or overload. This reflects wording, not a diagnosis, but it may be a good moment to "
                "pause, use one of the techniques below, and talk to someone you trust.")
    if risk >= threshold:
        return ("The text shows a <b>moderate stress signal</b>. Some phrases resemble stressed posts, mixed with "
                "neutral language. Keeping an eye on how you feel over the next few days, for example with the "
                "Mood journal, can help.")
    return ("The text shows a <b>low stress signal</b>. Its language is closer to posts that were labelled as "
            "not stressed. Small daily habits such as sleep, movement and connection help keep it that way.")


# --------------------------------------------------------------------------- #
# Page decoration
# --------------------------------------------------------------------------- #
def _decorate(report_id: str, when: datetime, creator: str):
    def first(c, doc):
        w, h = A4
        c.saveState()
        c.setFillColor(NAVY)
        c.rect(0, h - 46 * mm, w, 46 * mm, stroke=0, fill=1)
        c.setFillColor(NAVY_2)
        c.circle(w - 18 * mm, h - 8 * mm, 34 * mm, stroke=0, fill=1)
        c.setFillColor(GOLD)
        c.rect(0, h - 46 * mm, w, 1.6, stroke=0, fill=1)
        c.setFont("MS-Sans-Bold", 7)
        c.setFillColor(GOLD_LIGHT)
        c.drawString(18 * mm, h - 14 * mm, "◆  EXPLAINABLE AI  ·  TEXT ANALYSIS REPORT")
        c.setFont("MS-Serif-Bold", 26)
        c.setFillColor(colors.white)
        c.drawString(18 * mm, h - 27 * mm, "MindScan")
        c.setFont("MS-Serif", 12)
        c.setFillColor(GOLD_LIGHT)
        c.drawString(18 * mm, h - 35 * mm, "Stress Signal Analysis")
        c.setFont("MS-Sans", 7.5)
        c.setFillColor(colors.HexColor("#c9c6d6"))
        c.drawRightString(w - 18 * mm, h - 27 * mm, f"Report ID  {report_id}")
        c.drawRightString(w - 18 * mm, h - 32 * mm, when.strftime("Generated  %d %B %Y, %H:%M"))
        c.drawRightString(w - 18 * mm, h - 37 * mm, "Model  BERT (bert-base-uncased) + LIME")
        _footer(c, doc, creator)
        c.restoreState()

    def later(c, doc):
        w, h = A4
        c.saveState()
        c.setFillColor(NAVY)
        c.rect(0, h - 13 * mm, w, 13 * mm, stroke=0, fill=1)
        c.setFillColor(GOLD)
        c.rect(0, h - 13 * mm, w, 1.2, stroke=0, fill=1)
        c.setFont("MS-Serif-Bold", 11)
        c.setFillColor(colors.white)
        c.drawString(18 * mm, h - 8.5 * mm, "MindScan")
        c.setFont("MS-Sans", 7)
        c.setFillColor(GOLD_LIGHT)
        c.drawRightString(w - 18 * mm, h - 8.5 * mm, f"Stress Signal Analysis  ·  {report_id}")
        _footer(c, doc, creator)
        c.restoreState()

    return first, later


def _footer(c, doc, creator: str):
    w, _ = A4
    c.setStrokeColor(LINE)
    c.setLineWidth(0.6)
    c.line(18 * mm, 14 * mm, w - 18 * mm, 14 * mm)
    c.setFont("MS-Sans", 6.8)
    c.setFillColor(MUTED)
    c.drawString(18 * mm, 9.5 * mm, f"MindScan  ·  Designed & built by {creator}  ·  Not a medical or diagnostic tool")
    c.drawRightString(w - 18 * mm, 9.5 * mm, f"Page {doc.page}")


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
def build_pdf_report(
    text: str,
    risk: float,
    threshold: float,
    weights=None,
    sentences=None,
    crisis=None,
    country: str = "Bangladesh",
    metrics: dict | None = None,
    creator: str = "Khalid Ibn Zaman",
    when: datetime | None = None,
    excerpt: str | None = None,
) -> bytes:
    _fonts()
    st_ = _styles()
    crisis = crisis or []
    when = when or datetime.now()
    report_id = "MS-" + when.strftime("%y%m%d") + "-" + uuid.uuid4().hex[:5].upper()
    flagged = risk >= threshold
    accent, accent_bg = (ROSE, ROSE_BG) if flagged else (TEAL, TEAL_BG)
    W = A4[0] - 36 * mm
    story = [Spacer(1, 4 * mm)]

    # ---- Summary: gauge + verdict ------------------------------------------------
    verdict = "Elevated stress signal" if flagged else "No elevated stress signal"
    words = len(re.findall(r"\w+", text))
    # very long texts: show the most stressed part (or the opening) instead of pages of text
    shown = text
    if excerpt and excerpt != text:
        shown = excerpt
    elif len(text) > MAX_TEXT_CHARS:
        shown = text[:MAX_TEXT_CHARS].rsplit(" ", 1)[0] + " …"
    if len(sentences or []) > MAX_SENTENCES:
        idx = sorted(sorted(range(len(sentences)), key=lambda i: sentences[i][1], reverse=True)[:MAX_SENTENCES])
        n_all, sentences = len(sentences), [sentences[i] for i in idx]
    else:
        n_all = len(sentences or [])
    n_sent = n_all or 1
    chip = Table([[Paragraph(f'<font color="white"><b>{"◆" if flagged else "◇"}  {verdict.upper()}</b></font>',
                             ParagraphStyle("c", fontName="MS-Sans-Bold", fontSize=7.5, leading=9))]])
    chip.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), accent), ("ROUNDEDCORNERS", [8, 8, 8, 8]),
                              ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                              ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    chip.hAlign = "LEFT"
    stats = Table(
        [[Paragraph("SIGNAL LEVEL", st_["label"]), Paragraph("THRESHOLD", st_["label"]),
          Paragraph("WORDS", st_["label"]), Paragraph("SENTENCES", st_["label"])],
         [Paragraph(_band(risk), st_["value"]), Paragraph(f"{threshold * 100:.0f}%", st_["value"]),
          Paragraph(str(words), st_["value"]), Paragraph(str(n_sent), st_["value"])]],
        colWidths=[27 * mm] * 4,
    )
    stats.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    right = [chip, Spacer(1, 6), Paragraph(f"{risk * 100:.1f}% stress probability", st_["verdict"]),
             Spacer(1, 3), Paragraph(_interpretation(risk, threshold, crisis), st_["p"]), Spacer(1, 8), stats]
    summary = Table([[Gauge(risk, threshold), right]], colWidths=[60 * mm, W - 60 * mm - 18])
    summary.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(_card(summary, bg=IVORY, border=LINE, pad=12, width=W))

    # ---- Crisis alert -------------------------------------------------------------
    rows = RESOURCES.get(country) or RESOURCES["Bangladesh"]
    if crisis or risk >= 0.9:
        lines = "  ·  ".join(f"<b>{html.escape(n)}</b> {html.escape(num)}" for n, num, _note, _t in rows[:3])
        title = "You don't have to face this alone" if crisis else "Your stress signal is very high"
        story += [Spacer(1, 8), _card(Paragraph(
            f'<font name="MS-Sans-Bold" color="#9b1c33" size="10.5">{title}</font><br/>'
            f'<font color="#5c0f1e">Please talk to someone today. Free, confidential support in {html.escape(country)}: '
            f'{lines}. In an emergency call your local emergency number.</font>', st_["p"]),
            bg=ROSE_BG, border=colors.HexColor("#f2b8c3"), width=W)]

    # ---- Text with highlights -------------------------------------------------------
    story += [Paragraph("Your text, explained", st_["h"]),
              Paragraph("Highlighted words had the biggest influence on the score: "
                        '<font backColor="#efa3b1" color="#5c0f1e"><b> red </b></font> pushed it toward stress, '
                        '<font backColor="#b5cdf2" color="#0f2f5c"><b> blue </b></font> pushed it away.'
                        if weights else "Word-level explanation was not requested for this report.", st_["small"]),
              Spacer(1, 5),
              _card(Paragraph(_highlight(shown, weights), st_["text"]), bg=colors.white, border=LINE, pad=11, width=W)]
    if shown is not text:
        what = ("the part with the strongest stress signal" if excerpt and excerpt != text else "the opening")
        story += [Spacer(1, 3), Paragraph(f"Your text has {words:,} words. Shown here is {what}; the score covers "
                                          "the whole text, read in parts of about 90 words.", st_["small"])]

    # ---- Word influence -------------------------------------------------------------
    if weights:
        top = sorted(weights, key=lambda x: abs(x[1]), reverse=True)[:8]
        mx = max(abs(s) for _, s in top) or 1
        data = [[Paragraph("WORD", st_["label"]), Paragraph("INFLUENCE", st_["label"]),
                 Paragraph("EFFECT", st_["label"]), Paragraph("WEIGHT", st_["label"])]]
        for w_, s in top:
            data.append([Paragraph(f"<b>{html.escape(w_)}</b>", st_["cell"]),
                         Meter(s / mx, ROSE if s > 0 else BLUE, width=62 * mm, centered=True),
                         Paragraph("Toward stress" if s > 0 else "Away from stress", st_["cell"]),
                         Paragraph(f"{s:+.3f}", st_["cell"])])
        t = Table(data, colWidths=[32 * mm, 70 * mm, 38 * mm, W - 140 * mm])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
                               ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        story += [KeepTogether([Paragraph("Which words mattered most", st_["h"]), t])]

    # ---- Sentences ----------------------------------------------------------------
    if sentences and len(sentences) > 1:
        data = [[Paragraph("#", st_["label"]), Paragraph("SENTENCE", st_["label"]), Paragraph("SIGNAL", st_["label"]),
                 Paragraph("SCORE", st_["label"])]]
        for i, (s_text, s_risk) in enumerate(sentences, 1):
            col = ROSE if s_risk >= threshold else TEAL
            data.append([Paragraph(str(i), st_["cellb"]), Paragraph(html.escape(s_text), st_["cell"]),
                         Meter(s_risk, col, width=36 * mm, marker=threshold),
                         Paragraph(f'<font color="{col.hexval().replace("0x", "#")}"><b>{s_risk * 100:.0f}%</b></font>',
                                   st_["cell"])])
        t = Table(data, colWidths=[8 * mm, W - 8 * mm - 40 * mm - 16 * mm, 40 * mm, 16 * mm], repeatRows=1)
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
                               ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
        head = "Sentence by sentence"
        if n_all > len(sentences):
            head += f' <font size="9" color="#6b7186">(the {len(sentences)} strongest of {n_all:,}, in reading order)</font>'
        story += [KeepTogether([Paragraph(head, st_["h"]), t])]

    # ---- Coach recommendations ----------------------------------------------------
    plan = coach.plan_for(risk, text)[:3]
    cells = []
    for key in plan:
        tq = coach.TECHNIQUES[key]
        steps = "".join(f"<br/>{i}. " + re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(s))
                        for i, s in enumerate(tq["steps"][:4], 1))
        cells.append(_card(Paragraph(
            f'<font name="MS-Serif-Bold" size="10" color="#10142a">{html.escape(tq["title"])}</font>'
            f'<br/><font size="7.5" color="#6b7186">{html.escape(tq["why"])}</font><font size="8">{steps}</font>',
            ParagraphStyle("tc", fontName="MS-Sans", fontSize=8, leading=11.5, textColor=INK)),
            bg=IVORY, border=LINE, pad=8, width=(W - 12) / len(plan)))
    if cells:
        row = Table([cells], colWidths=[(W) / len(cells)] * len(cells))
        row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 2),
                                 ("RIGHTPADDING", (0, 0), (-1, -1), 2)]))
        story += [KeepTogether([Paragraph("Suggested next steps", st_["h"]),
                                Paragraph("Short, evidence-informed self-help techniques chosen for this text.",
                                          st_["small"]), Spacer(1, 5), row])]

    # ---- Support -------------------------------------------------------------------
    sup = [[Paragraph("<b>Helpline</b>", st_["cellb"]), Paragraph("<b>Number</b>", st_["cellb"]),
            Paragraph("<b>Notes</b>", st_["cellb"])]]
    for name, num, note, _tel in rows:
        sup.append([Paragraph(html.escape(name), st_["cell"]), Paragraph(f"<b>{html.escape(num)}</b>", st_["cell"]),
                    Paragraph(html.escape(note), st_["cell"])])
    t = Table(sup, colWidths=[70 * mm, 45 * mm, W - 115 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f4efe2")),
                           ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE), ("TOPPADDING", (0, 0), (-1, -1), 4),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    story += [KeepTogether([Paragraph(f"Support in {html.escape(country)}", st_["h"]), t, Spacer(1, 3),
                            Paragraph(f"Other countries: {FIND_A_HELPLINE}", st_["small"])])]

    # ---- Method & disclaimer ---------------------------------------------------------
    m = metrics or {}
    perf = (f"On the official Dreaddit test set ({m.get('n_test', 715)} unseen Reddit posts) the model reaches "
            f"{m.get('accuracy', 0.779) * 100:.1f}% accuracy, F1 {m.get('f1', 0.801):.2f} and ROC-AUC "
            f"{m.get('roc_auc', 0.880):.2f}.")
    method = (
        "<b>How this report was made.</b> Your text was tokenised (up to 128 tokens) and scored by a "
        "<b>bert-base-uncased</b> model fine-tuned on Dreaddit, a dataset of Reddit posts labelled by people as "
        "stressed or not stressed. Word influence comes from <b>LIME</b>, which re-scores ~150 variations of the "
        f"text with words removed. {perf} A separate rule-based check looks for crisis language."
    )
    disclaimer = (
        "<b>Important.</b> MindScan is an educational research tool. It detects language patterns associated with "
        "stress; it does <b>not</b> diagnose any mental-health condition and can be wrong. If you are struggling, "
        "please talk to a qualified professional or a helpline. Your text was processed in memory and was not stored."
    )
    story += [Spacer(1, 10), KeepTogether([
        _card(Paragraph(method, st_["small"]), bg=colors.white, border=LINE, pad=9, width=W), Spacer(1, 6),
        _card(Paragraph(disclaimer, st_["small"]), bg=IVORY, border=GOLD, pad=9, width=W), Spacer(1, 12),
        Paragraph(f'<font name="MS-Serif-Bold" size="10" color="#10142a">MindScan</font><br/>'
                  f"Designed, engineered &amp; deployed by <b>{html.escape(creator)}</b><br/>"
                  "mindscan-khalid.streamlit.app", st_["center"]),
    ])]

    buf = io.BytesIO()
    first, later = _decorate(report_id, when, creator)
    doc = BaseDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=52 * mm,
                            bottomMargin=20 * mm, title=f"MindScan report {report_id}", author=creator,
                            subject="Stress signal analysis", creator="MindScan")

    # later pages need a smaller top margin than the first page's big header
    f1 = Frame(18 * mm, 20 * mm, W, A4[1] - 52 * mm - 20 * mm, id="f1", leftPadding=0, rightPadding=0,
               topPadding=0, bottomPadding=0)
    f2 = Frame(18 * mm, 20 * mm, W, A4[1] - 20 * mm - 20 * mm, id="f2", leftPadding=0, rightPadding=0,
               topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="first", frames=[f1], onPage=first, autoNextPageTemplate="later"),
                          PageTemplate(id="later", frames=[f2], onPage=later)])
    doc.build(story)
    return buf.getvalue()
