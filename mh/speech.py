"""Voice input: decode the browser's WAV recording and transcribe it with Whisper.

Uses only libraries the app already has (numpy, the standard-library `wave`
module, transformers). The Whisper model (default openai/whisper-tiny.en,
~150 MB) is downloaded from Hugging Face the first time someone records.
"""

from __future__ import annotations

import io
import wave

import numpy as np

TARGET_SR = 16000
MAX_SECONDS = 60
DEFAULT_MODEL = "openai/whisper-tiny.en"


def wav_to_array(data: bytes) -> tuple[np.ndarray, int]:
    """Decode 8/16/32-bit PCM WAV bytes into a mono float32 array in [-1, 1]."""
    with wave.open(io.BytesIO(data), "rb") as w:
        sr, ch, width, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(n)
    if width == 1:
        x = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128) / 128.0
    elif width == 2:
        x = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif width == 4:
        x = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    else:
        raise ValueError(f"Unsupported WAV sample width: {width} bytes")
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x.astype(np.float32), sr


def resample(x: np.ndarray, sr: int, target: int = TARGET_SR) -> np.ndarray:
    if sr == target or len(x) == 0:
        return x.astype(np.float32)
    n = int(round(len(x) * target / sr))
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


def prepare(data: bytes) -> np.ndarray:
    x, sr = wav_to_array(data)
    x = resample(x, sr)[: TARGET_SR * MAX_SECONDS]
    peak = float(np.abs(x).max()) if len(x) else 0.0
    if peak > 0:
        x = x / peak * 0.95  # normalise quiet phone recordings
    return x


class Transcriber:
    def __init__(self, model_id: str = DEFAULT_MODEL):
        from transformers import pipeline

        self.pipe = pipeline("automatic-speech-recognition", model=model_id, device="cpu")

    def transcribe(self, data: bytes) -> str:
        audio = prepare(data)
        if len(audio) < TARGET_SR * 0.5:
            return ""
        out = self.pipe({"raw": audio, "sampling_rate": TARGET_SR}, chunk_length_s=30)
        return (out.get("text") or "").strip()
