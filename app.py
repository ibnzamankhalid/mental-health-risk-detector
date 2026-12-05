"""MindScan — explainable stress / mental-health risk detection (Streamlit app)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from mh import ui
from mh.explain import highlight_html, lime_explain, top_words
from mh.metrics import calibration_bins, metrics_at_threshold, roc_pr_curves
from mh.model import RiskModel, resolve_model_source, split_sentences
from mh.report import build_report
from mh.safety import FIND_A_HELPLINE, RESOURCES, detect_crisis_language

ROOT = Path(__file__).parent
ASSETS = ROOT / "assets"
MAX_CHARS = 5000
MAX_BATCH_ROWS = 300

st.set_page_config(
    page_title="MindScan · Explainable Stress Detection",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(ui.CSS, unsafe_allow_html=True)
ui.register_plotly_template()


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #
def _secrets() -> dict:
    try:
        return dict(st.secrets)
    except Exception:  # no secrets.toml locally
        return {}


@st.cache_resource(show_spinner="Warming up the BERT model (first load takes ~30 s)…")
def load_model() -> RiskModel:
    secrets = _secrets()
    return RiskModel(resolve_model_source(secrets), token=secrets.get("HF_TOKEN"))


@st.cache_data
def load_eval():
    preds = pd.read_csv(ASSETS / "eval_predictions.csv")
    meta = json.loads((ASSETS / "metrics.json").read_text())
    curves = roc_pr_curves(preds["label"], preds["prob_risk"])
    return preds, meta, curves


def get_model():
    try:
        return load_model()
    except Exception as e:  # friendly setup message instead of a stack trace
        st.error(
            "The model could not be loaded. If you are the owner, put the `mental_health_bert` folder next to "
            "`app.py`, or set `MODEL_ID` in your app secrets (see DEPLOYMENT.md).\n\n"
            f"Details: `{e}`"
        )
        st.stop()


def support_card(crisis: bool = False):
    bd = RESOURCES["Bangladesh"]
    opener = "It sounds like you might be going through something really painful. " if crisis else ""
    st.markdown(
        f"""
<div class="support">
<b class="t">💙 You don't have to go through this alone.</b>
<div style="margin-top:.3rem">{opener}If you are in immediate danger, call <b>999</b> (Bangladesh) or your local
emergency number. To talk to someone now:</div>
<ul>
<li><b>{bd[1][0]}</b>: {bd[1][1]}</li>
<li><b>{bd[2][0]}</b>: {bd[2][1]} ({bd[2][2]})</li>
<li>Anywhere in the world: <a href="{FIND_A_HELPLINE}" target="_blank">findahelpline.com</a></li>
</ul>
</div>""",
        unsafe_allow_html=True,
    )


def chart(fig, height: int):
    fig.update_layout(height=height)
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})


preds, meta, curves = load_eval()


# --------------------------------------------------------------------------- #
# Sidebar
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.markdown('<div class="sb-brand"><div class="logo">🧠</div>MindScan</div>', unsafe_allow_html=True)
    st.caption("Explainable stress detection · BERT + LIME")
    st.markdown("")
    threshold = st.slider(
        "🎚️ Decision threshold",
        0.05,
        0.95,
        0.50,
        0.05,
        help="Scores at or above this are flagged. Lower = catch more cases (higher recall); "
        "higher = fewer false alarms (higher precision). Watch it change the Model Performance tab.",
    )
    st.markdown(
        f"""<div class="sb-card sos"><b>🆘 In crisis?</b><br>
Call <b>999</b> (Bangladesh emergency) or Kaan Pete Roi <b>+880 9612-119911</b>.<br>
Elsewhere: <a href="{FIND_A_HELPLINE}" target="_blank">findahelpline.com</a></div>""",
        unsafe_allow_html=True,
    )
    with st.expander("📞 More helplines"):
        for country, rows in RESOURCES.items():
            st.markdown(f"**{country}**")
            for name, number, note in rows:
                st.markdown(f"- {name}: **{number}**  \n  <small>{note}</small>", unsafe_allow_html=True)
    st.markdown(
        """<div class="sb-card">🔒 <b>Private by design</b><br>Your text is processed in memory and is never
