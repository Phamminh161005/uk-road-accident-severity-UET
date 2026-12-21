"""Supplementary logistic recalibration of the RQ3 fractional target."""
import json

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit, logit


def margins(scores):
    return logit(np.clip(np.asarray(scores, dtype=float), 1e-7, 1-1e-7))


def fit_calibrator(y, scores):
    """Fit logit(E[y]) = intercept + slope * logit(score) by fractional log-loss."""
    design = np.column_stack([np.ones(len(scores)), margins(scores)])

    def objective(beta):
        eta = design @ beta
        loss = np.mean(np.logaddexp(0, eta) - y * eta)
        gradient = design.T @ (expit(eta) - y) / len(y)
        return loss, gradient

    result = minimize(objective, [0., 1.], jac=True, method="BFGS", options={"gtol": 1e-9})
    if not result.success and np.linalg.norm(result.jac) > 1e-7:
        raise ValueError(f"Calibration failed: {result.message}")
    if result.x[1] <= 0:
        raise ValueError("Calibration would reverse the ranking")
    return result.x


def calibrate(scores, coefficients):
    intercept, slope = coefficients
    return expit(intercept + slope * margins(scores))


def export_calibration(y_val, val_score, y_test, raw_test, test_score, out):
    from src.analysis.rq3_xgboost import evaluate, precision_recall

    coefficients = fit_calibrator(y_val, val_score)
    thresholds, precision, recall = precision_recall(y_val, val_score)
    f1 = 2*precision*recall/np.maximum(precision+recall, 1e-15)
    threshold = thresholds[np.argmax(f1)]
    corrected = calibrate(test_score, coefficients)
    mapped = calibrate(threshold, coefficients)
    if not np.array_equal(test_score >= threshold, corrected >= mapped):
        raise ValueError("Classification changed at the mapped threshold")

    rows = []
    for name, score, cutoff in [("original", test_score, threshold), ("recalibrated", corrected, mapped)]:
        rows.append(dict(model=name, n=len(y_test), threshold=cutoff,
                         mean_gap_pp=100*(score.mean()-y_test.mean()),
                         **evaluate(y_test, raw_test, score, cutoff)))
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out/"comparison.csv", index=False)
    points = pd.DataFrame({"original": test_score, "recalibrated": corrected, "observed": y_test})
    points["bin"] = pd.qcut(points.original, 10, duplicates="drop")
    groups = points.groupby("bin",observed=True)
    bins = groups[["original","recalibrated","observed"]].mean()
    bins["n"] = groups.size()
    bins.to_csv(out/"bins.csv")
    (out / "calibrator.json").write_text(
        json.dumps(
            {
                "fit_year": 2024,
                "evaluation_year": 2025,
                "validation_n": len(y_val),
                "test_n": len(y_test),
                "intercept": float(coefficients[0]),
                "slope": float(coefficients[1]),
            },
            indent=2,
        )
        + "\n",
        encoding="utf8",
    )
