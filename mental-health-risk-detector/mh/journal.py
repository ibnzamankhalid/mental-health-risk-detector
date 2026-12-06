"""Mood journal: entries, CSV backup/restore and trend aggregation.

Entries live only in the user's browser session (st.session_state). Nothing is
stored on the server. Users keep their journal by downloading a CSV backup and
restore it later by uploading the same file.
"""

from __future__ import annotations

import io
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

COLUMNS = ["timestamp", "mood", "stress", "text"]
MOODS = {1: "😞 Very low", 2: "🙁 Low", 3: "😐 Okay", 4: "🙂 Good", 5: "😄 Great"}
PERIODS = {"Daily": "D", "Weekly": "W-MON", "Monthly": "MS"}


def new_entry(text: str, stress: float, mood: int | None = None, when: datetime | None = None) -> dict:
    return {
        "timestamp": (when or datetime.now()).replace(microsecond=0),
        "mood": int(mood) if mood else np.nan,
        "stress": round(float(stress), 4),
        "text": text.strip(),
    }


def to_frame(entries: list[dict]) -> pd.DataFrame:
    if not entries:
        return pd.DataFrame(columns=COLUMNS)
    df = pd.DataFrame(entries)[COLUMNS].copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["mood"] = pd.to_numeric(df["mood"], errors="coerce")
    df["stress"] = pd.to_numeric(df["stress"], errors="coerce").clip(0, 1)
    return df.sort_values("timestamp").reset_index(drop=True)


def to_csv(entries: list[dict]) -> str:
    return to_frame(entries).to_csv(index=False)


def from_csv(data) -> list[dict]:
    """Parse an uploaded backup. Raises ValueError if the file isn't a MindScan journal."""
    if isinstance(data, (bytes, bytearray)):
        data = io.BytesIO(data)
    df = pd.read_csv(data)
    missing = set(COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"This file is not a MindScan journal (missing: {', '.join(sorted(missing))}).")
    df = to_frame(df.to_dict("records"))
    df = df.dropna(subset=["timestamp", "stress"])
    df["text"] = df["text"].fillna("").astype(str)
    return df.to_dict("records")


def merge(existing: list[dict], incoming: list[dict]) -> list[dict]:
    """Merge two entry lists, dropping exact duplicates (same time and text)."""
    seen, out = set(), []
    for e in to_frame(existing + incoming).to_dict("records"):
        key = (pd.Timestamp(e["timestamp"]).isoformat(), e["text"])
        if key not in seen:
            seen.add(key)
            out.append(e)
    return out


def trend(entries: list[dict], period: str = "Daily") -> pd.DataFrame:
    """Average stress and mood per day / week / month."""
    df = to_frame(entries)
    if df.empty:
        return pd.DataFrame(columns=["period", "stress", "mood", "entries"])
    g = df.set_index("timestamp").resample(PERIODS[period])
    out = pd.DataFrame({"stress": g["stress"].mean(), "mood": g["mood"].mean(), "entries": g["stress"].count()})
    out = out[out["entries"] > 0].reset_index().rename(columns={"timestamp": "period"})
    return out


def summary(entries: list[dict], now: datetime | None = None) -> dict:
    """Headline numbers: last-7-day average vs the 7 days before, mood, streak."""
    now = now or datetime.now()
    df = to_frame(entries)
    if df.empty:
        return {"entries": 0, "avg7": None, "prev7": None, "change": None, "mood7": None, "streak": 0}
    last = df[df["timestamp"] > now - timedelta(days=7)]
    prev = df[(df["timestamp"] <= now - timedelta(days=7)) & (df["timestamp"] > now - timedelta(days=14))]
    avg7 = float(last["stress"].mean()) if len(last) else None
    prev7 = float(prev["stress"].mean()) if len(prev) else None
    days = set(df["timestamp"].dt.date)
    streak, day = 0, now.date()
    if day not in days:  # a streak is still alive if the last entry was yesterday
        day -= timedelta(days=1)
    while day in days:
        streak += 1
        day -= timedelta(days=1)
    return {
        "entries": int(len(df)),
        "avg7": avg7,
        "prev7": prev7,
        "change": (avg7 - prev7) if avg7 is not None and prev7 is not None else None,
        "mood7": float(last["mood"].mean()) if len(last) and last["mood"].notna().any() else None,
        "streak": streak,
    }


DEMO_TEXTS = [
    (2, 0.86, "Three deadlines this week and I barely slept. My chest feels tight."),
    (3, 0.55, "Busy day but I managed to finish one assignment."),
    (4, 0.22, "Went for a walk with a friend, felt lighter afterwards."),
    (2, 0.91, "Argued with my family again. I feel like nobody understands me."),
    (3, 0.48, "Tried the breathing exercise before class. It helped a little."),
    (5, 0.12, "Great day! Got good feedback on my project."),
    (3, 0.63, "Worried about money for next month's rent."),
    (4, 0.30, "Slept 8 hours for the first time in a while."),
]


def demo_entries(days: int = 35, now: datetime | None = None, seed: int = 7) -> list[dict]:
    """Synthetic sample entries so visitors can see the trend charts (clearly labelled as demo)."""
    rng = np.random.default_rng(seed)
    now = now or datetime.now()
    out = []
    for d in range(days, 0, -1):
        if rng.random() < 0.2:
            continue
        mood, stress, text = DEMO_TEXTS[rng.integers(len(DEMO_TEXTS))]
        drift = -0.25 * (1 - d / days)  # gently improving over time
        s = float(np.clip(stress + drift + rng.normal(0, 0.06), 0.02, 0.98))
        when = (now - timedelta(days=d)).replace(hour=int(rng.integers(8, 23)), minute=int(rng.integers(0, 59)))
        out.append(new_entry("[demo] " + text, s, mood, when))
    return out
