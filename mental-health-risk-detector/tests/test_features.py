import io
import wave
from datetime import datetime, timedelta

import numpy as np

from mh import coach, journal
from mh.speech import prepare, resample, wav_to_array


def _wav(samples: np.ndarray, sr: int = 16000, ch: int = 1) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((samples * 32767).astype("<i2").tobytes())
    return buf.getvalue()


def test_wav_roundtrip_and_resample():
    x = np.sin(np.linspace(0, 100, 8000)).astype(np.float32) * 0.5
    y, sr = wav_to_array(_wav(x, 8000))
    assert sr == 8000 and abs(len(y) - 8000) == 0 and np.allclose(y, x, atol=1e-3)
    assert len(resample(y, 8000, 16000)) == 16000
    assert abs(np.abs(prepare(_wav(x, 8000))).max() - 0.95) < 1e-3


def test_journal_trend_summary_and_backup():
    now = datetime(2026, 12, 6, 12)
    entries = [journal.new_entry(f"day {d}", 0.2 + d * 0.01, 3, now - timedelta(days=d)) for d in range(0, 20)]
    sm = journal.summary(entries, now)
    assert sm["entries"] == 20 and sm["streak"] == 20 and sm["change"] < 0
    assert journal.trend(entries, "Weekly")["entries"].sum() == 20
    restored = journal.from_csv(journal.to_csv(entries).encode())
    assert len(journal.merge(entries, restored)) == 20


def test_coach_routes_crisis_and_intents():
    assert coach.reply("I want to die")["crisis"]
    assert coach.reply("can you help me breathe")["techniques"] == ["breathing"]
    r = coach.reply("my exams are next week and I can't sleep at all", risk=0.9)
    assert r["techniques"] and not r["crisis"]
    assert "sleep" in coach.detect_themes("I can't sleep")
