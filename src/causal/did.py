"""RQ4 monthly DiD with calendar-aware Newey-West delta intervals."""
import numpy as np
import pandas as pd
from scipy.stats import t

from src.config import REPORTS_DIR

ROOT = REPORTS_DIR / "causal"
OUT = ROOT / "did"
METRICS = ["n_ksi_adj", "n_collisions", "ksi_rate_adj", "n_ksi_raw"]
WINDOWS = {"full": (-32, -1), "from_2022": (-20, -1), "before_crash": (-32, -5)}


def estimate(pair, count, lag=3):
    """Linearize the four means, including the estimated pre-period scaling."""
    pre = pair.loc[pair.index < 0]
    post = pair.loc[pair.index > 0]
    a, b = pre[["Wales", "England"]].mean()
    c, d = post[["Wales", "England"]].mean()
    scale = a / b if count else 1.0
    expected = a + scale * (d - b)
    effect = c - expected
    pre_gap = pre.Wales - scale * pre.England
    post_gap = post.Wales - scale * post.England
    influence = pd.concat([
        -(d / b if count else 1) * (pre_gap - pre_gap.mean()) / len(pre),
        (post_gap - post_gap.mean()) / len(post),
    ])
    # Excluded calendar months carry zero weight, including September 2023.
    u = influence.reindex(range(pre.index.min(), post.index.max()+1), fill_value=0).to_numpy()
    variance = u @ u + 2 * sum((1 - k/(lag+1)) * (u[k:] @ u[:-k]) for k in range(1, lag+1))
    n = len(influence)
    width = t.ppf(.975, n-2) * np.sqrt(variance * n/(n-2))
    return {
        "n_pre": len(pre),
        "n_post": len(post),
        "w_pre": a,
        "e_pre": b,
        "w_post": c,
        "e_post": d,
        "scale": scale,
        "expected": expected,
        "did": effect,
        "low": effect - width,
        "high": effect + width,
    }


def main():
    panel = pd.read_parquet(ROOT / "rq4_monthly.parquet")
    rows = []
    for scope, group in panel.groupby("scope"):
        for metric in METRICS:
            pair = group.pivot(index="event_time", columns="country", values=metric).sort_index()
            if list(pair.index) != list(range(-32, 28)) or pair.isna().any().any():
                raise ValueError("Incomplete month series")
            for window, (start, end) in WINDOWS.items():
                sample = pair.loc[pair.index.to_series().between(start, end) | (pair.index > 0)]
                result = estimate(sample, metric != "ksi_rate_adj")
                rows.append(dict(scope=scope, window=window, metric=metric, **result))
    OUT.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT / "estimates.csv", index=False)


if __name__ == "__main__":
    main()
