"""Model loading and inference.

The fine-tuned BERT weights (~440 MB) are too large for a normal GitHub repo,
so they live on the Hugging Face Hub. The app loads them from:

1. a local folder named in MODEL_PATH (default: ./mental_health_bert), if it exists
2. otherwise the Hugging Face repo named in MODEL_ID (env var or Streamlit secret)
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np

DEFAULT_LOCAL_PATH = "mental_health_bert"
LABELS = ["No risk", "Risk"]
MAX_LENGTH = 128


def resolve_model_source(secrets: dict | None = None) -> str:
    """Return a local folder path or a Hugging Face repo id to load the model from."""
    secrets = secrets or {}
    local = os.environ.get("MODEL_PATH", secrets.get("MODEL_PATH", DEFAULT_LOCAL_PATH))
    if Path(local).is_dir() and (Path(local) / "config.json").exists():
        return str(local)
    model_id = os.environ.get("MODEL_ID", secrets.get("MODEL_ID", ""))
    if model_id:
        return model_id
    raise FileNotFoundError(
        "No model found. Put the fine-tuned model in ./mental_health_bert "
        "or set MODEL_ID to your Hugging Face model repo (see DEPLOYMENT.md)."
    )


class RiskModel:
    """Thin wrapper around a fine-tuned BertForSequenceClassification."""

    def __init__(self, source: str, token: str | None = None):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        torch.set_num_threads(max(1, os.cpu_count() or 1))
        self.torch = torch
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = AutoTokenizer.from_pretrained(source, token=token)
        self.model = AutoModelForSequenceClassification.from_pretrained(source, token=token)
        self.model.to(self.device).eval()

    def predict_proba(self, texts, batch_size: int = 32) -> np.ndarray:
        """Return an (n, 2) array of [P(no risk), P(risk)]."""
        if isinstance(texts, str):
            texts = [texts]
        texts = list(texts)
        out = []
        for i in range(0, len(texts), batch_size):
            enc = self.tokenizer(
                texts[i : i + batch_size],
                padding=True,
                truncation=True,
                max_length=MAX_LENGTH,
                return_tensors="pt",
            )
            enc = {k: v.to(self.device) for k, v in enc.items()}
            with self.torch.inference_mode():
                logits = self.model(**enc).logits
            out.append(self.torch.softmax(logits, dim=-1).cpu().numpy())
        return np.concatenate(out) if out else np.zeros((0, 2))

    def risk_score(self, text: str) -> float:
        return float(self.predict_proba([text])[0, 1])


_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")


def split_sentences(text: str) -> list[str]:
    """Very small sentence splitter (no extra dependencies)."""
    return [s.strip() for s in _SENT_SPLIT.split(text) if s and s.strip()]
