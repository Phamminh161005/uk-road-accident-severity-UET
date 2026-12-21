"""Fractional logit and standardized contrasts for RQ1."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from patsy import dmatrices
from scipy.special import expit
from scipy.stats import t

from src.causal.rq1_rq2_feasibility import BASE
from src.config import PROCESSED_DIR, REPORTS_DIR

FIELDS = [*BASE, "junction_detail", "month", "hour_band"]
OUT = REPORTS_DIR / "rq1"


def fit(frame, label):
    for column in FIELDS:
        frame[column] = frame[column].astype(str)
    formula = "ksi_adj ~ speed20 + " + " + ".join(f"C({c})" for c in FIELDS)
    y, design = dmatrices(formula, frame, return_type="dataframe")
    x = design.to_numpy()
    model = sm.GLM(y, design, family=sm.families.Binomial()).fit(
        cov_type="cluster", cov_kwds={"groups": frame.police_force}, use_t=True)
    if not model.converged or np.linalg.matrix_rank(x.T @ x) != x.shape[1]:
        raise ValueError(f"Model did not converge or design is rank deficient: {label}")
    covariance = np.asarray(model.cov_params())
    df = frame.police_force.nunique() - 1
    critical = t.ppf(.975, df)
    averages, gradients = [], []
    matrix = x.copy()
    speed_column = design.columns.get_loc('speed20')
    for speed20 in (0, 1):
        matrix[:, speed_column] = speed20
        pred = expit(matrix @ model.params)
        averages.append(100 * pred.mean())
        gradients.append(100 * ((pred * (1 - pred)) @ matrix) / len(frame))
    contrasts = []
    for name, val, gradient in [
        ("30_mph", averages[0], gradients[0]), ("20_mph", averages[1], gradients[1]),
        ("20_minus_30_pp", averages[1] - averages[0], gradients[1] - gradients[0]),
    ]:
        variance = gradient @ covariance @ gradient
        tolerance = 1e-12 * np.linalg.norm(covariance) * (gradient @ gradient)
        if variance < -tolerance:
            raise ValueError('Negative variance for standardized contrast')
        se = np.sqrt(max(variance, 0))
        contrasts.append(
            {
                "sample": label,
                "metric": name,
                "value": val,
                "lower": val - critical * se,
                "upper": val + critical * se,
                "n": len(frame),
                "n20": int(frame.speed20.sum()),
                "clusters": df + 1,
            }
        )
    term_ci = np.asarray(model.conf_int())
    # Diagonal of the inverse correlation matrix gives the VIF of each column.
    correlation = np.corrcoef(x[:, 1:], rowvar=False)
    vif = np.r_[np.nan, np.diag(np.linalg.inv(correlation))]
    terms = pd.DataFrame(
        {
            "sample": label,
            "term": design.columns,
            "coefficient": model.params,
            "odds_ratio": np.exp(model.params),
            "lower": np.exp(term_ci[:, 0]),
            "upper": np.exp(term_ci[:, 1]),
            "p": model.pvalues,
            "vif": vif,
        }
    )
    return pd.DataFrame(contrasts), terms


def main():
    data = pd.read_parquet(PROCESSED_DIR / "collision_analysis.parquet", columns=[
        "collision_index", "ksi_adj", "speed_limit", "police_force", "hour",
        "month", "junction_detail", *BASE])
    if not data.collision_index.is_unique or not data.ksi_adj.between(0, 1).all():
        raise ValueError("Invalid collision keys or KSI values")
    selected = data.loc[data.speed_limit.isin([20, 30])].copy()
    selected["speed20"] = selected.speed_limit.eq(20).astype(int)
    selected["hour_band"] = selected.hour // 4
    complete = selected.dropna(subset=FIELDS+["police_force"]).copy()
    cells = complete.groupby([*BASE, "speed20"], observed=True).speed20.transform("size")
    arms = complete.assign(arm_n=cells).groupby(BASE, observed=True)
    eligible = arms.speed20.transform("nunique").eq(2) & arms.arm_n.transform("min").ge(10)
    samples = {"selected": selected, "complete": complete, "common_support": complete.loc[eligible]}
    OUT.mkdir(parents=True, exist_ok=True)
    counts, contrasts, terms = [], [], []
    for label, frame in samples.items():
        for mph, group in frame.groupby("speed_limit", observed=True):
            counts.append(
                {
                    "sample": label,
                    "mph": mph,
                    "n": len(group),
                    "ksi_sum": group.ksi_adj.sum(),
                    "ksi_pct": 100 * group.ksi_adj.mean(),
                }
            )
        if label != "selected":
            prediction, model = fit(frame.copy(), label)
            contrasts.append(prediction)
            terms.append(model)
    pd.DataFrame(counts).to_csv(OUT/"sample_counts.csv", index=False)
    pd.concat(contrasts).to_csv(OUT/"standardized_ksi.csv", index=False)
    pd.concat(terms).to_csv(OUT/"model_terms.csv", index=False)


if __name__ == "__main__":
    main()
