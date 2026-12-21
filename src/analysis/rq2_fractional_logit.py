"""Fractional logit for road lighting among injury collisions after dark."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from patsy import build_design_matrices, dmatrices
from scipy.special import expit
from scipy.stats import t

from src.analysis.rq1_fractional_logit import FIELDS as RQ1_FIELDS
from src.causal.rq1_rq2_feasibility import BASE
from src.config import PROCESSED_DIR, REPORTS_DIR

LIGHT = {"Darkness - no lighting": 0, "Darkness - lights lit": 1}
AREA = "urban_or_rural_area"
FIELDS = [*RQ1_FIELDS, "speed_limit", "weather_conditions", "road_surface_conditions"]
STRATA = [*BASE, "speed_limit", "hour_band"]
OUT = REPORTS_DIR / "rq2"


def supported_rows(frame, minimum=10):
    arm_n = frame.groupby([*STRATA, "lit"], observed=True).lit.transform("size")
    groups = frame.assign(arm_n=arm_n).groupby(STRATA, observed=True)
    return groups.lit.transform("nunique").eq(2) & groups.arm_n.transform("min").ge(minimum)


def fit(frame, sample):
    frame = frame.copy()
    frame[FIELDS] = frame[FIELDS].astype(str)
    terms = [f"lit * C({AREA})", *(f"C({name})" for name in FIELDS if name != AREA)]
    formula = "ksi_adj ~ " + " + ".join(terms)
    y, design = dmatrices(formula, frame, return_type="dataframe")
    x = design.to_numpy()
    if np.linalg.matrix_rank(x.T @ x) != x.shape[1]:
        raise ValueError(f"Rank-deficient design: {sample}")
    model = sm.GLM(y, design, family=sm.families.Binomial()).fit(
        cov_type="cluster", cov_kwds={"groups": frame.police_force}, use_t=True)
    if not model.converged:
        raise ValueError(f"Fractional logit did not converge: {sample}")
    cov = np.asarray(model.cov_params())
    clusters = frame.police_force.nunique()
    critical = t.ppf(.975, clusters-1)
    rows = []
    for area, group in [("all", frame), *frame.groupby(AREA, observed=True)]:
        means, gradients = [], []
        for arm in (0, 1):
            scenario = group.assign(lit=arm)
            mat = np.asarray(build_design_matrices([design.design_info], scenario)[0])
            pred = expit(mat @ model.params)
            means.append(100 * pred.mean())
            gradients.append(100 * ((pred * (1-pred)) @ mat) / len(mat))
        names = ["no_lighting", "lights_lit", "lit_minus_no_lighting_pp"]
        for metric, value, gradient in zip(
            names, [*means, means[1]-means[0]],
            [*gradients, gradients[1]-gradients[0]], strict=True
        ):
            variance = gradient @ cov @ gradient
            tol = 1e-12 * np.linalg.norm(cov) * (gradient @ gradient)
            if variance < -tol:
                raise ValueError("Negative contrast variance")
            width = critical * np.sqrt(max(0, variance))
            rows.append(
                {
                    "sample": sample,
                    "area": area,
                    "metric": metric,
                    "value": value,
                    "lower": value - width,
                    "upper": value + width,
                    "n": len(group),
                    "n_lit": int(group.lit.sum()),
                    "clusters": clusters,
                }
            )
    ci = model.conf_int().to_numpy()
    vif = np.r_[np.nan, np.diag(np.linalg.inv(np.corrcoef(x[:, 1:], rowvar=False)))]
    terms = pd.DataFrame(
        {
            "sample": sample,
            "term": design.columns,
            "odds_ratio": np.exp(model.params),
            "lower": np.exp(ci[:, 0]),
            "upper": np.exp(ci[:, 1]),
            "p": model.pvalues,
            "vif": vif,
        }
    )
    return pd.DataFrame(rows), terms


def main():
    cols = ["collision_index", "ksi_adj", "police_force", "light_conditions", "hour",
            *[field for field in FIELDS if field != "hour_band"]]
    data = pd.read_parquet(PROCESSED_DIR / "collision_analysis.parquet", columns=cols)
    if not data.collision_index.is_unique or not data.ksi_adj.between(0, 1).all():
        raise ValueError("Invalid collision keys or KSI values")
    selected = data.loc[data.light_conditions.isin(LIGHT)].copy()
    selected["lit"] = selected.light_conditions.map(LIGHT).astype(int)
    selected["hour_band"] = selected.hour // 4
    complete = selected.dropna(subset=FIELDS+["police_force"]).copy()
    samples = {"selected": selected, "complete": complete,
               "common_support": complete.loc[supported_rows(complete)]}
    counts, estimates, terms = [], [], []
    for label, frame in samples.items():
        for area, group in [("all", frame), *frame.groupby(AREA, observed=True)]:
            for arm, subset in group.groupby("lit"):
                counts.append(
                    {
                        "sample": label,
                        "area": area,
                        "lit": arm,
                        "n": len(subset),
                        "ksi_sum": subset.ksi_adj.sum(),
                        "ksi_pct": 100 * subset.ksi_adj.mean(),
                    }
                )
        if label != "selected":
            contrasts, coefs = fit(frame, label)
            estimates.append(contrasts)
            terms.append(coefs)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(counts).to_csv(OUT/"sample_counts.csv", index=False)
    pd.concat(estimates).to_csv(OUT/"standardized_ksi.csv", index=False)
    pd.concat(terms).to_csv(OUT/"model_terms.csv", index=False)


if __name__ == "__main__":
    main()
