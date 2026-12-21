"""Time-split XGBoost prediction of adjusted KSI and TreeSHAP for RQ3."""
import argparse
import json

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBRegressor

from src.config import PROCESSED_DIR, RANDOM_SEED, REPORTS_DIR

OUT = REPORTS_DIR / "rq3"
CATEGORICAL = [
    "country", "month", "hour", "day_of_week", "first_road_class", "road_type",
    "speed_limit", "junction_detail", "junction_control", "pedestrian_crossing",
    "light_conditions", "weather_conditions", "road_surface_conditions", "urban_or_rural_area",
]
NUMERIC = [
    "number_of_vehicles", "has_car", "has_motorcycle", "has_pedal_cycle",
    "has_bus_coach", "has_light_goods", "has_heavy_goods", "has_escooter",
]
FEATURES = CATEGORICAL + NUMERIC


def precision_recall(y, score):
    """Evaluate expected positive mass at distinct score thresholds."""
    order = np.argsort(-score, kind="stable")
    ranked = score[order]
    last = np.flatnonzero(np.r_[ranked[1:] != ranked[:-1], True])
    tp = np.cumsum(y[order])[last]
    return ranked[last], tp / (last + 1), np.clip(tp / y.sum(), 0, 1)


def evaluate(y, raw, score, threshold):
    results = {}
    for target, prefix in [(y, "adjusted"), (raw, "raw")]:
        _, precision, recall = precision_recall(target, score)
        ap = np.diff(np.r_[0, recall]) @ precision
        positive = score >= threshold
        tp = target[positive].sum()
        results.update({f"{prefix}_ap": ap,
                        f"{prefix}_precision": tp / max(positive.sum(), 1),
                        f"{prefix}_recall": tp / target.sum(),
                        f"{prefix}_f1": 2 * tp / (positive.sum() + target.sum())})
    p = np.clip(score, 1e-7, 1-1e-7)
    results["log_loss"] = -np.mean(y*np.log(p) + (1-y)*np.log1p(-p))
    results["mse"] = np.mean((y-score)**2)
    results["prediction_mean"] = score.mean()
    results["adjusted_ksi_mean"] = y.mean()
    return results


