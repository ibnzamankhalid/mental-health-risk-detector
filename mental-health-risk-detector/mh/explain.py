"""Word-level explanations with LIME, rendered as highlighted HTML."""

from __future__ import annotations

import html
import re

import numpy as np


def lime_explain(text: str, predict_fn, num_features: int = 12, num_samples: int = 150):
    """Return a list of (word, weight) pairs; positive weight pushes toward Risk."""
    from lime.lime_text import LimeTextExplainer

    explainer = LimeTextExplainer(class_names=["No risk", "Risk"], random_state=42)
    exp = explainer.explain_instance(
        text, predict_fn, num_features=num_features, labels=(1,), num_samples=num_samples
    )
    return exp.as_list(label=1)


def highlight_html(text: str, weights: list[tuple[str, float]]) -> str:
    """Colour each word by its LIME weight (red = toward risk, blue = away)."""
    wmap = {w.lower(): s for w, s in weights}
    max_abs = max((abs(s) for s in wmap.values()), default=1.0) or 1.0
    parts = []
    for tok in re.split(r"(\W+)", text):
        score = wmap.get(tok.lower())
        safe = html.escape(tok).replace("\n", "<br>")
        if score is None or not tok.strip():
            parts.append(safe)
            continue
        alpha = 0.15 + 0.65 * min(1.0, abs(score) / max_abs)
        rgb = "220,53,69" if score > 0 else "13,110,253"
        parts.append(
            f'<span title="{score:+.3f}" style="background:rgba({rgb},{alpha:.2f});'
            f'border-radius:4px;padding:1px 3px;">{safe}</span>'
        )
    return (
        '<div style="line-height:2.1;font-size:1.05rem;padding:0.9rem 1rem;'
        'border:1px solid rgba(128,128,128,.3);border-radius:10px;">' + "".join(parts) + "</div>"
    )


def top_words(weights: list[tuple[str, float]], k: int = 5):
    w = np.array([s for _, s in weights]) if weights else np.array([])
    toward = [(x, s) for x, s in weights if s > 0][:k]
    away = [(x, s) for x, s in weights if s < 0][:k]
    return toward, away, float(w.sum()) if w.size else 0.0
