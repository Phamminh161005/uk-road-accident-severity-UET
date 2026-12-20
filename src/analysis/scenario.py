"""Verified XGBoost inference and test-set review capacity, without row-level exports."""

import json
import math

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.special import expit
from xgboost import Booster, DMatrix

from src.analysis.rq3_calibration import calibrate, fit_calibrator
from src.analysis.rq3_xgboost import CATEGORICAL, FEATURES, NUMERIC, evaluate
from src.config import AGG_DIR


def review_table(y, scores):
    """Take the highest-scored cases, preserving source order for ties."""
    order = np.argsort(-np.asarray(scores), kind="stable")
    total = np.sum(y)
    cumulative = np.cumsum(np.asarray(y)[order])
    rows = []
    for pct in range(1, 101):
        n = math.ceil(len(y) * pct / 100)
        mass = cumulative[n - 1]
        rows.append(
            {
                "percent": pct,
                "n": n,
                "mass": mass,
                "rate": mass / n,
                "coverage": mass / total,
                "lift": (mass / n) / (total / len(y)),
            }
        )
    return pd.DataFrame(rows)


def export_dashboard(model, encoder, train, validation, test, x_val, x_test, out):
    spec = json.loads((out / "features.json").read_text(encoding="utf8"))
    if (
        model.best_iteration + 1 != spec["trees"]
        or spec["categorical"] != CATEGORICAL
        or spec["numeric"] != NUMERIC
    ):
        raise ValueError("Model schema differs from study")
    booster = model.get_booster()[: spec["trees"]]
    original = model.predict(x_test)
    coefficients = fit_calibrator(validation.ksi_adj.to_numpy(), model.predict(x_val))
    saved = json.loads((out / "recalibration/calibrator.json").read_text(encoding="utf8"))
    np.testing.assert_allclose(coefficients, [saved["intercept"], saved["slope"]], atol=1e-7)
    scores = calibrate(original, coefficients)
    y = test.ksi_adj.to_numpy()
    results = pd.read_csv(out / "recalibration/comparison.csv").set_index("model")
    for key, pred in [("original", original), ("recalibrated", scores)]:
        row = results.loc[key]
        for name, value in evaluate(y, test.ksi_raw.to_numpy(), pred, row.threshold).items():
            np.testing.assert_allclose(value, row[name], atol=1e-7)
    schema = {
        "categories": {
            k: v.tolist() for k, v in zip(CATEGORICAL, encoder.categories_, strict=True)
        },
        "numeric": NUMERIC,
        "coefficients": coefficients.tolist(),
        "trees": spec["trees"],
        "maximum": int(train.number_of_vehicles.max()),
    }
    raw = bytes(booster.save_raw(raw_format="ubj"))
    restored = restore(raw)
    np.testing.assert_allclose(restored.predict(DMatrix(x_test)), original, atol=1e-6)
    for i in (0, 10, 100, 1000):
        record = test.iloc[i]
        values = {k: str(record[k]) if not pd.isna(record[k]) else "(missing)" for k in CATEGORICAL}
        values.update({k: int(record[k]) for k in NUMERIC})
        if all(values[k] in schema["categories"][k] for k in CATEGORICAL):
            before, after, _, _ = predict(restored, schema, values, validate=False)
            np.testing.assert_allclose([before, after], [original[i], scores[i]], atol=1e-6)
    table = review_table(y, scores)
    AGG_DIR.mkdir(exist_ok=True, parents=True)
    pd.DataFrame([{"model": raw, "schema": json.dumps(schema)}]).to_parquet(
        AGG_DIR / "scenario.parquet", index=False
    )
    table.to_parquet(AGG_DIR / "review_capacity.parquet", index=False)
    print(table.iloc[[0, 9, 19, 99]].to_string(index=False))


def restore(raw):
    booster = Booster()
    booster.load_model(bytearray(raw))
    booster.set_param({"nthread": 1})
    return booster


OUTSIDE = "Not at junction or within 20 metres"


def predict(booster, schema, values, validate=True):
    categories = schema["categories"]
    if any(values[k] not in categories[k] for k in CATEGORICAL):
        raise ValueError("Có giá trị nằm ngoài danh mục huấn luyện.")
    count = values["number_of_vehicles"]
    if validate:
        if not 1 <= count <= schema["maximum"] or count != int(count):
            raise ValueError("Số phương tiện nằm ngoài phạm vi huấn luyện.")
        if (
            any(values[k] not in (0, 1) for k in NUMERIC[1:])
            or sum(values[k] for k in NUMERIC[1:]) > count
        ):
            raise ValueError("Số loại phương tiện được chọn vượt quá tổng số phương tiện.")
        detail, control = values["junction_detail"], values["junction_control"]
        if "(missing)" not in (detail, control) and (detail == OUTSIDE) != (control == OUTSIDE):
            raise ValueError("Vị trí và hình thức điều khiển giao lộ chưa nhất quán.")
    vector = [float(values[k] == c) for k in CATEGORICAL for c in categories[k]]
    vector.extend(float(values[k]) for k in NUMERIC)
    batch = DMatrix(sparse.csr_matrix([vector], dtype=np.float32), nthread=1)
    before = float(booster.predict(batch)[0])
    contrib = booster.predict(batch, pred_contribs=True)[0]
    widths = [len(categories[k]) for k in CATEGORICAL] + [1] * len(NUMERIC)
    effects = np.add.reduceat(contrib[:-1], np.cumsum([0] + widths[:-1]))
    intercept, slope = schema["coefficients"]
    base = intercept + slope * float(contrib[-1])
    effects = effects.astype(float) * slope
    after = float(calibrate(before, (intercept, slope)))
    if not np.isclose(expit(base + effects.sum()), after, atol=2e-6):
        raise ValueError("Tổng đóng góp chưa khớp với dự đoán sau hiệu chuẩn.")
    return before, after, base, dict(zip(FEATURES, effects, strict=True))
