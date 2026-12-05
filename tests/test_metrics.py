import numpy as np

from mh.metrics import calibration_bins, metrics_at_threshold, roc_pr_curves


def test_metrics_known_values():
    y = [1, 1, 0, 0]
    p = [0.9, 0.4, 0.6, 0.1]
    m = metrics_at_threshold(y, p, 0.5)
    assert (m["tp"], m["fn"], m["fp"], m["tn"]) == (1, 1, 1, 1)
    assert m["precision"] == 0.5 and m["recall"] == 0.5 and m["f1"] == 0.5


def test_perfect_classifier_auc():
    y = np.array([0, 0, 1, 1])
    p = np.array([0.1, 0.2, 0.8, 0.9])
    assert abs(roc_pr_curves(y, p)["roc_auc"] - 1.0) < 1e-6


def test_calibration_counts_sum():
    rng = np.random.default_rng(0)
    p = rng.random(200)
    y = (rng.random(200) < p).astype(int)
    assert sum(r["count"] for r in calibration_bins(y, p)) == 200
