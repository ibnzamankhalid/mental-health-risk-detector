"""Plain-text report for download."""

from __future__ import annotations

from datetime import datetime


def build_report(text: str, risk: float, threshold: float, weights=None, sentences=None, crisis=None) -> str:
    label = "ELEVATED RISK SIGNAL" if risk >= threshold else "NO ELEVATED RISK SIGNAL"
    lines = [
        "=" * 64,
        "  MINDSCAN — TEXT ANALYSIS REPORT",
        "=" * 64,
        f"Generated: {datetime.now():%Y-%m-%d %H:%M}",
        "",
        "INPUT TEXT",
        "-" * 64,
        text.strip(),
        "",
        "RESULT",
        "-" * 64,
        f"Risk probability : {risk * 100:.1f}%",
        f"Threshold        : {threshold * 100:.0f}%",
        f"Classification   : {label}",
    ]
    if crisis:
        lines += ["", "Crisis language detected: " + ", ".join(crisis),
                  "Please reach out to a helpline or someone you trust."]
    if sentences:
        lines += ["", "SENTENCE SCORES", "-" * 64]
        lines += [f"{p * 100:5.1f}%  {s}" for s, p in sentences]
    if weights:
        lines += ["", "WORD IMPORTANCE (LIME, + pushes toward risk)", "-" * 64]
        lines += [f"{s:+.4f}  {w}" for w, s in weights]
    lines += [
        "",
        "=" * 64,
        "This is an educational research demo trained on Reddit stress data.",
        "It is NOT a medical or diagnostic tool. If you are struggling,",
        "please talk to a mental-health professional or a helpline.",
        "=" * 64,
    ]
    return "\n".join(lines)
