"""Evaluate the fine-tuned model on the Dreaddit test set.

Writes assets/eval_predictions.csv (id, subreddit, label, prob_risk) and
assets/metrics.json. Post text is NOT saved, so the repo does not redistribute
the dataset.

Usage:
    python scripts/evaluate.py --data path/to/dreaddit-test.csv
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mh.metrics import metrics_at_threshold, roc_pr_curves  # noqa: E402
from mh.model import RiskModel, resolve_model_source  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="dreaddit-test.csv")
    ap.add_argument("--out", default=str(ROOT / "assets"))
    args = ap.parse_args()

    df = pd.read_csv(args.data)
    model = RiskModel(resolve_model_source())
    t0 = time.time()
    probs = model.predict_proba(df["text"].astype(str).tolist())[:, 1]
    secs = time.time() - t0

    preds = pd.DataFrame(
        {"id": df["id"], "subreddit": df["subreddit"], "label": df["label"].astype(int), "prob_risk": probs.round(6)}
    )
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    preds.to_csv(out / "eval_predictions.csv", index=False)

    m = metrics_at_threshold(preds["label"].values, preds["prob_risk"].values, 0.5)
    curves = roc_pr_curves(preds["label"].values, preds["prob_risk"].values)
    m.update({"roc_auc": curves["roc_auc"], "pr_auc": curves["pr_auc"]})
    m["n_test"] = int(len(preds))
    m["dataset"] = "Dreaddit official test split"
    m["inference_seconds_cpu"] = round(secs, 1)
    (out / "metrics.json").write_text(json.dumps(m, indent=2))
    print(json.dumps(m, indent=2))


if __name__ == "__main__":
    main()
