"""Visual design system: a calm, premium "midnight & champagne gold" theme."""

from __future__ import annotations

import html
import re

import plotly.graph_objects as go
import plotly.io as pio

# Midnight & champagne-gold palette
GOLD = "#d9b866"
GOLD_LIGHT = "#f3e2b3"
TEAL = "#5fd3c4"
ROSE = "#f17a8c"
AMBER = "#e8b04a"
VIOLET = "#a99cf5"
INDIGO = GOLD  # primary series colour
INK = "#f5f1e6"  # ivory text
MUTED = "#9aa0b4"
SURFACE = "#141828"
GRID = "rgba(255,255,255,.06)"
SERIES = [GOLD, TEAL, ROSE, VIOLET, AMBER, "#7dd3fc"]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500;1,600&family=Manrope:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"], .stApp, .stMarkdown, button, input, textarea, select, label, p, li {
  font-family: 'Manrope', system-ui, -apple-system, 'Segoe UI', sans-serif !important;
}
.material-symbols-rounded, [data-testid="stIconMaterial"] { font-family: 'Material Symbols Rounded' !important; }

.stApp {
  color: #e8e6f0;
  background:
    radial-gradient(900px 520px at 8% -8%, rgba(217,184,102,.13), transparent 60%),
    radial-gradient(800px 500px at 100% 10%, rgba(95,211,196,.08), transparent 55%),
    radial-gradient(700px 600px at 50% 120%, rgba(169,156,245,.10), transparent 60%),
    linear-gradient(180deg, #0a0c16 0%, #0d1020 55%, #0a0c16 100%);
  background-attachment: fixed;
}
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2.2rem; max-width: 1180px; }
h1, h2, h3, h4 { color: #f5f1e6; }

.gold-text { background: linear-gradient(100deg,#b8913a 0%,#f3e2b3 45%,#d9b866 60%,#b8913a 100%);
  background-size: 200% auto; -webkit-background-clip:text; background-clip:text; color:transparent;
  animation: shine 8s linear infinite; }
@keyframes shine { to { background-position: 200% center; } }

/* ---------- Hero ---------- */
.hero { position: relative; overflow: hidden; border-radius: 30px; padding: 3rem 3rem 2.5rem; margin-bottom: 1.4rem;
  background:
    radial-gradient(600px 300px at 85% 0%, rgba(217,184,102,.22), transparent 65%),
    radial-gradient(500px 300px at 0% 100%, rgba(95,211,196,.12), transparent 60%),
    linear-gradient(140deg, #161a2e 0%, #10132a 55%, #0d1f24 100%);
  border: 1px solid rgba(217,184,102,.28);
  box-shadow: 0 30px 80px -30px rgba(0,0,0,.8), inset 0 1px 0 rgba(255,255,255,.06); }
.hero::before { content:""; position:absolute; inset:0; pointer-events:none; opacity:.5;
  background-image: radial-gradient(rgba(243,226,179,.35) 1px, transparent 1px); background-size: 26px 26px;
  mask-image: linear-gradient(120deg, transparent 40%, #000 100%);
  -webkit-mask-image: linear-gradient(120deg, transparent 40%, #000 100%); }
.hero .orb { position:absolute; border-radius:50%; filter: blur(40px); opacity:.45; animation: float 12s ease-in-out infinite; }
.hero .o1 { width:280px; height:280px; right:-40px; top:-90px; background: radial-gradient(circle,#d9b866,transparent 70%); }
.hero .o2 { width:240px; height:240px; right:260px; bottom:-150px; background: radial-gradient(circle,#5fd3c4,transparent 70%);
  animation-delay:-5s; opacity:.25; }
@keyframes float { 0%,100%{transform:translateY(0)} 50%{transform:translateY(16px)} }
.hero .eyebrow { display:inline-flex; gap:.5rem; align-items:center; font-size:.72rem; font-weight:600; letter-spacing:.22em;
  text-transform:uppercase; color:#f3e2b3; border:1px solid rgba(217,184,102,.45); padding:.45rem 1rem; border-radius:999px;
  background: rgba(217,184,102,.08); position:relative; }
.hero h1 { font-family:'Cormorant Garamond', Georgia, serif !important; color:#f5f1e6; font-size:clamp(2.1rem, 7vw, 3.8rem); font-weight:600;
  line-height:1.05; margin:1.1rem 0 .8rem; letter-spacing:-.01em; position:relative;
  word-break:normal !important; overflow-wrap:normal !important; hyphens:none; }
.hero h1 em { font-style: italic; font-family:'Cormorant Garamond', Georgia, serif !important; }
.hero p.lead { font-size:1.06rem; max-width:620px; color:#c9c6d6; font-weight:300; margin:0 0 1.8rem; line-height:1.75; position:relative; }
.hero .stats { display:flex; flex-wrap:wrap; gap:0; border-top:1px solid rgba(217,184,102,.22); padding-top:1.3rem; position:relative; }
.hero .stat { padding:0 2rem 0 0; margin-right:2rem; border-right:1px solid rgba(217,184,102,.18); }
.hero .stat:last-child { border-right:none; }
.hero .stat b { display:block; font-family:'Manrope', system-ui, sans-serif !important; font-variant-numeric: tabular-nums lining-nums; letter-spacing:-.01em; font-size:1.9rem; font-weight:700; color:#f3e2b3; line-height:1.1; }
.hero .stat small { color:#9aa0b4; font-size:.7rem; letter-spacing:.16em; text-transform:uppercase; }

/* ---------- Notice ---------- */
.notice { display:flex; gap:.9rem; align-items:flex-start; background:rgba(255,255,255,.03); border:1px solid rgba(255,255,255,.08);
  border-left:3px solid #d9b866; border-radius:16px; padding:1rem 1.2rem; color:#c9c6d6; margin-bottom:1.4rem; font-size:.93rem; }
.notice b { color:#f5f1e6; }

/* ---------- Tabs ---------- */
div[data-testid="stTabs"] [role="tablist"], div[data-baseweb="tab-list"] { gap:.3rem; background:rgba(255,255,255,.03);
  padding:.35rem; border-radius:999px; border:1px solid rgba(217,184,102,.22) !important; width:fit-content; }
div[data-testid="stTabs"] [role="tab"], button[data-baseweb="tab"] { border-radius:999px !important; padding:.55rem 1.3rem !important;
  transition: all .25s ease; border:none !important; }
div[data-testid="stTabs"] [role="tab"] * { font-weight:600 !important; color:#9aa0b4 !important; font-size:.9rem !important; letter-spacing:.02em; }
div[data-testid="stTabs"] [role="tab"]:hover * { color:#f3e2b3 !important; }
div[data-testid="stTabs"] [role="tab"][aria-selected="true"] { background:linear-gradient(120deg,#b8913a,#e6c879 55%,#c9a24e) !important;
  box-shadow:0 8px 24px -10px rgba(217,184,102,.8); }
div[data-testid="stTabs"] [role="tab"][aria-selected="true"] * { color:#14121c !important; }
div[data-testid="stTabs"] [role="tab"]::after, div[data-testid="stTabs"] [role="tab"]::before { display:none !important; }
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] { display:none; }

/* ---------- Inputs & buttons ---------- */
.stTextArea textarea { border-radius:18px !important; border:1px solid rgba(217,184,102,.25) !important;
  background:rgba(255,255,255,.035) !important; color:#f5f1e6 !important; font-size:1.02rem !important;
  padding:1.1rem 1.2rem !important; line-height:1.7 !important; }
.stTextArea textarea::placeholder { color:#6f7590 !important; }
.stTextArea textarea:focus { border-color:#d9b866 !important; box-shadow:0 0 0 4px rgba(217,184,102,.15) !important; }
.stButton > button, .stDownloadButton > button { border-radius:999px; font-weight:600; border:1px solid rgba(217,184,102,.3);
  background:rgba(255,255,255,.03); color:#e8e6f0; transition: all .2s ease; }
.stButton > button:hover, .stDownloadButton > button:hover { border-color:#d9b866; color:#f3e2b3; background:rgba(217,184,102,.08);
  transform: translateY(-2px); box-shadow:0 10px 26px -14px rgba(217,184,102,.7); }
.stButton > button[kind="primary"] { background:linear-gradient(120deg,#b8913a,#e6c879 55%,#c9a24e); color:#14121c; border:none;
  padding:.75rem 1rem; letter-spacing:.03em; box-shadow:0 14px 30px -14px rgba(217,184,102,.9); }
.stButton > button[kind="primary"] *, button[data-testid="stBaseButton-primary"], button[data-testid="stBaseButton-primary"] * { color:#14121c !important; font-weight:700 !important; }
.stButton > button[kind="primary"]:hover { color:#14121c; filter:brightness(1.08); }
/* ALL primary buttons (incl. download buttons, any Streamlit version): solid gold + dark text */
button[data-testid="stBaseButton-primary"], button[kind="primary"],
[data-testid="stDownloadButton"] button[data-testid="stBaseButton-primary"],
.stDownloadButton button[kind="primary"] {
  background:linear-gradient(120deg,#c99a2e 0%,#f3d98b 50%,#d4a640 100%) !important; background-color:#d9b866 !important;
  color:#14121c !important; border:1px solid #f3e2b3 !important; opacity:1 !important; }
button[data-testid="stBaseButton-primary"] *, button[kind="primary"] * { color:#14121c !important; opacity:1 !important; }
button[data-testid="stBaseButton-primary"]:hover, button[kind="primary"]:hover { filter:brightness(1.1); color:#14121c !important; }
/* Report actions under a result (Download PDF + Save to journal): a matched pair, same size and shape */
.st-key-report_actions [data-testid="stDownloadButton"], .st-key-report_actions .stButton,
.st-key-report_actions [data-testid="stDownloadButton"] > div, .st-key-report_actions .stButton > div { width:100% !important; }
.st-key-report_actions button {
  width:100% !important; min-height:3.3rem !important; padding:.55rem 1.2rem !important; border-radius:999px !important;
  border-width:1.5px !important; border-style:solid !important; transform:none; transition:all .18s ease !important;
  box-shadow:0 10px 24px -16px rgba(217,184,102,.9) !important; }
.st-key-report_actions button p, .st-key-report_actions button span { font-size:1rem !important; font-weight:700 !important;
  letter-spacing:.01em; }
.st-key-report_actions button[kind="secondary"], .st-key-report_actions button[data-testid="stBaseButton-secondary"] {
  background:rgba(217,184,102,.13) !important; border-color:#d9b866 !important; color:#f3e2b3 !important; }
.st-key-report_actions button[kind="secondary"] *, .st-key-report_actions button[data-testid="stBaseButton-secondary"] * {
  color:#f3e2b3 !important; }
.st-key-report_actions button[kind="primary"], .st-key-report_actions button[data-testid="stBaseButton-primary"] {
  border-color:#f3e2b3 !important; }
.st-key-report_actions button:hover { transform:translateY(-2px); filter:brightness(1.08);
  box-shadow:0 14px 30px -14px rgba(217,184,102,1) !important; }
.st-key-report_actions button:disabled { opacity:.6 !important; }

/* ---------- Cards ---------- */
.card { background:linear-gradient(160deg, rgba(255,255,255,.05), rgba(255,255,255,.015)); border:1px solid rgba(255,255,255,.08);
  border-radius:22px; padding:1.3rem 1.4rem; height:100%; color:#c9c6d6; }
.card b { color:#f5f1e6; }
.card a { color:#f3e2b3 !important; }
.section-title { display:flex; align-items:center; gap:.8rem; margin:2rem 0 .9rem; }
.section-title .icon { width:40px; height:40px; border-radius:50%; display:grid; place-items:center; font-size:1.05rem;
  border:1px solid rgba(217,184,102,.45); background:rgba(217,184,102,.08); }
.section-title h3 { margin:0; padding:0; font-family:'Cormorant Garamond', Georgia, serif !important; font-size:1.8rem;
  font-weight:600; color:#f5f1e6; }
.section-title p { margin:0; color:#9aa0b4; font-size:.88rem; }

.result { border-radius:24px; padding:1.6rem 1.7rem; position:relative; overflow:hidden; color:#f5f1e6; height:100%; border:1px solid; }
.result.risk { background:radial-gradient(400px 200px at 100% 0%, rgba(241,122,140,.28), transparent 70%),
  linear-gradient(150deg,#2a1420,#1a1222); border-color:rgba(241,122,140,.4); }
.result.ok { background:radial-gradient(400px 200px at 100% 0%, rgba(95,211,196,.25), transparent 70%),
  linear-gradient(150deg,#0f2226,#111a24); border-color:rgba(95,211,196,.4); }
.result .score { font-family:'Manrope', system-ui, sans-serif !important; font-variant-numeric: tabular-nums lining-nums; letter-spacing:-.01em; font-size:3.6rem; font-weight:700; line-height:1; margin:.6rem 0 .2rem; }
.result.risk .score { color:#ffc2cb; }
.result.ok .score { color:#b9f3ea; }
.result .chip { display:inline-block; border:1px solid rgba(255,255,255,.2); background:rgba(255,255,255,.05);
  padding:.28rem .8rem; border-radius:999px; font-size:.75rem; font-weight:600; letter-spacing:.06em; margin-right:.35rem; }
.result .sub { color:#9aa0b4; font-size:.75rem; letter-spacing:.16em; }
.result p { margin:.8rem 0 0; color:#c9c6d6; font-size:.93rem; }
.meter { height:6px; border-radius:999px; background:rgba(255,255,255,.1); margin-top:1.1rem; position:relative; }
.meter > i { position:absolute; left:0; top:0; bottom:0; border-radius:999px; }
.result.risk .meter > i { background:linear-gradient(90deg,#f3e2b3,#f17a8c); }
.result.ok .meter > i { background:linear-gradient(90deg,#f3e2b3,#5fd3c4); }
.meter > em { position:absolute; top:-6px; width:2px; height:18px; background:#f5f1e6; border-radius:2px; }

.support { border-radius:20px; padding:1.1rem 1.3rem; margin:.4rem 0 1rem; color:#f5dfe3;
  background:linear-gradient(150deg, rgba(241,122,140,.14), rgba(241,122,140,.05)); border:1px solid rgba(241,122,140,.35); }
.support b.t { font-size:1.05rem; color:#ffd5db; }
.support ul { margin:.4rem 0 0 1rem; padding:0; }
.support a { color:#f3e2b3; font-weight:600; }

.feature { background:linear-gradient(160deg, rgba(255,255,255,.05), rgba(255,255,255,.012)); border:1px solid rgba(255,255,255,.08);
  border-radius:22px; padding:1.4rem 1.3rem; height:100%; transition: all .3s ease; }
.feature:hover { transform: translateY(-4px); border-color:rgba(217,184,102,.45); box-shadow:0 20px 40px -24px rgba(217,184,102,.45); }
.feature .ico { font-size:1.25rem; width:48px; height:48px; display:grid; place-items:center; border-radius:50%; margin-bottom:.9rem;
  background:rgba(217,184,102,.08); border:1px solid rgba(217,184,102,.4); }
.feature h4 { margin:.1rem 0 .35rem; padding:0; font-family:'Cormorant Garamond', Georgia, serif !important; font-size:1.45rem;
  font-weight:600; color:#f5f1e6; }
.feature p { margin:0; color:#9aa0b4; font-size:.9rem; line-height:1.6; }

.step { display:flex; gap:1.1rem; align-items:flex-start; padding:1rem 0; border-bottom:1px solid rgba(255,255,255,.07); }
.step:last-child { border-bottom:none; }
.step .n { flex:0 0 46px; height:46px; border-radius:50%; display:grid; place-items:center; color:#f3e2b3;
  font-family:'Manrope', system-ui, sans-serif !important; font-variant-numeric: tabular-nums lining-nums; letter-spacing:-.01em; font-size:1.1rem; font-weight:700; border:1px solid rgba(217,184,102,.5); }
.step h4 { margin:0 0 .2rem; padding:0; font-size:1.02rem; color:#f5f1e6; }
.step p { margin:0; color:#9aa0b4; font-size:.92rem; }
.step code { color:#f3e2b3; background:rgba(217,184,102,.1); }

.pill { display:inline-block; padding:.35rem .9rem; border-radius:999px; font-size:.8rem; font-weight:600; letter-spacing:.03em;
  color:#f3e2b3; border:1px solid rgba(217,184,102,.35); background:rgba(217,184,102,.06); margin:0 .4rem .5rem 0; }

.words { display:flex; flex-wrap:wrap; gap:.4rem; }
.words span { padding:.28rem .75rem; border-radius:999px; font-size:.85rem; font-weight:600; }
.words.up span { background:rgba(241,122,140,.15); color:#ffc2cb; border:1px solid rgba(241,122,140,.35); }
.words.down span { background:rgba(125,211,252,.12); color:#bae6fd; border:1px solid rgba(125,211,252,.3); }

.empty { text-align:center; padding:2.4rem 1rem; border:1px dashed rgba(217,184,102,.35); border-radius:22px; color:#9aa0b4;
  background:rgba(255,255,255,.02); }
.empty b { color:#f5f1e6; }
.empty .big { font-size:2.2rem; }

div[data-testid="stMetric"] { background:linear-gradient(160deg, rgba(255,255,255,.05), rgba(255,255,255,.015));
  border:1px solid rgba(255,255,255,.08); border-radius:18px; padding:1rem 1.1rem; }
div[data-testid="stMetricLabel"] * { color:#9aa0b4 !important; letter-spacing:.1em; text-transform:uppercase; font-size:.7rem !important; }
div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] * { font-family:'Manrope', system-ui, sans-serif !important; font-variant-numeric: tabular-nums lining-nums; letter-spacing:-.01em;
  font-weight:700; color:#f3e2b3 !important; font-size:1.75rem !important; }
div[data-testid="stPlotlyChart"] { background:linear-gradient(160deg, rgba(255,255,255,.04), rgba(255,255,255,.012));
  border:1px solid rgba(255,255,255,.08); border-radius:22px; padding:.5rem .7rem; }
div[data-testid="stFileUploader"] section { border-radius:18px; border:1px dashed rgba(217,184,102,.4); background:rgba(255,255,255,.02); }
div[data-testid="stExpander"] details { border-radius:16px; border-color:rgba(255,255,255,.1) !important; background:rgba(255,255,255,.02); }

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] { background: linear-gradient(180deg,#0b0d18 0%,#11142a 60%,#0c1a1e 100%);
  border-right:1px solid rgba(217,184,102,.18); }
section[data-testid="stSidebar"] * { color:#c9c6d6; }
section[data-testid="stSidebar"] a { color:#f3e2b3 !important; }
section[data-testid="stSidebar"] .sb-brand { display:flex; align-items:center; gap:.7rem; font-family:'Cormorant Garamond', Georgia, serif;
  font-size:1.9rem; font-weight:600; color:#f5f1e6; }
section[data-testid="stSidebar"] .sb-brand .logo { width:42px; height:42px; border-radius:50%; display:grid; place-items:center;
  font-size:1.2rem; border:1px solid rgba(217,184,102,.55);
  background:radial-gradient(circle at 30% 30%, rgba(243,226,179,.25), rgba(217,184,102,.05)); }
section[data-testid="stSidebar"] .sb-card { background:rgba(255,255,255,.035); border:1px solid rgba(255,255,255,.09);
  border-radius:16px; padding:.95rem 1rem; margin:.7rem 0; font-size:.88rem; line-height:1.6; }
section[data-testid="stSidebar"] .sb-card b { color:#f5f1e6; }
section[data-testid="stSidebar"] .sb-card.sos { border-color:rgba(241,122,140,.4); background:rgba(241,122,140,.08); }

.footer { text-align:center; color:#6f7590; font-size:.82rem; margin-top:3rem; padding:1.6rem; border-top:1px solid rgba(217,184,102,.15);
  letter-spacing:.02em; }
.footer b { color:#f3e2b3; }
.footer .who { color:#c9c6d6; font-size:.95rem; margin:.2rem 0 .5rem; }
.footer .who b { color:#f3e2b3; font-weight:700; white-space:nowrap; }
.srows { padding:1rem 1.2rem; }
.srow { display:grid; grid-template-columns: 1fr 52px; grid-template-areas: "t v" "b v"; gap:.35rem .9rem;
  padding:.7rem 0; border-bottom:1px solid rgba(255,255,255,.07); align-items:center; }
.srow:last-child { border-bottom:none; }
.srow .stext { grid-area:t; color:#e8e6f0; font-size:.93rem; line-height:1.5; }
.srow .sbar { grid-area:b; position:relative; height:6px; border-radius:999px; background:rgba(255,255,255,.08); }
.srow .sbar i { position:absolute; left:0; top:0; bottom:0; border-radius:999px; }
.srow .sbar em { position:absolute; top:-4px; width:2px; height:14px; background:rgba(245,241,230,.6); }
.srow .sval { grid-area:v; text-align:right; font-weight:700; font-size:1.05rem; font-variant-numeric: tabular-nums; }
.footer .tag { color:#9aa0b4; max-width:620px; margin:0 auto .7rem; line-height:1.6; }
.footer .links a { color:#f3e2b3 !important; text-decoration:none; margin:0 .5rem; font-weight:600; }
.footer .brand { font-family:'Cormorant Garamond', Georgia, serif; font-size:1.5rem; color:#f5f1e6; display:block; margin-bottom:.3rem; }

/* ---------- Robust text & number rendering (v4.1) ---------- */
.hero h1, .hero h1 *, .section-title h3, .feature h4 {
  word-break: keep-all !important; overflow-wrap: normal !important; hyphens: none !important; -webkit-hyphens: none !important; }
.hero .stat b, .result .score, .step .n, .srow .sval, .meter,
div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] *, div[data-testid="stMetricDelta"] * {
  font-family: 'Manrope', 'Segoe UI', Roboto, Arial, sans-serif !important;
  font-variant-numeric: lining-nums tabular-nums !important; font-feature-settings: "lnum" 1, "tnum" 1 !important; }
/* any digits that still land in the serif font are shown as normal lining numbers */
.hero h1, .section-title h3, .feature h4, .footer .brand, .sb-brand { font-variant-numeric: lining-nums; font-feature-settings: "lnum" 1; }


/* ---------- Crisis panel (v5) ---------- */
.crisis { border-radius:22px; padding:1.3rem 1.4rem; margin:.6rem 0 1.2rem; color:#ffe4e8;
  background:radial-gradient(500px 220px at 100% 0%, rgba(241,122,140,.30), transparent 70%), linear-gradient(150deg,#3a1220,#1d1020);
  border:1px solid rgba(241,122,140,.55); box-shadow:0 18px 50px -24px rgba(241,122,140,.6); }
.crisis.soft { background:linear-gradient(150deg, rgba(241,122,140,.12), rgba(241,122,140,.04)); border-color:rgba(241,122,140,.35);
  box-shadow:none; }
.crisis h4 { margin:0 0 .3rem; padding:0; color:#fff; font-size:1.15rem; font-family:'Manrope', sans-serif !important; font-weight:700; }
.crisis p { margin:.2rem 0 .8rem; color:#f5d0d6; font-size:.93rem; line-height:1.6; }
.calls { display:grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap:.6rem; }
.call { display:flex; align-items:center; gap:.7rem; text-decoration:none !important; padding:.7rem .9rem; border-radius:16px;
  background:rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.16); transition:all .2s ease; }
.call:hover { background:rgba(255,255,255,.12); transform:translateY(-2px); }
.call .ph { width:38px; height:38px; flex:0 0 38px; border-radius:50%; display:grid; place-items:center; background:#f17a8c; color:#1a0d12;
  font-size:1rem; }
.call b { display:block; color:#fff !important; font-size:1rem; font-variant-numeric: lining-nums tabular-nums;
  font-family:'Manrope', sans-serif !important; }
.call small { color:#f5d0d6 !important; font-size:.78rem; }
.crisis .more { margin-top:.8rem; font-size:.85rem; color:#f5d0d6; }
.crisis .more a { color:#f3e2b3 !important; font-weight:600; }

/* ---------- Breathing circle ---------- */
.breath { display:flex; flex-direction:column; align-items:center; padding:1.4rem 0 .6rem; }
.breath .ring { width:170px; height:170px; border-radius:50%; position:relative; display:grid; place-items:center;
  border:1px solid rgba(217,184,102,.35); }
.breath .orb { width:70px; height:70px; border-radius:50%;
  background:radial-gradient(circle at 35% 30%, #f3e2b3, #d9b866 45%, rgba(95,211,196,.55));
  box-shadow:0 0 40px rgba(217,184,102,.45); animation: box-breath 16s ease-in-out infinite; }
@keyframes box-breath { 0%{transform:scale(1)} 25%{transform:scale(2.25)} 50%{transform:scale(2.25)} 75%{transform:scale(1)} 100%{transform:scale(1)} }
.breath .labels { position:relative; height:1.6rem; width:220px; margin-top:1rem; text-align:center; }
.breath .labels span { position:absolute; left:0; right:0; opacity:0; color:#f3e2b3; font-weight:700; letter-spacing:.2em;
  text-transform:uppercase; font-size:.85rem; animation: lbl 16s infinite; }
.breath .labels span:nth-child(2) { animation-delay:4s; } .breath .labels span:nth-child(3) { animation-delay:8s; }
.breath .labels span:nth-child(4) { animation-delay:12s; }
@keyframes lbl { 0%{opacity:0} 2%{opacity:1} 23%{opacity:1} 25%{opacity:0} 100%{opacity:0} }
.breath small { color:#9aa0b4; margin-top:.4rem; }

/* ---------- Technique cards ---------- */
.tech { background:linear-gradient(160deg, rgba(255,255,255,.05), rgba(255,255,255,.012)); border:1px solid rgba(217,184,102,.22);
  border-radius:20px; padding:1.1rem 1.2rem; margin:.4rem 0 .8rem; }
.tech h4 { margin:0 0 .25rem; padding:0; color:#f5f1e6; font-size:1.05rem; font-family:'Manrope', sans-serif !important; font-weight:700; }
.tech .why { color:#9aa0b4; font-size:.85rem; margin-bottom:.5rem; }
.tech ol { margin:.2rem 0 0 1.1rem; padding:0; color:#d9d6e3; font-size:.92rem; line-height:1.65; }
.tech ol b { color:#f3e2b3; }
.coach-note { color:#9aa0b4; font-size:.8rem; }
/* ---------- Smart check-in ---------- */
.ci-progress { display:flex; align-items:center; gap:.45rem; margin:.3rem 0 .6rem; color:#9aa0b4; font-size:.78rem; letter-spacing:.08em; text-transform:uppercase; }
.ci-progress i { width:26px; height:6px; border-radius:6px; background:rgba(255,255,255,.1); display:inline-block; }
.ci-progress i.on { background:linear-gradient(90deg,#f3e2b3,#d9b866); }
.ci-split { display:grid; grid-template-columns:1fr 1fr; gap:.8rem; margin-top:1rem; }
.ci-split div { border:1px solid rgba(255,255,255,.1); border-radius:14px; padding:.6rem .8rem; background:rgba(255,255,255,.03); }
.ci-split b { font-family:'Manrope', system-ui, sans-serif; font-size:1.35rem; color:#f5f1e6; display:block; }
.ci-split small { color:#9aa0b4; font-size:.72rem; letter-spacing:.08em; text-transform:uppercase; }
.insight { border-left:3px solid #d9b866; background:rgba(217,184,102,.06); border-radius:0 14px 14px 0; padding:.7rem 1rem; margin:.5rem 0; color:#e8e6f0; font-size:.95rem; }
.insight b { color:#f3e2b3; }
div[data-testid="stChatMessage"] { background:rgba(255,255,255,.03); border:1px solid rgba(255,255,255,.07); border-radius:18px; }
div[data-testid="stAudioInput"] { border-radius:16px; }
div[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) { background:rgba(217,184,102,.08);
  border-color:rgba(217,184,102,.28); margin-left:min(12%, 4rem); max-width:calc(100% - min(12%, 4rem)); }
div[data-testid="stChatMessage"]:has([aria-label="Chat message from assistant"]) { max-width:calc(100% - min(12%, 4rem)); }

/* ---------- Phones & small tablets ---------- */
@media (max-width: 768px) {
  .block-container { padding: 1rem .9rem 6rem !important; }   /* extra bottom space for Streamlit's hosting badge */
  .hero { padding: 1.6rem 1.25rem 1.4rem; border-radius: 22px; }
  .hero .eyebrow { font-size:.6rem; letter-spacing:.14em; padding:.35rem .75rem; white-space:nowrap; }
  .hero h1 { font-size: clamp(1.75rem, 8.6vw, 2.5rem) !important; line-height:1.12 !important; margin:.9rem 0 .6rem; }
  .hero p.lead { font-size:.95rem; line-height:1.6; margin-bottom:1.2rem; }
  .hero .stats { display:grid; grid-template-columns: 1fr 1fr; gap:1rem .8rem; }
  .hero .stat { border-right:none; margin:0; padding:0; }
  .hero .stat b { font-size:1.5rem; }
  .notice { font-size:.85rem; padding:.85rem .9rem; }
  div[data-testid="stTabs"] [role="tablist"] { width:100%; overflow-x:auto; flex-wrap:nowrap; border-radius:16px; scrollbar-width:none; }
  div[data-testid="stTabs"] [role="tab"] { padding:.5rem .85rem !important; white-space:nowrap; flex:0 0 auto; }
  div[data-testid="stTabs"] [role="tab"] * { font-size:.82rem !important; }
  .section-title h3 { font-size:1.45rem; }
  .result { padding:1.2rem 1.2rem; }
  .result .score { font-size:2.8rem; }
  .feature h4 { font-size:1.25rem; }
  div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] * { font-size:1.45rem !important; }
  .footer { padding:1.2rem .4rem 2rem; }
}
@media (max-width: 380px) {
  .hero { padding: 1.3rem 1rem 1.2rem; }
  .hero h1 { font-size: 1.7rem !important; }
  .hero .eyebrow { font-size:.55rem; letter-spacing:.1em; }
}
</style>
"""


def section(icon: str, title: str, subtitle: str = "") -> str:
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    return f'<div class="section-title"><div class="icon">{icon}</div><div><h3>{title}</h3>{sub}</div></div>'


def feature(icon: str, title: str, text: str, tint: str = "") -> str:
    return f'<div class="feature"><div class="ico">{icon}</div><h4>{title}</h4><p>{text}</p></div>'


def step(n: int, title: str, text: str) -> str:
    return f'<div class="step"><div class="n">{n}</div><div><h4>{title}</h4><p>{text}</p></div></div>'


def word_pills(words, kind: str) -> str:
    if not words:
        return '<span style="color:#6f7590">none</span>'
    return f'<div class="words {kind}">' + "".join(f"<span>{html.escape(w)}</span>" for w, _ in words) + "</div>"


def sentence_rows(sentences, threshold: float) -> str:
    """Responsive per-sentence score bars (works on phones, unlike a chart with long axis labels)."""
    rows = []
    for text, risk in sentences:
        color = ROSE if risk >= threshold else TEAL
        rows.append(
            f'<div class="srow"><div class="stext">{html.escape(text)}</div>'
            f'<div class="sbar"><i style="width:{risk * 100:.1f}%;background:{color}"></i>'
            f'<em style="left:calc({threshold * 100:.1f}% - 1px)"></em></div>'
            f'<div class="sval" style="color:{color}">{risk * 100:.0f}%</div></div>'
        )
    return '<div class="card srows">' + "".join(rows) + "</div>"


def result_card(risk: float, threshold: float) -> str:
    flagged = risk >= threshold
    band = "High" if risk >= 0.8 else "Moderate" if risk >= 0.5 else "Low"
    title = "Elevated stress signal" if flagged else "No elevated stress signal"
    msg = ("The language here closely resembles posts people labelled as stressed."
           if flagged else "The language here doesn't resemble the stressed posts the model learned from.")
    return f"""
<div class="result {'risk' if flagged else 'ok'}">
  <span class="chip">{'◆' if flagged else '◇'} {title}</span><span class="chip">{band} signal</span>
  <div class="score">{risk * 100:.1f}%</div>
  <div class="sub">STRESS PROBABILITY · THRESHOLD {threshold * 100:.0f}%</div>
  <div class="meter"><i style="width:{risk * 100:.1f}%"></i><em style="left:calc({threshold * 100:.1f}% - 1px)"></em></div>
  <p>{msg} It reflects wording, not a person's mental state.</p>
</div>"""


def crisis_panel(resources: dict, country: str, find_url: str, strong: bool = True, reason: str = "") -> str:
    """Tap-to-call helpline panel. `strong` = crisis language found; otherwise very high stress."""
    rows = resources.get(country) or resources["Bangladesh"]
    calls = "".join(
        f'<a class="call" href="tel:{html.escape(tel)}"><span class="ph">📞</span>'
        f"<span><b>{html.escape(num)}</b><small>{html.escape(name)}</small></span></a>"
        for name, num, _note, tel in rows
    )
    if strong:
        title = "💗 You don't have to face this alone. Please reach out now."
        body = ("Some of what you wrote sounds really painful. Talking to someone can help right away. "
                "If you are in immediate danger, call your local emergency number.")
    else:
        title = "💛 Your stress level looks very high right now"
        body = "It may help to talk to someone. These lines are free and confidential."
    if reason:
        body += f" <i>({html.escape(reason)})</i>"
    return (f'<div class="crisis {"" if strong else "soft"}"><h4>{title}</h4><p>{body}</p>'
            f'<div class="calls">{calls}</div>'
            f'<div class="more">Not in {html.escape(country)}? Find a free helpline in your country at '
            f'<a href="{find_url}" target="_blank">findahelpline.com</a>.</div></div>')


def breathing_widget() -> str:
    return ('<div class="breath"><div class="ring"><div class="orb"></div></div>'
            '<div class="labels"><span>Breathe in</span><span>Hold</span><span>Breathe out</span><span>Hold</span></div>'
            "<small>4 seconds each · follow the circle for 6 to 8 rounds</small></div>")


def technique_card(t: dict) -> str:
    def fmt(step: str) -> str:
        return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(step))

    steps = "".join(f"<li>{fmt(st)}</li>" for st in t["steps"])
    return (f'<div class="tech"><h4>{t["icon"]} {html.escape(t["title"])}</h4>'
            f'<div class="why">{html.escape(t["why"])}</div><ol>{steps}</ol></div>')

def checkin_progress(done: int, total: int) -> str:
    bars = "".join(f'<i class="{"on" if k < done else ""}"></i>' for k in range(total))
    label = f"Question {min(done + 1, total)} of {total}" if done < total else "Check-in complete"
    return f'<div class="ci-progress">{bars}<span>{label}</span></div>'


def checkin_result_card(overall: float, level: str, post: float, answers: float | None, threshold: float) -> str:
    flagged = overall >= threshold
    ans = "—" if answers is None else f"{answers * 100:.0f}%"
    return f"""
<div class="result {'risk' if flagged else 'ok'}">
  <span class="chip">{'◆' if flagged else '◇'} Check-in result</span><span class="chip">{level} stress</span>
  <div class="score">{overall * 100:.0f}%</div>
  <div class="sub">OVERALL STRESS LEVEL · POST + ANSWERS</div>
  <div class="meter"><i style="width:{overall * 100:.1f}%"></i><em style="left:calc({threshold * 100:.1f}% - 1px)"></em></div>
  <div class="ci-split"><div><small>Your post</small><b>{post * 100:.0f}%</b></div>
  <div><small>Your answers</small><b>{ans}</b></div></div>
  <p>Combines what you wrote first (35%) with your answers (65%). It's a reflection aid, not a diagnosis.</p>
</div>"""


def insight(text: str) -> str:
    return '<div class="insight">' + re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text)) + "</div>"


def register_plotly_template() -> None:
    axis = dict(gridcolor=GRID, zerolinecolor=GRID, linecolor="rgba(255,255,255,.12)", automargin=True,
                tickfont=dict(color=MUTED), title=dict(font=dict(color=MUTED)))
    t = go.layout.Template()
    t.layout = go.Layout(
        font=dict(family="Manrope, system-ui, sans-serif", color="#c9c6d6", size=13),
        title=dict(font=dict(family="Manrope, system-ui, sans-serif", size=16, color=INK), x=0.02, xanchor="left"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=SERIES,
        xaxis=axis,
        yaxis=axis,
        hoverlabel=dict(bgcolor="#1b1f33", bordercolor=GOLD, font=dict(color=INK, family="Manrope")),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#c9c6d6")),
        margin=dict(l=20, r=20, t=60, b=48),
    )
    pio.templates["mindscan"] = t
    pio.templates.default = "mindscan"
