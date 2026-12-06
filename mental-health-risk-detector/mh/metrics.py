"""Pure-numpy evaluation helpers (used by the dashboard and the eval script)."""

from __future__ import annotations

import numpy as np


def confusion(y_true, y_prob, threshold: float = 0.5) -> dict:
    y_true = np.asarray(y_true).astype(int)
    y_pred = (np.asarray(y_prob) >= threshold).astype(int)
    tp = int(((y_pred == 1) & (y_true == 1)).sum())
    tn = int(((y_pred == 0) & (y_true == 0)).sum())
    fp = int(((y_pred == 1) & (y_true == 0)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum())
    return {"tp": tp, "tn": tn, "fp": fp, "fn": fn}


def metrics_at_threshold(y_true, y_prob, threshold: float = 0.5) -> dict:
    c = confusion(y_true, y_prob, threshold)
    tp, tn, fp, fn = c["tp"], c["tn"], c["fp"], c["fn"]
    n = tp + tn + fp + fn
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    specificity = tn / (tn + fp) if tn + fp else 0.0
    return {
        "threshold": float(threshold),
        "accuracy": (tp + tn) / n if n else 0.0,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "specificity": specificity,
        **c,
    }


def _auc(x, y) -> float:
    order = np.lexsort((y, x))  # sort by x, then y (ties matter for step curves)
    x, y = np.asarray(x)[order], np.asarray(y)[order]
    return float(np.sum(np.diff(x) * (y[1:] + y[:-1]) / 2))


def roc_pr_curves(y_true, y_prob, steps: int = 201) -> dict:
    y_true = np.asarray(y_true).astype(int)
    y_prob = np.asarray(y_prob, dtype=float)
    ths = np.linspace(0, 1, steps)
    fpr, tpr, prec, rec = [], [], [], []
    for t in ths:
        m = metrics_at_threshold(y_true, y_prob, t)
        tpr.append(m["recall"])
        fpr.append(1 - m["specificity"])
        rec.append(m["recall"])
        prec.append(m["precision"] if (m["tp"] + m["fp"]) else 1.0)
    return {
        "thresholds": ths.tolist(),
        "fpr": fpr,
        "tpr": tpr,
        "precision": prec,
        "recall": rec,
        "roc_auc": _auc(fpr, tpr),
        "pr_auc": _auc(rec, prec),
    }


def calibration_bins(y_true, y_prob, n_bins: int = 10) -> list[dict]:
    y_true = np.asarray(y_true).astype(int)
    y_prob = np.asarray(y_prob, dtype=float)
    edges = np.linspace(0, 1, n_bins + 1)
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (y_prob >= lo) & ((y_prob < hi) if hi < 1 else (y_prob <= hi))
        if mask.sum():
            rows.append(
                {"bin": f"{lo:.1f}-{hi:.1f}", "mean_pred": float(y_prob[mask].mean()),
                 "frac_pos": float(y_true[mask].mean()), "count": int(mask.sum())}
            )
    return rows
