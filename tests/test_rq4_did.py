import numpy as np
import pandas as pd

from src.causal.did import OUT, ROOT, estimate


def test_monthly_did():
    data = pd.read_csv(ROOT / "rq4_monthly.csv")
    estimates = pd.read_csv(OUT / "estimates.csv")
    assert len(estimates) == 36
    for r in estimates.itertuples():
        d = data[data.scope == r.scope]
        pre = d[d.phase == "pre"]
        if r.window == "from_2022":
            pre = pre[pre.month >= "2022-01-01"]
        if r.window == "before_crash":
            pre = pre[pre.month < "2023-05-01"]
        post = d[d.phase == "post"]
        a = pre.groupby("country")[r.metric].mean()
        b = post.groupby("country")[r.metric].mean()
        expected = a.Wales * b.England / a.England
        if r.metric == "ksi_rate_adj":
            expected = a.Wales + b.England - a.England
        assert np.isclose(b.Wales - expected, r.did)
        assert r.low <= r.did <= r.high
        assert r.n_post == 27 and r.n_pre == len(pre) / 2


def test_constant_ratio():
    x = pd.DataFrame({"England": [10,20,99,30,40], "Wales": [5,10,0,15,20]}, index=range(-2,3))
    r = estimate(x, True)
    assert r["low"] == r["high"] == r["did"] == 0
