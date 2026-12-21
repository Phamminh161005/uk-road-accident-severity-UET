"""Cross-check RQ4 point estimates with a group-by-period OLS interaction."""
import numpy as np
import pandas as pd
import statsmodels.api as sm

from src.causal.did import OUT, ROOT, WINDOWS


def main():
    panel = pd.read_parquet(ROOT / "rq4_monthly.parquet")
    rows = []
    for r in pd.read_csv(OUT / "estimates.csv").itertuples():
        start, end = WINDOWS[r.window]
        sample = panel.loc[(panel.scope == r.scope) &
                           (panel.event_time.between(start, end) | (panel.event_time > 0))]
        pre = sample.loc[sample.post == 0].groupby("country")[r.metric].mean()
        scale = 1 if r.metric == "ksi_rate_adj" else pre.Wales / pre.England
        y = sample[r.metric] * np.where(sample.country == "England", scale, 1)
        x = sm.add_constant(sample[["treated", "post", "treatment"]].astype(float))
        coefficient = sm.OLS(y, x).fit().params["treatment"]
        rows.append(
            {
                "scope": r.scope,
                "window": r.window,
                "metric": r.metric,
                "interaction": coefficient,
                "did": r.did,
                "difference": coefficient - r.did,
            }
        )
    result = pd.DataFrame(rows)
    assert len(result) == 36 and result.difference.abs().max() < 1e-9
    result.to_csv(OUT / "regression_check.csv", index=False)
    print(len(result), result.difference.abs().max())


if __name__ == "__main__":
    main()