stored or logged.</div>""",
        unsafe_allow_html=True,
    )


# --------------------------------------------------------------------------- #
# Hero
# --------------------------------------------------------------------------- #
st.markdown(
    f"""
<div class="hero">
  <div class="orb o1"></div><div class="orb o2"></div>
  <div class="eyebrow">◆ Explainable AI · NLP Research</div>
  <h1>Understand the <em class="gold-text">stress</em><br>behind the words.</h1>
  <p class="lead">MindScan reads a piece of writing, estimates how strongly it signals psychological stress
  with a fine-tuned BERT model, and shows you exactly which words drove that decision.</p>
  <div class="stats">
    <div class="stat"><b>{meta['accuracy'] * 100:.1f}%</b><small>test accuracy</small></div>
    <div class="stat"><b>{meta['roc_auc']:.2f}</b><small>ROC-AUC</small></div>
    <div class="stat"><b>{meta['n_test']}</b><small>unseen test posts</small></div>
    <div class="stat"><b>110M</b><small>BERT parameters</small></div>
  </div>
</div>
<div class="notice"><span style="font-size:1.2rem;color:#d9b866">◆</span><div><b>An educational research demo, not a medical
tool.</b> It was trained on Reddit posts labelled for <i>stress</i>, can be wrong, and cannot diagnose anyone. If you're
struggling, please reach out to someone you trust or a helpline (see the sidebar).</div></div>
""",
    unsafe_allow_html=True,
)

tab_analyze, tab_batch, tab_perf, tab_about = st.tabs(
    ["🔍  Analyze text", "📂  Batch analysis", "📊  Model performance", "💡  How it works"]
)

EXAMPLES = {
    "😔 Overwhelmed": "I can't sleep anymore. Work keeps piling up, rent is due and I feel like I'm drowning. "
    "Every morning I wake up already exhausted.",
    "😊 Good day": "Had a great weekend hiking with friends. The weather was perfect and we cooked dinner "
    "together afterwards.",
    "😟 Relationship worry": "My partner and I keep fighting about money. I'm scared we'll break up and I "
    "don't know who to talk to about it.",
    "📝 Neutral": "Does anyone know a good recipe for lentil soup? I want something cheap and easy to make "
    "for the week.",
}


def _set_example(text: str):
    st.session_state.input_text = text
    st.session_state.pop("result", None)


# --------------------------------------------------------------------------- #
# Tab 1: Analyze
# --------------------------------------------------------------------------- #
with tab_analyze:
    st.markdown(ui.section("✍️", "Write something", "A journal entry, a post, a message. Or start from an example."),
                unsafe_allow_html=True)
    cols = st.columns(len(EXAMPLES))
    for col, (label, text) in zip(cols, EXAMPLES.items()):
        col.button(label, on_click=_set_example, args=(text,), width="stretch")

    text = st.text_area(
        "Your text",
        key="input_text",
        height=170,
        max_chars=MAX_CHARS,
        label_visibility="collapsed",
        placeholder="e.g. I've been feeling really stressed about my exams and can't focus on anything…",
    )
    c1, c2 = st.columns([1, 2.4], vertical_alignment="center")
    run = c1.button("✨ Analyze my text", type="primary", width="stretch")
    explain = c2.toggle("Explain the prediction with word-level highlights (LIME, ~10–20 s)", value=True)

    if run:
        if not text.strip():
            st.warning("Please write or paste some text first.")
        else:
            model = get_model()
            with st.spinner("Reading your text…"):
                risk = model.risk_score(text)
                sents = split_sentences(text)
                sent_scores = (
                    list(zip(sents, model.predict_proba(sents)[:, 1].tolist())) if len(sents) > 1 else []
                )
            weights = None
            if explain:
                with st.spinner("Working out which words mattered…"):
                    weights = lime_explain(text, model.predict_proba)
            st.session_state.result = {
                "text": text,
                "risk": risk,
                "sentences": sent_scores,
                "weights": weights,
                "crisis": detect_crisis_language(text),
            }

    res = st.session_state.get("result")
    if res and res["text"] == text:
        risk, crisis = res["risk"], res["crisis"]
        flagged = risk >= threshold

        if crisis:
            st.markdown("")
            support_card(crisis=True)

        st.markdown(ui.section("🎯", "Result"), unsafe_allow_html=True)
        g1, g2 = st.columns([1.15, 1], gap="medium")
        with g1:
            st.markdown(ui.result_card(risk, threshold), unsafe_allow_html=True)
        with g2:
            fig = go.Figure(go.Indicator(
                mode="gauge+number",
                value=risk * 100,
                number={"suffix": "%", "valueformat": ".0f", "font": {"size": 52, "color": ui.GOLD_LIGHT, "family": "Cormorant Garamond, Georgia, serif"}},
                gauge={
                    "shape": "angular",
                    "axis": {"range": [0, 100], "tickwidth": 0, "tickcolor": "rgba(0,0,0,0)",
                             "tickfont": {"color": ui.MUTED}},
                    "bar": {"color": ui.ROSE if flagged else ui.TEAL, "thickness": 0.32},
                    "bgcolor": "rgba(255,255,255,.04)",
                    "borderwidth": 0,
                    "steps": [
                        {"range": [0, threshold * 100], "color": "rgba(95,211,196,.10)"},
                        {"range": [threshold * 100, 100], "color": "rgba(241,122,140,.10)"},
                    ],
                    "threshold": {"line": {"color": ui.INK, "width": 4}, "thickness": 0.9,
                                  "value": threshold * 100},
                },
            ))
            fig.update_layout(margin=dict(l=30, r=30, t=30, b=10))
            chart(fig, 262)
        if flagged and not crisis:
            with st.expander("💙 Support resources"):
                support_card()

        if res["sentences"]:
            st.markdown(ui.section("🧩", "Sentence by sentence", "Which parts of your text carry the signal"),
                        unsafe_allow_html=True)
            sdf = pd.DataFrame(res["sentences"], columns=["Sentence", "Risk"])
            sdf["Short"] = [s if len(s) < 70 else s[:67] + "…" for s in sdf["Sentence"]]
            figs = px.bar(
                sdf, x="Risk", y="Short", orientation="h", range_x=[0, 1],
                color="Risk", color_continuous_scale=[ui.TEAL, ui.AMBER, ui.ROSE], range_color=[0, 1],
                hover_data={"Sentence": True, "Short": False},
            )
            figs.update_traces(marker_line_width=0, width=0.6)
            figs.add_vline(x=threshold, line_dash="dot", line_color=ui.INK)
            figs.update_layout(yaxis={"autorange": "reversed", "title": ""}, coloraxis_showscale=False,
                               margin=dict(l=10, r=10, t=20, b=10), xaxis_title="Stress probability")
            chart(figs, 150 + 50 * len(sdf))

        if res["weights"]:
            st.markdown(ui.section("🔍", "Why did the model decide this?",
                                   "Red words pushed the score toward stress, blue words away. Hover for weights."),
                        unsafe_allow_html=True)
            st.markdown(highlight_html(res["text"], res["weights"]), unsafe_allow_html=True)
            toward, away, _ = top_words(res["weights"])
            st.markdown("")
            w1, w2 = st.columns(2, gap="medium")
            w1.markdown(f'<div class="card"><b>⬆️ Toward stress</b><div style="height:.5rem"></div>'
                        f'{ui.word_pills(toward, "up")}</div>', unsafe_allow_html=True)
            w2.markdown(f'<div class="card"><b>⬇️ Away from stress</b><div style="height:.5rem"></div>'
                        f'{ui.word_pills(away, "down")}</div>', unsafe_allow_html=True)
        elif explain is False:
            st.caption("Turn on the explanation toggle and analyze again to see which words mattered.")

        st.markdown("")
        st.download_button(
            "📥 Download full report",
            build_report(res["text"], risk, threshold, res["weights"], res["sentences"], crisis),
            file_name="mindscan_report.txt",
            mime="text/plain",
        )
    else:
        st.markdown("")
        f1, f2, f3 = st.columns(3, gap="medium")
        f1.markdown(ui.feature("🎯", "Instant score", "A fine-tuned BERT model rates the stress signal in your "
                               "text from 0 to 100%.", "#eef2ff"), unsafe_allow_html=True)
        f2.markdown(ui.feature("🖍️", "See the why", "Explainable AI highlights the exact words that pushed the "
                               "score up or down.", "#fdf2f8"), unsafe_allow_html=True)
        f3.markdown(ui.feature("💙", "Safety first", "Crisis language always surfaces real helplines, whatever "
                               "the model says.", "#ecfeff"), unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Tab 2: Batch
# --------------------------------------------------------------------------- #
with tab_batch:
    st.markdown(ui.section("📂", "Score many texts at once",
                           f"Upload a CSV with a text column (up to {MAX_BATCH_ROWS} rows online). Nothing is stored."),
                unsafe_allow_html=True)
    sample = pd.DataFrame({"text": list(EXAMPLES.values())})
    up_col, dl_col = st.columns([3, 1], vertical_alignment="bottom")
    with up_col:
        up = st.file_uploader("CSV file", type=["csv"], label_visibility="collapsed")
    dl_col.download_button("⬇️ Sample CSV", sample.to_csv(index=False), "sample.csv", "text/csv", width="stretch")

    if up is not None:
        try:
            df = pd.read_csv(up)
        except Exception as e:
            st.error(f"Couldn't read that CSV: {e}")
            df = None
        if df is not None and len(df.columns):
            text_cols = [c for c in df.columns if df[c].dtype == object] or list(df.columns)
            default = text_cols.index("text") if "text" in text_cols else 0
            col = st.selectbox("Which column holds the text?", text_cols, index=default)
            if len(df) > MAX_BATCH_ROWS:
                st.warning(f"Only the first {MAX_BATCH_ROWS} of {len(df)} rows will be scored.")
                df = df.head(MAX_BATCH_ROWS)
            if st.button("✨ Score file", type="primary"):
                model = get_model()
                texts = df[col].fillna("").astype(str).tolist()
                bar = st.progress(0.0, text="Scoring…")
                probs = []
                for i in range(0, len(texts), 32):
                    probs.extend(model.predict_proba(texts[i : i + 32])[:, 1].tolist())
                    bar.progress(min(1.0, (i + 32) / len(texts)),
                                 text=f"Scored {min(i + 32, len(texts))}/{len(texts)}")
                bar.empty()
                out = df.copy()
                out["risk_probability"] = np.round(probs, 4)
                out["crisis_language"] = [", ".join(detect_crisis_language(t)) for t in texts]
                st.session_state.batch = out

    out = st.session_state.get("batch")
    if out is not None:
        out = out.assign(flagged=out["risk_probability"] >= threshold)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Texts scored", len(out))
        m2.metric("Flagged", int(out["flagged"].sum()), f"{out['flagged'].mean() * 100:.0f}% of total",
                  delta_color="off")
        m3.metric("Average score", f"{out['risk_probability'].mean() * 100:.0f}%")
        m4.metric("Crisis language", int((out["crisis_language"] != "").sum()))
        if (out["crisis_language"] != "").any():
            st.warning("Some texts contain crisis language. If these come from real people, please make sure "
                       "they are connected with support.")
        figh = px.histogram(out, x="risk_probability", nbins=20, range_x=[0, 1],
                            color_discrete_sequence=[ui.INDIGO], labels={"risk_probability": "Stress probability"},
                            title="Score distribution")
        figh.add_vline(x=threshold, line_dash="dot", line_color=ui.ROSE)
        figh.update_layout(bargap=0.08, yaxis_title="Texts")
        chart(figh, 300)
        st.dataframe(
            out.sort_values("risk_probability", ascending=False),
            width="stretch",
            column_config={"risk_probability": st.column_config.ProgressColumn(
                "Stress probability", min_value=0.0, max_value=1.0, format="%.2f")},
        )
        st.download_button("📥 Download results CSV", out.to_csv(index=False), "mindscan_results.csv", "text/csv")
    elif up is None:
        st.markdown('<div class="empty"><div class="big">🗂️</div><b>Drop a CSV above to get started</b><br>'
                    "Not sure of the format? Grab the sample CSV.</div>", unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Tab 3: Performance
# --------------------------------------------------------------------------- #
with tab_perf:
    m = metrics_at_threshold(preds["label"], preds["prob_risk"], threshold)
    st.markdown(ui.section(
        "📊", "How good is the model?",
        f"{meta['dataset']}: {meta['n_test']} Reddit posts never seen in training. Everything updates live with the "
        f"sidebar threshold (now {threshold:.2f})."), unsafe_allow_html=True)
    k = st.columns(6)
    k[0].metric("Accuracy", f"{m['accuracy'] * 100:.1f}%")
    k[1].metric("Precision", f"{m['precision'] * 100:.1f}%", help="Of posts flagged, how many were truly stressed")
    k[2].metric("Recall", f"{m['recall'] * 100:.1f}%", help="Of truly stressed posts, how many were caught")
    k[3].metric("F1 score", f"{m['f1'] * 100:.1f}%")
    k[4].metric("ROC-AUC", f"{meta['roc_auc']:.3f}", help="Threshold-independent ranking quality")
    k[5].metric("PR-AUC", f"{meta['pr_auc']:.3f}")
    st.markdown("")

    a, b = st.columns(2, gap="medium")
    with a:
        cm = [[m["tn"], m["fp"]], [m["fn"], m["tp"]]]
        figc = go.Figure(go.Heatmap(
            z=cm, x=["Predicted calm", "Predicted stressed"], y=["Actually calm", "Actually stressed"],
            text=[[f"{m['tn']}<br><sub>true negatives</sub>", f"{m['fp']}<br><sub>false alarms</sub>"],
                  [f"{m['fn']}<br><sub>missed</sub>", f"{m['tp']}<br><sub>caught</sub>"]],
            texttemplate="%{text}", textfont={"size": 22, "family": "Cormorant Garamond, Georgia, serif", "color": "#f5f1e6"}, xgap=6, ygap=6,
            colorscale=[[0, "#1a1f35"], [1, "#8a6d2c"]], showscale=False, hoverinfo="skip"))
        figc.update_layout(title="Confusion matrix", yaxis={"autorange": "reversed", "showgrid": False},
                           xaxis={"showgrid": False})
        chart(figc, 380)
    with b:
        idx = int(round(threshold * (len(curves["thresholds"]) - 1)))
        figr = go.Figure()
        figr.add_trace(go.Scatter(x=curves["fpr"], y=curves["tpr"], mode="lines", name="BERT",
                                  line=dict(color=ui.INDIGO, width=3), fill="tozeroy",
                                  fillcolor="rgba(217,184,102,.10)"))
        figr.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Random guess",
                                  line=dict(dash="dot", color="#94a3b8")))
        figr.add_trace(go.Scatter(x=[curves["fpr"][idx]], y=[curves["tpr"][idx]], mode="markers",
                                  name=f"Threshold {threshold:.2f}",
                                  marker=dict(size=16, color=ui.ROSE, line=dict(color="#0d1020", width=3))))
        figr.update_layout(title=f"ROC curve · AUC {meta['roc_auc']:.3f}", xaxis_title="False positive rate",
                           yaxis_title="True positive rate", legend=dict(x=0.5, y=0.08))
        chart(figr, 380)

    c, d = st.columns(2, gap="medium")
    with c:
        sweep = pd.DataFrame([metrics_at_threshold(preds["label"], preds["prob_risk"], t)
                              for t in np.linspace(0.05, 0.95, 19)])
        figt = go.Figure()
        for name, label, color in [("precision", "Precision", ui.INDIGO), ("recall", "Recall", ui.TEAL),
                                   ("f1", "F1", ui.VIOLET)]:
            figt.add_trace(go.Scatter(x=sweep["threshold"], y=sweep[name], name=label, mode="lines",
                                      line=dict(color=color, width=3, shape="spline")))
        figt.add_vline(x=threshold, line_dash="dot", line_color=ui.ROSE)
        figt.update_layout(title="Precision vs recall trade-off", xaxis_title="Threshold", yaxis_title="Score",
                           legend=dict(orientation="h", y=-0.25))
        chart(figt, 360)
    with d:
        cal = pd.DataFrame(calibration_bins(preds["label"], preds["prob_risk"]))
        figk = go.Figure()
        figk.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Perfectly calibrated",
                                  line=dict(dash="dot", color="#94a3b8")))
        figk.add_trace(go.Scatter(x=cal["mean_pred"], y=cal["frac_pos"], mode="lines+markers", name="MindScan",
                                  line=dict(color=ui.VIOLET, width=3),
                                  marker=dict(size=8 + cal["count"] / cal["count"].max() * 16, color=ui.VIOLET,
                                              line=dict(color="#0d1020", width=2)),
                                  text=cal["count"],
                                  hovertemplate="predicted %{x:.2f}<br>actual %{y:.2f}<br>n=%{text}<extra></extra>"))
        figk.update_layout(title="Calibration: can you trust the %?", xaxis_title="Predicted probability",
                           yaxis_title="Actual share stressed", legend=dict(orientation="h", y=-0.25))
        chart(figk, 360)

    st.markdown(ui.section("🗂️", "Where does the model struggle?", "Accuracy per Reddit community at this threshold"),
                unsafe_allow_html=True)
    preds_t = preds.assign(correct=((preds["prob_risk"] >= threshold).astype(int) == preds["label"]))
    by = (preds_t.groupby("subreddit").agg(accuracy=("correct", "mean"), posts=("correct", "size"))
          .reset_index().sort_values("accuracy"))
    by["label"] = "r/" + by["subreddit"]
    figs = px.bar(by, x="accuracy", y="label", orientation="h",
                  text=[f"{a_ * 100:.0f}%  ·  n={n}" for a_, n in zip(by["accuracy"], by["posts"])],
                  color="accuracy", color_continuous_scale=[ui.ROSE, ui.AMBER, ui.TEAL], range_color=[0.6, 0.95],
                  range_x=[0, 1])
    figs.update_traces(textposition="inside", insidetextanchor="end", textfont_color="#0d1020", marker_line_width=0)
    figs.update_layout(coloraxis_showscale=False, yaxis_title="", xaxis_title="Accuracy", margin=dict(t=20))
    chart(figs, 420)

    st.markdown(ui.section("🏁", "BERT vs classical machine learning",
                           "Baselines use engineered LIWC/syntax features (from the project report)"),
                unsafe_allow_html=True)
    comp = pd.DataFrame({
        "Model": ["Decision Tree", "KNN", "SVM", "Logistic Reg.", "Random Forest", "BERT (MindScan)"],
        "Accuracy": [0.659, 0.721, 0.748, 0.754, 0.769, meta["accuracy"]],
        "F1": [0.654, 0.728, 0.754, 0.763, 0.777, meta["f1"]],
    })
    figb = go.Figure()
    figb.add_trace(go.Bar(x=comp["Model"], y=comp["Accuracy"], name="Accuracy", marker_color="rgba(243,226,179,.28)",
                          text=[f"{v:.2f}" for v in comp["Accuracy"]], textposition="outside"))
    figb.add_trace(go.Bar(x=comp["Model"], y=comp["F1"], name="F1", text=[f"{v:.2f}" for v in comp["F1"]],
                          textposition="outside", marker_color=["#8a7a55"] * 5 + [ui.GOLD]))
    figb.update_layout(barmode="group", yaxis=dict(range=[0.5, 0.86], title="Score"), bargap=0.25,
                       legend=dict(orientation="h", y=1.1, x=0), margin=dict(t=40))
    chart(figb, 380)
    st.caption("BERT is evaluated on raw text on the official test split at threshold 0.5. Baselines were evaluated "
               "on a stratified split of the training set.")


# --------------------------------------------------------------------------- #
# Tab 4: About
# --------------------------------------------------------------------------- #
with tab_about:
    left, right = st.columns([1.25, 1], gap="large")
    with left:
        st.markdown(ui.section("⚙️", "How it works", "From your words to an explained score in five steps"),
                    unsafe_allow_html=True)
        st.markdown(
            ui.step(1, "You write", "Any text: a journal entry, a post or a message.")
            + ui.step(2, "Tokenize", "BERT's WordPiece tokenizer splits it into up to 128 sub-word tokens.")
            + ui.step(3, "Classify", "A <code>bert-base-uncased</code> model fine-tuned on Dreaddit outputs the "
                      "probability that the text expresses stress.")
            + ui.step(4, "Explain", "LIME hides words at random, re-scores ~150 variations and fits a simple model "
                      "to see how much each word moved the score.")
            + ui.step(5, "Safety net", "A separate rule-based check looks for crisis language and always shows "
                      "support resources, whatever the model says."),
            unsafe_allow_html=True,
        )
    with right:
        st.markdown(ui.section("📚", "The data"), unsafe_allow_html=True)
        st.markdown(
            '<div class="card"><b>Dreaddit</b> (Turcan &amp; McKeown, 2019) contains 3,553 Reddit post segments from '
            "10 communities, including anxiety, PTSD, relationships, homelessness and abuse survivors. Crowd-workers "
            "labelled each one as <i>stressed</i> or <i>not stressed</i>.<br><br>"
            '<a href="https://aclanthology.org/D19-6213/" target="_blank">Read the paper →</a></div>',
            unsafe_allow_html=True,
        )
        st.markdown(ui.section("🛠️", "Tech stack"), unsafe_allow_html=True)
        st.markdown(
            "".join(f'<span class="pill">{t}</span>' for t in
                    ["PyTorch", "🤗 Transformers", "BERT", "LIME", "Streamlit", "Plotly", "Hugging Face Hub",
                     "GitHub Actions"]),
            unsafe_allow_html=True,
        )
    st.markdown(ui.section("⚖️", "Limitations & ethics", "What this model can and can't tell you"),
                unsafe_allow_html=True)
    e1, e2, e3, e4 = st.columns(4, gap="medium")
    e1.markdown(ui.feature("🩺", "Stress ≠ diagnosis", "Labels mean a post expresses stress, not depression, "
                           "anxiety or suicide risk.", "#fef3c7"), unsafe_allow_html=True)
    e2.markdown(ui.feature("🌐", "Domain shift", "Trained on English Reddit posts. It is weaker on other styles, "
                           "languages and very short text.", "#e0f2fe"), unsafe_allow_html=True)
    e3.markdown(ui.feature("⚖️", "Bias", "Crowd labels and Reddit demographics carry bias, and some communities "
                           "score worse.", "#fce7f3"), unsafe_allow_html=True)
    e4.markdown(ui.feature("🚫", "No surveillance", "Never use it to monitor or make decisions about people "
                           "without consent.", "#ede9fe"), unsafe_allow_html=True)

st.markdown(
    """<div class="footer"><span class="brand">MindScan</span>Crafted by <b>CSE 445 Group 9</b>, North South University · BERT + LIME + Streamlit<br>
Not a substitute for professional help. In an emergency call <b>999</b> (Bangladesh) or your local emergency number.
</div>""",
    unsafe_allow_html=True,
)
