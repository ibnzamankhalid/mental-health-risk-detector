"""Visual design system: CSS, HTML components and a Plotly template."""

from __future__ import annotations

import html

import plotly.graph_objects as go
import plotly.io as pio

# Calm-but-lively palette
INDIGO = "#5b5bd6"
VIOLET = "#8b5cf6"
TEAL = "#0ea5a4"
ROSE = "#e11d48"
AMBER = "#f59e0b"
INK = "#1e1b4b"
MUTED = "#64748b"
SERIES = [INDIGO, TEAL, ROSE, AMBER, VIOLET, "#0284c7"]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stApp, .stMarkdown, button, input, textarea, select {
  font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif !important;
}
.stApp {
  background:
    radial-gradient(1200px 600px at 0% -10%, rgba(139,92,246,.14), transparent 60%),
    radial-gradient(900px 500px at 100% 0%, rgba(14,165,164,.12), transparent 55%),
    linear-gradient(180deg, #f8f7ff 0%, #f4f7fb 100%);
}
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2rem; max-width: 1180px; }
h1, h2, h3, h4 { color: #1e1b4b; letter-spacing: -0.02em; }

/* ---------- Hero ---------- */
.hero {
  position: relative; overflow: hidden; border-radius: 28px; padding: 2.6rem 2.6rem 2.2rem;
  color: #fff; margin-bottom: 1.4rem;
  background: linear-gradient(120deg, #4338ca 0%, #6d28d9 45%, #0f766e 100%);
  background-size: 200% 200%; animation: shift 14s ease infinite;
  box-shadow: 0 24px 60px -20px rgba(67,56,202,.55);
}
@keyframes shift { 0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%} }
.hero .blob { position:absolute; border-radius:50%; filter: blur(8px); opacity:.35; animation: float 10s ease-in-out infinite; }
.hero .b1 { width:260px; height:260px; right:-60px; top:-80px; background: radial-gradient(circle, #f0abfc, transparent 70%); }
.hero .b2 { width:220px; height:220px; right:180px; bottom:-120px; background: radial-gradient(circle, #5eead4, transparent 70%); animation-delay: -4s; }
@keyframes float { 0%,100%{transform:translateY(0)} 50%{transform:translateY(18px)} }
.hero .eyebrow { display:inline-flex; gap:.4rem; align-items:center; font-size:.8rem; font-weight:600;
  letter-spacing:.08em; text-transform:uppercase; background:rgba(255,255,255,.16);
  border:1px solid rgba(255,255,255,.25); padding:.35rem .8rem; border-radius:999px; backdrop-filter: blur(6px); }
.hero h1 { color:#fff; font-size:3rem; font-weight:800; line-height:1.05; margin:.9rem 0 .6rem; }
.hero h1 span { background: linear-gradient(90deg,#fde68a,#f9a8d4,#a5f3fc); -webkit-background-clip:text;
  background-clip:text; color:transparent; }
.hero p.lead { font-size:1.12rem; max-width:640px; opacity:.92; margin:0 0 1.5rem; }
.hero .stats { display:flex; flex-wrap:wrap; gap:.8rem; }
.hero .stat { background:rgba(255,255,255,.13); border:1px solid rgba(255,255,255,.22); border-radius:16px;
  padding:.7rem 1.1rem; min-width:120px; backdrop-filter: blur(6px); }
.hero .stat b { display:block; font-size:1.45rem; font-weight:800; }
.hero .stat small { opacity:.85; font-size:.78rem; }

/* ---------- Notice ---------- */
.notice { display:flex; gap:.8rem; align-items:flex-start; background:#fff; border:1px solid #e0e7ff;
  border-left:5px solid #6366f1; border-radius:16px; padding:.9rem 1.1rem; color:#334155;
  box-shadow:0 6px 20px -12px rgba(30,27,75,.25); margin-bottom:1.2rem; font-size:.95rem; }

/* ---------- Tabs ---------- */
div[data-testid="stTabs"] [role="tablist"], div[data-baseweb="tab-list"] { gap:.4rem; background:rgba(255,255,255,.8);
  padding:.4rem; border-radius:16px; border:1px solid #e9e7fb; box-shadow:0 6px 20px -14px rgba(30,27,75,.3);
  border-bottom:1px solid #e9e7fb !important; }
div[data-testid="stTabs"] [role="tab"], button[data-baseweb="tab"] { border-radius:12px !important;
  padding:.55rem 1.1rem !important; transition: all .2s ease; border:none !important; }
div[data-testid="stTabs"] [role="tab"] * { font-weight:600 !important; color:#475569 !important; font-size:.95rem !important; }
div[data-testid="stTabs"] [role="tab"]:hover { background:#f1f0ff !important; }
div[data-testid="stTabs"] [role="tab"][aria-selected="true"] { background:linear-gradient(120deg,#4f46e5,#7c3aed) !important;
  box-shadow:0 8px 18px -8px rgba(79,70,229,.7); }
div[data-testid="stTabs"] [role="tab"][aria-selected="true"] * { color:#fff !important; }
div[data-testid="stTabs"] [role="tab"]::after, div[data-testid="stTabs"] [role="tab"]::before { display:none !important; }
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] { display:none; }

/* ---------- Inputs & buttons ---------- */
.stTextArea textarea { border-radius:18px !important; border:1.5px solid #e2e8f0 !important; background:#fff !important;
  font-size:1.02rem !important; padding:1rem 1.1rem !important; box-shadow:0 8px 24px -18px rgba(30,27,75,.4); }
.stTextArea textarea:focus { border-color:#818cf8 !important; box-shadow:0 0 0 4px rgba(129,140,248,.2) !important; }
.stButton > button, .stDownloadButton > button { border-radius:14px; font-weight:600; border:1.5px solid #e0e7ff;
  background:#fff; color:#312e81; transition: all .18s ease; }
.stButton > button:hover, .stDownloadButton > button:hover { transform: translateY(-2px); border-color:#a5b4fc;
  box-shadow:0 10px 22px -12px rgba(79,70,229,.55); color:#4338ca; }
.stButton > button[kind="primary"] { background:linear-gradient(120deg,#4f46e5,#7c3aed); color:#fff; border:none;
  padding:.7rem 1rem; box-shadow:0 12px 26px -12px rgba(79,70,229,.8); }
.stButton > button[kind="primary"]:hover { color:#fff; filter:brightness(1.07); }

/* ---------- Cards ---------- */
.card { background:#fff; border:1px solid #eef0f6; border-radius:22px; padding:1.3rem 1.4rem;
  box-shadow:0 14px 40px -26px rgba(30,27,75,.45); height:100%; }
.section-title { display:flex; align-items:center; gap:.6rem; margin:1.6rem 0 .8rem; }
.section-title .icon { width:38px; height:38px; border-radius:12px; display:grid; place-items:center; font-size:1.15rem;
  background:linear-gradient(135deg,#eef2ff,#f5f3ff); border:1px solid #e0e7ff; }
.section-title h3 { margin:0; font-size:1.25rem; }
.section-title p { margin:0; color:#64748b; font-size:.9rem; }

.result { border-radius:24px; padding:1.5rem 1.6rem; color:#fff; position:relative; overflow:hidden;
  box-shadow:0 22px 50px -24px rgba(30,27,75,.6); }
.result.risk { background:linear-gradient(135deg,#be123c,#e11d48 50%,#f97316); }
.result.ok { background:linear-gradient(135deg,#0f766e,#0ea5a4 55%,#22c55e); }
.result .score { font-size:3.4rem; font-weight:800; line-height:1; margin:.4rem 0; }
.result .chip { display:inline-block; background:rgba(255,255,255,.2); border:1px solid rgba(255,255,255,.35);
  padding:.25rem .7rem; border-radius:999px; font-size:.8rem; font-weight:600; margin-right:.35rem; }
.result p { margin:.6rem 0 0; opacity:.95; }
.meter { height:10px; border-radius:999px; background:rgba(255,255,255,.25); margin-top:1rem; position:relative; }
.meter > i { position:absolute; left:0; top:0; bottom:0; border-radius:999px; background:#fff; }
.meter > em { position:absolute; top:-5px; width:3px; height:20px; background:#1e1b4b; border-radius:2px; }

.support { border-radius:20px; padding:1.1rem 1.3rem; margin:.4rem 0 1rem; color:#4c0519;
  background:linear-gradient(135deg,#fff1f2,#fdf2f8); border:1px solid #fecdd3; }
.support b.t { font-size:1.05rem; }
.support ul { margin:.4rem 0 0 1rem; padding:0; }
.support a { color:#be123c; font-weight:600; }

.feature { background:#fff; border:1px solid #eef0f6; border-radius:20px; padding:1.1rem 1.2rem; height:100%;
  transition: all .2s ease; box-shadow:0 10px 30px -24px rgba(30,27,75,.45); }
.feature:hover { transform: translateY(-4px); box-shadow:0 18px 40px -22px rgba(79,70,229,.45); border-color:#e0e7ff; }
.feature .ico { font-size:1.5rem; width:46px; height:46px; display:grid; place-items:center; border-radius:14px; margin-bottom:.6rem; }
.feature h4 { margin:.1rem 0 .3rem; font-size:1.02rem; }
.feature p { margin:0; color:#64748b; font-size:.9rem; }

.step { display:flex; gap:1rem; align-items:flex-start; background:#fff; border:1px solid #eef0f6; border-radius:18px;
  padding:1rem 1.2rem; margin-bottom:.7rem; box-shadow:0 10px 28px -24px rgba(30,27,75,.45); }
.step .n { flex:0 0 40px; height:40px; border-radius:12px; display:grid; place-items:center; color:#fff; font-weight:800;
  background:linear-gradient(135deg,#4f46e5,#7c3aed); }
.step h4 { margin:0 0 .2rem; font-size:1rem; }
.step p { margin:0; color:#64748b; font-size:.92rem; }

.pill { display:inline-block; padding:.3rem .8rem; border-radius:999px; font-size:.82rem; font-weight:600;
  background:#eef2ff; color:#4338ca; border:1px solid #e0e7ff; margin:0 .35rem .4rem 0; }

.words { display:flex; flex-wrap:wrap; gap:.35rem; }
.words span { padding:.25rem .65rem; border-radius:999px; font-size:.85rem; font-weight:600; }
.words.up span { background:#ffe4e6; color:#9f1239; }
.words.down span { background:#e0f2fe; color:#075985; }

.empty { text-align:center; padding:2.2rem 1rem; border:2px dashed #e0e7ff; border-radius:22px; color:#64748b;
  background:rgba(255,255,255,.6); }
.empty .big { font-size:2.4rem; }

div[data-testid="stMetric"] { background:#fff; border:1px solid #eef0f6; border-radius:18px; padding:.9rem 1.1rem;
  box-shadow:0 10px 30px -24px rgba(30,27,75,.45); }
div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] * { font-weight:800; color:#1e1b4b; font-size:1.7rem !important; }
div[data-testid="stPlotlyChart"] { background:#fff; border:1px solid #eef0f6; border-radius:20px; padding:.4rem .6rem;
  box-shadow:0 10px 30px -24px rgba(30,27,75,.45); }
div[data-testid="stFileUploader"] section { border-radius:18px; border:2px dashed #c7d2fe; background:#fff; }

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] { background: linear-gradient(180deg,#1e1b4b 0%,#312e81 60%,#134e4a 100%); }
section[data-testid="stSidebar"] * { color:#e0e7ff; }
section[data-testid="stSidebar"] a { color:#a5f3fc !important; }
section[data-testid="stSidebar"] .sb-brand { display:flex; align-items:center; gap:.6rem; font-size:1.35rem; font-weight:800; color:#fff; }
section[data-testid="stSidebar"] .sb-brand .logo { width:40px; height:40px; border-radius:12px; display:grid; place-items:center;
  background:linear-gradient(135deg,#818cf8,#2dd4bf); }
section[data-testid="stSidebar"] .sb-card { background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.14);
  border-radius:16px; padding:.9rem 1rem; margin:.6rem 0; font-size:.9rem; }
section[data-testid="stSidebar"] .sb-card.sos { background:rgba(244,63,94,.16); border-color:rgba(251,113,133,.4); }
section[data-testid="stSidebar"] details { background:rgba(255,255,255,.06); border-color:rgba(255,255,255,.14) !important; border-radius:14px; }

.footer { text-align:center; color:#64748b; font-size:.85rem; margin-top:2.5rem; padding:1.4rem; border-top:1px solid #e2e8f0; }
.footer b { color:#4338ca; }
</style>
"""


def section(icon: str, title: str, subtitle: str = "") -> str:
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    return f'<div class="section-title"><div class="icon">{icon}</div><div><h3>{title}</h3>{sub}</div></div>'


def feature(icon: str, title: str, text: str, tint: str) -> str:
    return (f'<div class="feature"><div class="ico" style="background:{tint}">{icon}</div>'
            f"<h4>{title}</h4><p>{text}</p></div>")


def step(n: int, title: str, text: str) -> str:
    return f'<div class="step"><div class="n">{n}</div><div><h4>{title}</h4><p>{text}</p></div></div>'


def word_pills(words, kind: str) -> str:
    if not words:
        return '<span style="color:#94a3b8">none</span>'
    return f'<div class="words {kind}">' + "".join(f"<span>{html.escape(w)}</span>" for w, _ in words) + "</div>"


def result_card(risk: float, threshold: float) -> str:
    flagged = risk >= threshold
    band = "High" if risk >= 0.8 else "Moderate" if risk >= 0.5 else "Low"
    title = "Elevated stress signal" if flagged else "No elevated stress signal"
    msg = ("The language here looks a lot like posts people labelled as stressed."
           if flagged else "The language here doesn't look like the stressed posts the model learned from.")
    return f"""
<div class="result {'risk' if flagged else 'ok'}">
  <span class="chip">{'⚠️' if flagged else '✅'} {title}</span><span class="chip">{band} confidence</span>
  <div class="score">{risk * 100:.1f}%</div>
  <div style="opacity:.9">stress probability · threshold {threshold * 100:.0f}%</div>
  <div class="meter"><i style="width:{risk * 100:.1f}%"></i><em style="left:calc({threshold * 100:.1f}% - 1px)"></em></div>
  <p>{msg} It reflects wording, not a person's mental state.</p>
</div>"""


def register_plotly_template() -> None:
    t = go.layout.Template()
    t.layout = go.Layout(
        font=dict(family="Plus Jakarta Sans, system-ui, sans-serif", color="#334155", size=13),
        title=dict(font=dict(size=16, color=INK), x=0.02, xanchor="left"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=SERIES,
        xaxis=dict(gridcolor="#eef0f6", zerolinecolor="#e2e8f0", linecolor="#e2e8f0", automargin=True),
        yaxis=dict(gridcolor="#eef0f6", zerolinecolor="#e2e8f0", linecolor="#e2e8f0", automargin=True),
        hoverlabel=dict(bgcolor="#1e1b4b", font=dict(color="#fff", family="Plus Jakarta Sans")),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=20, r=20, t=56, b=48),
    )
    pio.templates["mindscan"] = t
    pio.templates.default = "mindscan"
