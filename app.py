"""MindScan — explainable stress / mental-health risk detection (Streamlit app)."""

from __future__ import annotations

import html
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from mh import checkin, coach, journal, ui
from mh.explain import highlight_html, lime_explain, top_words
from mh.metrics import calibration_bins, metrics_at_threshold, roc_pr_curves
from mh.model import RiskModel, resolve_model_source, split_sentences
from mh.pdf_report import build_pdf_report
from mh.report import build_report
from mh.safety import FIND_A_HELPLINE, HIGH_RISK, RESOURCES, detect_crisis_language
from mh.speech import DEFAULT_MODEL as DEFAULT_STT_MODEL
from mh.speech import Transcriber

ROOT = Path(__file__).parent
ASSETS = ROOT / "assets"
MAX_CHARS = 50000  # long stories are scored in parts (see RiskModel.score_long)
MAX_SENTENCE_ROWS = 60
MAX_BATCH_ROWS = 300

st.set_page_config(
    page_title="MindScan · Explainable Stress Detection",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="auto",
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


def support_card(strong: bool = True, reason: str = ""):
    """Tap-to-call helpline panel for the visitor's chosen country (Bangladesh first)."""
    country = st.session_state.get("country", "Bangladesh")
    st.markdown(ui.crisis_panel(RESOURCES, country, FIND_A_HELPLINE, strong=strong, reason=reason),
                unsafe_allow_html=True)


def safety_response(risk: float | None, crisis: list[str], threshold: float):
    """One place that decides how loudly to show help: crisis words > very high stress > flagged."""
    if crisis:
        support_card(strong=True)
    elif risk is not None and risk >= HIGH_RISK:
        support_card(strong=False, reason=f"stress score {risk * 100:.0f}%")
    elif risk is not None and risk >= threshold:
        with st.expander("💙 Support resources"):
            support_card(strong=False)


@st.cache_resource(show_spinner="Loading the speech-to-text model (first time only, ~20 s)…")
def load_transcriber() -> Transcriber:
    return Transcriber(_secrets().get("WHISPER_MODEL", DEFAULT_STT_MODEL))


def voice_to_text(audio, state_key: str, target_key: str):
    """Transcribe a new st.audio_input recording into the text area stored at `target_key`."""
    if audio is None:
        return
    data = audio.getvalue()
    sig = hash(data)
    if st.session_state.get(state_key) == sig:
        return
    st.session_state[state_key] = sig
    try:
        with st.spinner("Turning your voice into text…"):
            text = load_transcriber().transcribe(data)
    except Exception as e:  # model download / decoding problems shouldn't break the page
        st.error(f"Sorry, voice input isn't available right now. Please type instead. (`{e}`)")
        return
    if text:
        st.session_state[target_key] = text[:MAX_CHARS]
        st.toast("🎙️ Transcribed! Check the text, then continue.")
    else:
        st.warning("I couldn't hear any speech. Try again a bit closer to the microphone.")


def coach_suggestions(risk: float, text: str, key: str):
    """Show the coach's top techniques for this result."""
    plan = coach.plan_for(risk, text)
    st.markdown(ui.section("🧘", "Your coach suggests", "Small, evidence-informed steps that can ease stress"),
                unsafe_allow_html=True)
    cols = st.columns(len(plan), gap="medium")
    for col, tech in zip(cols, plan):
        with col:
            st.markdown(ui.technique_card(coach.TECHNIQUES[tech]), unsafe_allow_html=True)
    if "breathing" in plan:
        with st.expander("🌬️ Start the guided breathing circle"):
            st.markdown(ui.breathing_widget(), unsafe_allow_html=True)


def save_to_journal(text: str, risk: float, mood: int | None = None):
    st.session_state.setdefault("journal", [])
    st.session_state.journal.append(journal.new_entry(text, risk, mood))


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
Call <a href="tel:999"><b>999</b></a> (Bangladesh emergency) or Kaan Pete Roi
<a href="tel:+8809612119911"><b>+880 9612-119911</b></a>.<br>
Elsewhere: <a href="{FIND_A_HELPLINE}" target="_blank">findahelpline.com</a></div>""",
        unsafe_allow_html=True,
    )
    st.selectbox("🌍 Helplines for", list(RESOURCES), key="country",
                 help="Support panels show tap-to-call numbers for this country.")
    with st.expander("📞 All helplines"):
        for country, rows in RESOURCES.items():
            st.markdown(f"**{country}**")
            for name, number, note, tel in rows:
                st.markdown(f"- {name}: [**{number}**](tel:{tel})  \n  <small>{note}</small>", unsafe_allow_html=True)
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

tab_analyze, tab_checkin, tab_journal, tab_coach, tab_batch, tab_perf, tab_about = st.tabs(
    ["🔍  Analyze", "💬  Check-in", "📔  Mood journal", "🧘  Coach", "📂  Batch", "📊  Performance", "💡  How it works"]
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
# Tab: Analyze
# --------------------------------------------------------------------------- #
with tab_analyze:
    st.markdown(ui.section("✍️", "Write something", "A journal entry, a post, a message. Or start from an example."),
                unsafe_allow_html=True)
    cols = st.columns(len(EXAMPLES))
    for col, (label, text) in zip(cols, EXAMPLES.items()):
        col.button(label, on_click=_set_example, args=(text,), width="stretch")

    with st.expander("🎙️ Speak instead of typing"):
        st.caption("Record up to 60 seconds in English. Your voice is transcribed in memory and never stored.")
        voice_to_text(st.audio_input("Record", key="analyze_audio", label_visibility="collapsed"),
                      "analyze_audio_sig", "input_text")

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
            n_words = len(text.split())
            with st.spinner("Reading your text…" if n_words < 300 else
                            f"Reading your {n_words:,}-word text part by part… (long texts take a little longer)"):
                scored = model.score_long(text)
                risk = scored["risk"]
                sents = split_sentences(text)
                sent_scores = (
                    list(zip(sents, model.predict_proba(sents)[:, 1].tolist())) if len(sents) > 1 else []
                )
            # LIME explains one window of text; for long texts that is the most stressed part
            focus = max(scored["parts"], key=lambda p: p[1])[0] if scored["long"] else text
            weights = None
            if explain:
                with st.spinner("Working out which words mattered…"):
                    weights = lime_explain(focus, model.predict_proba)
            st.session_state.result = {
                "text": text,
                "risk": risk,
                "sentences": sent_scores,
                "weights": weights,
                "crisis": detect_crisis_language(text),
                "long": scored["long"],
                "n_parts": len(scored["parts"]),
                "n_words": n_words,
                "focus": focus,
            }

    res = st.session_state.get("result")
    if res and res["text"] == text:
        risk, crisis = res["risk"], res["crisis"]
        flagged = risk >= threshold

        st.markdown("")
        if crisis or risk >= HIGH_RISK:
            safety_response(risk, crisis, threshold)

        st.markdown(ui.section("🎯", "Result"), unsafe_allow_html=True)
        g1, g2 = st.columns([1.15, 1], gap="medium")
        with g1:
            st.markdown(ui.result_card(risk, threshold), unsafe_allow_html=True)
        with g2:
            fig = go.Figure(go.Indicator(
                mode="gauge+number",
                value=risk * 100,
                number={"suffix": "%", "valueformat": ".0f", "font": {"size": 44, "color": ui.GOLD_LIGHT, "family": "Manrope, system-ui, sans-serif"}},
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
        if res.get("long"):
            st.caption(f"📖 Long text: {res['n_words']:,} words. BERT reads about 90 words at a time, so MindScan "
                       f"scored your text in {res['n_parts']} parts and combined them (60% the average of all parts "
                       "+ 40% the most stressed part). Nothing was cut off.")
        if flagged and not crisis and risk < HIGH_RISK:
            safety_response(risk, crisis, threshold)

        if res["sentences"]:
            rows = res["sentences"]
            sub = "Which parts of your text carry the signal"
            if len(rows) > MAX_SENTENCE_ROWS:
                keep = sorted(sorted(range(len(rows)), key=lambda i: rows[i][1], reverse=True)[:MAX_SENTENCE_ROWS])
                rows = [rows[i] for i in keep]
                sub = (f"The {MAX_SENTENCE_ROWS} sentences with the strongest signal, in reading order "
                       f"(out of {len(res['sentences']):,})")
            st.markdown(ui.section("🧩", "Sentence by sentence", sub), unsafe_allow_html=True)
            st.markdown(ui.sentence_rows(rows, threshold), unsafe_allow_html=True)

        if res["weights"]:
            st.markdown(ui.section("🔍", "Why did the model decide this?",
                                   "Red words pushed the score toward stress, blue words away. Hover for weights."),
                        unsafe_allow_html=True)
            if res.get("long"):
                st.caption("For long texts the word-level explanation covers the part with the strongest stress "
                           "signal, shown below.")
            st.markdown(highlight_html(res.get("focus") or res["text"], res["weights"]), unsafe_allow_html=True)
            toward, away, _ = top_words(res["weights"])
            st.markdown("")
            w1, w2 = st.columns(2, gap="medium")
            w1.markdown(f'<div class="card"><b>⬆️ Toward stress</b><div style="height:.5rem"></div>'
                        f'{ui.word_pills(toward, "up")}</div>', unsafe_allow_html=True)
            w2.markdown(f'<div class="card"><b>⬇️ Away from stress</b><div style="height:.5rem"></div>'
                        f'{ui.word_pills(away, "down")}</div>', unsafe_allow_html=True)
        elif explain is False:
            st.caption("Turn on the explanation toggle and analyze again to see which words mattered.")

        if flagged or crisis:
            coach_suggestions(risk, res["text"], "analyze")

        st.markdown("")
        actions = st.container(key="report_actions")
        b1, b2 = actions.columns(2, gap="small", vertical_alignment="center")
        country = st.session_state.get("country", "Bangladesh")
        pdf_key = (threshold, country)
        if res.get("pdf_key") != pdf_key:
            try:
                res["pdf"] = build_pdf_report(
                    res["text"], risk, threshold, res["weights"], res["sentences"], crisis,
                    country=country, metrics=meta, excerpt=res.get("focus") if res.get("long") else None,
                )
            except Exception:  # never block the user: fall back to the plain-text report
                res["pdf"] = None
            res["pdf_key"] = pdf_key
        if res["pdf"]:
            b1.download_button(
                "📄 Download PDF report", res["pdf"], file_name="MindScan_report.pdf",
                mime="application/pdf", width="stretch", type="primary",
            )
        else:
            b1.download_button(
                "📥 Download report",
                build_report(res["text"], risk, threshold, res["weights"], res["sentences"], crisis),
                file_name="mindscan_report.txt", mime="text/plain", width="stretch", type="primary",
            )
        if b2.button("📔 Save to my mood journal", width="stretch", disabled=res.get("saved", False)):
            save_to_journal(res["text"], risk)
            res["saved"] = True
            st.toast("Saved to your journal. Open the Mood journal tab to see your trend.")
            st.rerun()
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
# Tab: Smart check-in
# --------------------------------------------------------------------------- #
def _score_text(text: str) -> float | None:
    """BERT stress score for a typed answer (None for very short answers)."""
    if len(text.split()) < 3:
        return None
    try:
        return get_model().risk_score(text)
    except Exception:
        return None


def _ci_start(post: str):
    model = get_model()
    with st.spinner("Reading your post and preparing your questions…"):
        risk = model.risk_score(post)
        sents = split_sentences(post)
        sent_scores = list(zip(sents, model.predict_proba(sents)[:, 1].tolist())) if len(sents) > 1 else []
    crisis = detect_crisis_language(post)
    questions = checkin.build_questions(post, risk, sent_scores)
    if crisis:
        opener = ("Before anything else: some of what you wrote sounds really painful, and **your safety matters "
                  "most**. Please reach out to one of the helplines below or someone you trust. If you'd like, we can "
                  "still go through a few questions together.")
    elif risk >= 0.65:
        opener = "Thank you for sharing that. It sounds like a lot is going on. Let's look at it together, one question at a time."
    elif risk >= 0.35:
        opener = "Thanks for sharing. I'd like to understand a bit more with a few quick questions."
    else:
        opener = "Thanks for sharing. You sound fairly steady. A few quick questions will help me get the full picture."
    msgs = [{"role": "user", "text": post},
            {"role": "assistant", "text": opener, "panel": "strong" if crisis else None},
            {"role": "assistant", "text": questions[0]["text"]}]
    st.session_state.checkin = {"post": post, "post_risk": risk, "crisis": crisis, "questions": questions,
                                "answers": [], "msgs": msgs, "result": None, "saved": False}


def _ci_answer(answer: str):
    ci = st.session_state.checkin
    q = ci["questions"][len(ci["answers"])]
    is_option = any(answer.strip().lower() == label.lower() for label, _ in q["options"])
    scored = checkin.score_answer(q, answer, None if is_option else _score_text(answer))
    ci["answers"].append(scored)
    ci["msgs"].append({"role": "user", "text": answer})
    ci["msgs"].append({"role": "assistant", "text": checkin.reaction(scored, len(ci["answers"]), open_answer=not is_option),
                       "panel": "strong" if scored["crisis"] else None})
    if len(ci["answers"]) < len(ci["questions"]):
        ci["msgs"].append({"role": "assistant", "text": ci["questions"][len(ci["answers"])]["text"]})
    else:
        ci["result"] = checkin.combine(ci["post_risk"], ci["answers"])
        ci["msgs"].append({"role": "assistant", "text": "That's all my questions. Thank you for taking a moment to "
                           "check in with yourself. Here is what I noticed. 👇"})


with tab_checkin:
    st.markdown(ui.section("💬", "Smart check-in",
                           "Share what's on your mind. MindScan asks a few questions about it, then reads your stress "
                           "level from your post and your answers."),
                unsafe_allow_html=True)
    ci = st.session_state.get("checkin")

    if not ci:
        st.markdown(
            '<div class="notice"><span style="font-size:1.1rem;color:#d9b866">🔒</span><div><b>Private.</b> Your post '
            "and answers stay in this browser tab and are never stored. The questions are generated from what you write: "
            "the topics you mention, the words you use and the sentence with the strongest stress signal.</div></div>",
            unsafe_allow_html=True,
        )
        with st.expander("🎙️ Speak instead of typing"):
            st.caption("Record up to 60 seconds in English. The text appears in the box below.")
            voice_to_text(st.audio_input("Record post", key="checkin_audio", label_visibility="collapsed"),
                          "checkin_audio_sig", "checkin_text")
        post = st.text_area("Your post", key="checkin_text", height=150, max_chars=MAX_CHARS,
                            label_visibility="collapsed",
                            placeholder="e.g. My exams start next week and I can't focus. My parents keep asking about "
                                        "my results and I feel like I'm letting everyone down…")
        if st.button("💬 Start my check-in", type="primary"):
            if len(post.split()) < 4:
                st.warning("Write at least a sentence so the questions can be about your situation.")
            else:
                _ci_start(post[:MAX_CHARS])
                st.rerun()
    else:
        total = len(ci["questions"])
        for m in ci["msgs"]:
            with st.chat_message(m["role"], avatar="💬" if m["role"] == "assistant" else "🙂"):
                st.markdown(m["text"])
                if m.get("panel") == "strong":
                    support_card(strong=True)

        if ci["result"] is None:
            i = len(ci["answers"])
            q = ci["questions"][i]
            st.markdown(ui.checkin_progress(i, total), unsafe_allow_html=True)
            if q["options"]:
                st.caption("Tap an answer, or type your own below.")
                opts = st.columns(len(q["options"]), gap="small")
                for col, (label, _score) in zip(opts, q["options"]):
                    if col.button(label, key=f"ci_opt_{i}_{label}", width="stretch"):
                        _ci_answer(label)
                        st.rerun()
            with st.expander("🎙️ Answer by voice"):
                voice_to_text(st.audio_input("Record answer", key=f"ci_audio_{i}", label_visibility="collapsed"),
                              f"ci_audio_sig_{i}", "ci_voice_answer")
            spoken = st.session_state.pop("ci_voice_answer", None)
            typed = st.chat_input(q.get("hint") or "Type your answer…", key="ci_input")
            if spoken or typed:
                _ci_answer((spoken or typed)[:MAX_CHARS])
                st.rerun()
            if st.button("↺ Start over", key="ci_restart_mid"):
                st.session_state.checkin = None
                st.rerun()
        else:
            res = ci["result"]
            st.markdown(ui.checkin_progress(total, total), unsafe_allow_html=True)
            safety_response(res["overall"], res["crisis"] or ci["crisis"], threshold)
            st.markdown(ui.section("🎯", "Your check-in result"), unsafe_allow_html=True)
            r1, r2 = st.columns([1, 1.15], gap="large")
            with r1:
                st.markdown(ui.checkin_result_card(res["overall"], res["level"], res["post"], res["answers"],
                                                   threshold), unsafe_allow_html=True)
            with r2:
                prof = res["profile"]
                if prof:
                    names = list(prof)
                    vals = [prof[n] * 100 for n in names]
                    figp = go.Figure(go.Bar(
                        x=vals, y=names, orientation="h", text=[f"{v:.0f}%" for v in vals], textposition="outside",
                        marker=dict(color=[ui.ROSE if v >= threshold * 100 else ui.TEAL for v in vals],
                                    line=dict(width=0)),
                        hovertemplate="%{y}: %{x:.0f}%<extra></extra>",
                    ))
                    figp.add_vline(x=threshold * 100, line_dash="dot", line_color=ui.GOLD_LIGHT)
                    figp.update_layout(title="Where the stress shows up", xaxis=dict(range=[0, 112], ticksuffix="%"),
                                       yaxis=dict(autorange="reversed", automargin=True),
                                       margin=dict(l=130, r=20, t=50, b=55), showlegend=False)
                    chart(figp, 330)
            st.markdown(ui.section("🔎", "What I noticed"), unsafe_allow_html=True)
            st.markdown("".join(ui.insight(t) for t in res["insights"]), unsafe_allow_html=True)
            if res["overall"] >= threshold or res["crisis"] or ci["crisis"]:
                coach_suggestions(res["overall"], ci["post"] + " " + " ".join(a["answer"] for a in ci["answers"]),
                                  "checkin")
            st.markdown("")
            k1, k2 = st.columns(2, gap="small")
            if k1.button("📔 Save to my mood journal", key="ci_save", width="stretch", disabled=ci["saved"]):
                save_to_journal("[check-in] " + ci["post"], res["overall"])
                ci["saved"] = True
                st.toast("Saved to your mood journal.")
                st.rerun()
            if k2.button("🔄 Start a new check-in", key="ci_restart", width="stretch"):
                st.session_state.checkin = None
                st.rerun()


# --------------------------------------------------------------------------- #
# Tab: Mood journal
# --------------------------------------------------------------------------- #
with tab_journal:
    st.session_state.setdefault("journal", [])
    st.markdown(ui.section("📔", "Mood journal",
                           "Write a few lines each day. MindScan scores the stress in your words and tracks your trend."),
                unsafe_allow_html=True)
    st.markdown(
        '<div class="notice"><span style="font-size:1.1rem;color:#d9b866">🔒</span><div><b>Your journal stays with '
        "you.</b> Entries live only in this browser tab and are never saved on our server. Use <b>Download backup</b> "
        "to keep them, and <b>Restore</b> to bring them back next time.</div></div>",
        unsafe_allow_html=True,
    )

    with st.expander("🎙️ Dictate your entry"):
        st.caption("Record up to 60 seconds in English. The text appears in the box below.")
        voice_to_text(st.audio_input("Record entry", key="journal_audio", label_visibility="collapsed"),
                      "journal_audio_sig", "journal_text")

    with st.form("journal_form", clear_on_submit=True, border=False):
        mood = st.select_slider("How are you feeling today?", options=list(journal.MOODS),
                                format_func=journal.MOODS.get, value=3)
        jtext = st.text_area("What's on your mind?", key="journal_text", height=140, max_chars=MAX_CHARS,
                             placeholder="Today I felt… because…")
        saved = st.form_submit_button("✨ Save entry", type="primary")
    if saved:
        if not jtext.strip():
            st.warning("Write a few words first.")
        else:
            with st.spinner("Scoring your entry…"):
                jr = get_model().risk_score(jtext)
            save_to_journal(jtext, jr, mood)
            st.session_state.last_journal = {"text": jtext, "risk": jr, "crisis": detect_crisis_language(jtext)}
            st.success(f"Saved. Stress signal in this entry: **{jr * 100:.0f}%**")

    last = st.session_state.get("last_journal")
    if last:
        safety_response(last["risk"], last["crisis"], threshold)
        if last["risk"] >= threshold or last["crisis"]:
            with st.expander("🧘 What might help right now", expanded=bool(last["crisis"])):
                for tech in coach.plan_for(last["risk"], last["text"])[:2]:
                    st.markdown(ui.technique_card(coach.TECHNIQUES[tech]), unsafe_allow_html=True)

    entries = st.session_state.journal
    st.markdown(ui.section("📈", "Your trend", "Average stress and mood over time"), unsafe_allow_html=True)
    if not entries:
        st.markdown('<div class="empty"><div class="big">🌱</div><b>No entries yet</b><br>Write your first entry '
                    "above, restore a backup, or load demo data to see how the charts work.</div>",
                    unsafe_allow_html=True)
    else:
        sm = journal.summary(entries)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Entries", sm["entries"])
        m2.metric("Avg stress · 7 days", "—" if sm["avg7"] is None else f"{sm['avg7'] * 100:.0f}%",
                  None if sm["change"] is None else f"{sm['change'] * 100:+.0f} pts vs last week",
                  delta_color="inverse")
        m3.metric("Avg mood · 7 days", "—" if sm["mood7"] is None else f"{sm['mood7']:.1f} / 5")
        m4.metric("Day streak", f"{sm['streak']} 🔥" if sm["streak"] else "0")

        period = st.segmented_control("View", list(journal.PERIODS), default="Daily", key="journal_period") or "Daily"
        tr = journal.trend(entries, period)
        figj = go.Figure()
        figj.add_hrect(y0=threshold * 100, y1=100, fillcolor="rgba(241,122,140,.06)", line_width=0)
        if period == "Daily" and len(tr) >= 3:
            figj.add_trace(go.Scatter(x=tr["period"], y=tr["stress"] * 100, name="Daily stress", mode="markers",
                                      marker=dict(size=7, color="rgba(243,226,179,.55)"),
                                      hovertemplate="%{x|%d %b %Y}<br>stress %{y:.0f}%<extra></extra>"))
            roll = tr.set_index("period")["stress"].rolling("7D").mean() * 100
            figj.add_trace(go.Scatter(x=roll.index, y=roll.values, name="7-day average", mode="lines",
                                      line=dict(color=ui.GOLD, width=3.5), fill="tozeroy",
                                      fillcolor="rgba(217,184,102,.08)",
                                      hovertemplate="%{x|%d %b %Y}<br>7-day avg %{y:.0f}%<extra></extra>"))
        else:
            figj.add_trace(go.Scatter(x=tr["period"], y=tr["stress"] * 100, name="Stress %", mode="lines+markers",
                                      line=dict(color=ui.GOLD, width=3),
                                      marker=dict(size=9, color=ui.GOLD, line=dict(color="#0d1020", width=2)),
                                      fill="tozeroy", fillcolor="rgba(217,184,102,.08)",
                                      hovertemplate="%{x|%d %b %Y}<br>stress %{y:.0f}%<extra></extra>"))
        if tr["mood"].notna().any():
            figj.add_trace(go.Scatter(x=tr["period"], y=tr["mood"], name="Mood (1–5)", yaxis="y2",
                                      mode="lines", line=dict(color=ui.TEAL, width=2, dash="dot"),
                                      hovertemplate="%{x|%d %b %Y}<br>mood %{y:.1f}/5<extra></extra>"))
        figj.update_layout(
            title=f"{period} stress trend",
            yaxis=dict(title="Stress %", range=[0, 100]),
            yaxis2=dict(title="Mood", overlaying="y", side="right", range=[0.5, 5.5], showgrid=False,
                        tickfont=dict(color=ui.MUTED)),
            legend=dict(orientation="h", y=-0.22), hovermode="x unified",
        )
        chart(figj, 380)

        st.markdown("##### Recent entries")
        for e in reversed(journal.to_frame(entries).tail(10).to_dict("records")):
            mood_lbl = journal.MOODS.get(int(e["mood"])) if pd.notna(e["mood"]) else "—"
            color = ui.ROSE if e["stress"] >= threshold else ui.TEAL
            st.markdown(
                f'<div class="srow" style="grid-template-columns:1fr 64px"><div class="stext">'
                f'<small style="color:#9aa0b4">{pd.Timestamp(e["timestamp"]):%d %b %Y · %H:%M} · {mood_lbl}</small><br>'
                f'{html.escape(e["text"][:220])}{"…" if len(e["text"]) > 220 else ""}</div>'
                f'<div class="sval" style="color:{color}">{e["stress"] * 100:.0f}%</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown(ui.section("💾", "Backup & restore"), unsafe_allow_html=True)
    k1, k2, k3 = st.columns(3, gap="small")
    k1.download_button("⬇️ Download backup", journal.to_csv(entries), "mindscan_journal.csv", "text/csv",
                       width="stretch", disabled=not entries)
    if k2.button("✨ Load demo data", width="stretch"):
        st.session_state.journal = journal.merge(entries, journal.demo_entries())
        st.rerun()
    if k3.button("🗑️ Clear journal", width="stretch", disabled=not entries):
        st.session_state.journal = []
        st.session_state.pop("last_journal", None)
        st.rerun()
    up_j = st.file_uploader("Restore a backup (mindscan_journal.csv)", type=["csv"], key="journal_upload")
    if up_j is not None and st.session_state.get("journal_upload_sig") != (up_j.name, up_j.size):
        try:
            st.session_state.journal = journal.merge(entries, journal.from_csv(up_j.getvalue()))
            st.session_state.journal_upload_sig = (up_j.name, up_j.size)
            st.success("Journal restored.")
            st.rerun()
        except Exception as e:
            st.error(f"Couldn't restore that file: {e}")


# --------------------------------------------------------------------------- #
# Tab: Coach
# --------------------------------------------------------------------------- #
def _coach_say(msg: str):
    """Add a user message and the coach's reply to the conversation."""
    risk = None
    if len(msg.split()) >= 4:  # score real sentences, not one-word commands
        try:
            risk = get_model().risk_score(msg)
        except Exception:
            risk = None
    r = coach.reply(msg, risk)
    st.session_state.coach_msgs += [{"role": "user", "text": msg},
                                    {"role": "assistant", "text": r["text"], "techniques": r["techniques"],
                                     "crisis": r["crisis"], "risk": risk}]


with tab_coach:
    st.session_state.setdefault("coach_msgs", [])
    st.markdown(ui.section("🧘", "Your wellbeing coach",
                           "Quick exercises for stressful moments: breathing, grounding, meditation and sleep"),
                unsafe_allow_html=True)
    st.markdown('<div class="coach-note">The coach is a rule-based self-help guide built into MindScan. It is not a '
                "therapist and doesn't replace professional care. It never sends your messages anywhere.</div>",
                unsafe_allow_html=True)
    st.markdown("")
    quick = [("🌬️ Breathing", "breathing"), ("🌱 Grounding", "grounding"), ("🧘 Meditation", "meditation"),
             ("😴 Sleep", "sleep"), ("📚 Exam / work", "study_work"), ("🤝 Talk to someone", "connect")]
    qcols = st.columns(3)
    for i, (label, tech) in enumerate(quick):
        if qcols[i % 3].button(label, key=f"coach_q_{tech}", width="stretch"):
            st.session_state.coach_msgs += [
                {"role": "user", "text": label.split(" ", 1)[1]},
                {"role": "assistant", "text": f"Let's do it: **{coach.TECHNIQUES[tech]['title']}**.",
                 "techniques": [tech], "crisis": [], "risk": None},
            ]

    if not st.session_state.coach_msgs:
        last_risk = (st.session_state.get("result") or {}).get("risk")
        hello = "Hi, I'm here to help you slow down for a moment. How are you feeling right now?"
        if last_risk is not None and last_risk >= threshold:
            hello = ("Your last analysis showed a high stress signal. Want to try a 2-minute breathing exercise? "
                     "Tap 🌬️ Breathing above, or tell me what's going on.")
        with st.chat_message("assistant", avatar="🧘"):
            st.markdown(hello)

    for i, m in enumerate(st.session_state.coach_msgs):
        with st.chat_message(m["role"], avatar="🧘" if m["role"] == "assistant" else "🙂"):
            st.markdown(m["text"])
            if m["role"] == "assistant":
                if m.get("crisis"):
                    support_card(strong=True)
                elif m.get("risk") is not None and m["risk"] >= HIGH_RISK:
                    support_card(strong=False, reason=f"stress score {m['risk'] * 100:.0f}%")
                for tech in m.get("techniques", []):
                    st.markdown(ui.technique_card(coach.TECHNIQUES[tech]), unsafe_allow_html=True)
                    if tech == "breathing":
                        st.markdown(ui.breathing_widget(), unsafe_allow_html=True)

    msg = st.chat_input("Tell the coach how you feel…", key="coach_input")
    if msg:
        _coach_say(msg[:MAX_CHARS])
        st.rerun()
    if st.session_state.coach_msgs and st.button("↺ Start a new conversation"):
        st.session_state.coach_msgs = []
        st.rerun()


# --------------------------------------------------------------------------- #
# Tab: Batch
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
# Tab: Performance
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
            texttemplate="%{text}", textfont={"size": 20, "family": "Manrope, system-ui, sans-serif", "color": "#f5f1e6"}, xgap=6, ygap=6,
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
# Tab: About
# --------------------------------------------------------------------------- #
with tab_about:
    left, right = st.columns([1.25, 1], gap="large")
    with left:
        st.markdown(ui.section("⚙️", "How it works", "From your words to an explained score, step by step"),
                    unsafe_allow_html=True)
        st.markdown(
            ui.step(1, "You write", "Any text: a journal entry, a post or a message.")
            + ui.step(2, "Tokenize", "BERT's WordPiece tokenizer splits it into up to 128 sub-word tokens.")
            + ui.step(3, "Classify", "A <code>bert-base-uncased</code> model fine-tuned on Dreaddit outputs the "
                      "probability that the text expresses stress.")
            + ui.step(4, "Explain", "LIME hides words at random, re-scores ~150 variations and fits a simple model "
                      "to see how much each word moved the score.")
            + ui.step(5, "Safety net", "A separate rule-based check looks for crisis language and always shows "
                      "tap-to-call helplines, whatever the model says. Very high stress scores show them too.")
            + ui.step(6, "Coach & journal", "A built-in, rule-based coach suggests breathing, grounding, meditation and "
                      "sleep techniques. The mood journal tracks your stress trend; entries stay in your browser.")
            + ui.step(7, "Voice", "Speak instead of typing: your recording is transcribed by OpenAI's Whisper "
                      "(tiny English model) running inside the app, then analysed like typed text.")
            + ui.step(8, "Smart check-in", "After you share a post, MindScan asks five questions built from your own "
                      "words and topics. Tap answers have fixed scores, typed answers are scored by BERT, and the "
                      "result blends your post (35%) with your answers (65%)."),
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
                    ["PyTorch", "🤗 Transformers", "BERT", "Whisper", "LIME", "Streamlit", "Plotly", "Hugging Face Hub",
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
    """<div class="footer">
<span class="brand">MindScan</span>
<div class="who">Designed, engineered &amp; deployed by <b>Khalid Ibn Zaman</b></div>
<div class="tag">An end-to-end explainable-AI project: from fine-tuning a BERT language model on real-world data to
shipping a transparent, privacy-first web application.</div>
<div class="links"><a href="https://github.com/ibnzamankhalid/mental-health-risk-detector" target="_blank">GitHub</a>·
<a href="https://huggingface.co/khalid2847/mindscan-bert-dreaddit" target="_blank">Model on Hugging Face</a></div>
<div style="margin-top:.9rem">Not a substitute for professional help. In an emergency call <b>999</b> (Bangladesh) or your
local emergency number.</div>
</div>""",
    unsafe_allow_html=True,
)