def main(calibration_only=False, web_only=False):
    # XGBoost pred_contribs computes TreeSHAP directly.
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = pd.read_parquet(PROCESSED_DIR/"collision_analysis.parquet",
                           columns=["collision_index", "collision_year", "ksi_raw", "ksi_adj", *FEATURES])
    assert data.collision_index.is_unique and data.ksi_adj.between(0, 1).all()
    train = data[data.collision_year.between(2021, 2023)]
    validation = data[data.collision_year.eq(2024)]
    test = data[data.collision_year.eq(2025)]
    frames = [train, validation, test]
    assert sum(map(len, frames)) == len(data) and all(map(len, frames))
    csr = lambda x: sparse.csr_matrix(x.to_numpy(dtype=np.float32))
    encoder = OneHotEncoder(handle_unknown="ignore", dtype=np.float32)
    def categories(frame):
        return frame[CATEGORICAL].astype("string").fillna("(missing)")
    encoder.fit(categories(train))
    matrices = [sparse.hstack([encoder.transform(categories(d)), csr(d[NUMERIC])], format="csr")
                for d in frames]
    y_train, y_val, y_test = [d.ksi_adj.to_numpy() for d in frames]
    x_train, x_val, x_test = matrices

    # The regressor interface passes soft labels through to the logistic objective.
    model = XGBRegressor(objective="binary:logistic", eval_metric="logloss", n_estimators=600,
                         max_depth=5, learning_rate=.05, subsample=.85, colsample_bytree=.85,
                         tree_method="hist", early_stopping_rounds=25, random_state=RANDOM_SEED,
                         n_jobs=4)
    model.fit(x_train, y_train, eval_set=[(x_val, y_val)], verbose=False)
    if web_only:
        from src.analysis.scenario import export_dashboard
        export_dashboard(model, encoder, train, validation, test, x_val, x_test, OUT)
        return
    if calibration_only:
        from src.analysis.rq3_calibration import export_calibration
        val_score, test_score = model.predict(x_val), model.predict(x_test)
        original = pd.read_csv(OUT/"metrics.csv").query("model=='xgboost'").iloc[0]
        saved_trees = json.loads((OUT/"features.json").read_text(encoding="utf8"))["trees"]
        if model.best_iteration+1 != saved_trees or not np.isclose(test_score.mean(), original.prediction_mean):
            raise ValueError("Recreated XGBoost disagrees with original RQ3")
        export_calibration(y_val, val_score, y_test, test.ksi_raw.to_numpy(),
                           test_score, OUT/"recalibration")
        return
    # Weighted duplicate rows give the fractional binomial loss in sklearn.
    labels = np.r_[np.ones(len(train)), np.zeros(len(train))]
    weights = np.r_[y_train, 1-y_train]
    baseline = LogisticRegression(max_iter=500, random_state=RANDOM_SEED)
    baseline.fit(sparse.vstack([x_train, x_train], format="csr"), labels, sample_weight=weights)
    models = {
        "training_mean": (np.full(len(validation), y_train.mean()), np.full(len(test), y_train.mean())),
        "fractional_logit": (baseline.predict_proba(x_val)[:, 1], baseline.predict_proba(x_test)[:, 1]),
        "xgboost": (model.predict(x_val), model.predict(x_test)),
    }
    rows, bins = [], []
    for name, (val, scores) in models.items():
        threshold, precision, recall = precision_recall(y_val, val)
        f1 = 2 * precision * recall / np.maximum(precision+recall, 1e-15)
        choice = int(np.argmax(f1))
        cutoff = threshold[choice]
        rows.append(dict(model=name, threshold=cutoff, validation_f1=f1[choice],
                         **evaluate(y_test, test.ksi_raw.to_numpy(), scores, cutoff)))
        calibration = pd.DataFrame({"prediction":scores, "observed":y_test})
        calibration["bin"] = pd.qcut(calibration.prediction, 10, duplicates="drop") if name != "training_mean" else "all"
        for group, d in calibration.groupby("bin", observed=True):
            bins.append(
                {
                    "model": name,
                    "bin": str(group),
                    "n": len(d),
                    "predicted": d.prediction.mean(),
                    "observed": d.observed.mean(),
                }
            )

    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT/"metrics.csv",index=False)
    pd.DataFrame(bins).to_csv(OUT/"calibration.csv",index=False)
    pd.DataFrame(
        [
            {"split": k, "n": len(d), "adjusted_ksi": d.ksi_adj.mean(), "raw_ksi": d.ksi_raw.mean()}
            for k, d in zip(["train", "validation", "test"], frames)
        ]
    ).to_csv(OUT / "splits.csv", index=False)
    (OUT/"features.json").write_text(json.dumps({"categorical":CATEGORICAL,"numeric":NUMERIC,
        "trees":model.best_iteration+1,"seed":RANDOM_SEED}, indent=2),encoding="utf-8")
    from xgboost import DMatrix
    idx = np.random.default_rng(RANDOM_SEED).choice(len(test), min(5000,len(test)),replace=False)
    booster = model.get_booster()[:model.best_iteration+1]
    # TreeSHAP on the same sparse representation used for training.
    batch = DMatrix(x_test[idx])
    values = booster.predict(batch,pred_contribs=True)
    margins = booster.predict(batch,output_margin=True)
    np.testing.assert_allclose(values.sum(axis=1),margins,atol=2e-4)
    np.testing.assert_allclose(1/(1+np.exp(-margins)),models["xgboost"][1][idx],atol=1e-6)
    widths = [len(categories) for categories in encoder.categories_] + [1]*len(NUMERIC)
    offsets = np.r_[0,np.cumsum(widths)]
    importance = []
    for i, name in enumerate(FEATURES):
        contribution = values[:,offsets[i]:offsets[i+1]].sum(axis=1)
        importance.append({"feature": name, "mean_abs_shap": np.abs(contribution).mean()})
        if name in {"speed_limit","light_conditions"}:
            groups = pd.DataFrame({"level":test.iloc[idx][name].astype(str).to_numpy(),"shap":contribution})
            groups.groupby("level").shap.agg(["size","mean"]).to_csv(OUT/f"shap_{name}.csv")
    ranking = pd.DataFrame(importance).sort_values("mean_abs_shap",ascending=False)
    ranking.to_csv(OUT/"shap_importance.csv",index=False)
    fig, ax = plt.subplots(figsize=(9,5),layout="constrained")
    top = ranking.head(10).iloc[::-1]
    ax.barh(top.feature,top.mean_abs_shap,color="#555")
    ax.set_xlabel("Giá trị SHAP tuyệt đối trung bình (log-odds)")
    ax.set_title(f"10 biến đóng góp nhiều nhất vào dự đoán · {len(idx):,} vụ năm 2025")
    fig.savefig(OUT/"shap_top10.png",dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calibration-only", action="store_true")
    parser.add_argument("--web-only", action="store_true", help="Recreate and verify model for Streamlit")
    args = parser.parse_args()
    if args.web_only and args.calibration_only:
        parser.error("Choose one export mode")
    main(args.calibration_only, args.web_only)
