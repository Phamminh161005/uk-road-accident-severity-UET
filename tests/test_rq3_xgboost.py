import numpy as np
from sklearn.metrics import average_precision_score

from src.analysis.rq3_xgboost import evaluate, precision_recall


def test_ap_with_ties_matches_sklearn_for_binary_labels():
    y = np.array([0, 1, 1, 0, 1])
    scores = np.array([0.2, 0.4, 0.4, 0.4, 0.6])
    result = evaluate(y, y, scores, 0.4)
    assert np.isclose(result["adjusted_ap"], average_precision_score(y, scores))
    assert np.isclose(result["adjusted_f1"], 6 / 7)


def test_fractional_positive_mass_and_constant_baseline():
    y = np.array([0.25, 0.75, 1.0, 0.0])
    scores = np.full(len(y), 0.4)
    thresholds, precision, recall = precision_recall(y, scores)
    assert np.allclose([thresholds.item(), precision.item(), recall.item()], [0.4, 0.5, 1])
    result = evaluate(y, np.array([0, 1, 1, 0]), scores, 0.4)
    assert np.isclose(result["adjusted_ap"], 0.5)
    assert np.isclose(result["adjusted_f1"], 2 / 3)


def test_logistic_recalibration_recovers_fractional_relationship():
    from scipy.special import expit, logit

    from src.analysis.rq3_calibration import calibrate, fit_calibrator

    original = np.linspace(0.08, 0.9, 101)
    outcome = expit(0.25 + 0.8 * logit(original))
    coefficients = fit_calibrator(outcome, original)
    np.testing.assert_allclose(coefficients, [0.25, 0.8], atol=1e-6)
    np.testing.assert_allclose(calibrate(original, coefficients), outcome, atol=1e-7)
    assert np.all(np.diff(calibrate(original, coefficients)) > 0)


def test_review_priority_fractional_ties_and_rounding():
    from src.analysis.scenario import review_table

    y = np.array([0.25, 1.0, 0.0, 0.75])
    scores = np.array([0.8, 0.8, 0.2, 0.9])
    t = review_table(y, scores).set_index("percent")
    assert t.loc[26, "n"] == 2
    np.testing.assert_allclose(t.loc[26, ["mass", "rate", "coverage", "lift"]], [1, 0.5, 0.5, 1])
    assert t.coverage.is_monotonic_increasing
    assert t.loc[100, "coverage"] == 1


def test_scenario_rejects_invalid_inputs():
    import pytest

    from src.analysis.rq3_xgboost import CATEGORICAL, NUMERIC
    from src.analysis.scenario import OUTSIDE, predict

    values = {k: "example" for k in CATEGORICAL}
    values.update(dict.fromkeys(NUMERIC, 0))
    values.update(number_of_vehicles=2, junction_detail=OUTSIDE)
    schema = {"categories": {k: [values[k]] for k in CATEGORICAL}, "maximum": 17}
    with pytest.raises(ValueError, match="giao lộ"):
        predict(None, schema, values)
    with pytest.raises(ValueError, match="huấn luyện"):
        predict(None, schema, dict(values, hour="32"))
