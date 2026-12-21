"""RQ4 pre-policy diagnostics. Run with python -m src.causal.pretrends."""


import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

from src.config import REPORTS_DIR

ROOT = REPORTS_DIR / "causal"
OUT = ROOT / "pretrends"
METRICS = {
    "n_ksi_adj": "Số vụ KSI ước tính",
    "n_collisions": "Số vụ có người thương vong",
    "ksi_rate_adj": "Tỷ lệ KSI điều chỉnh (%)",
    "injury_based_share": "Tỷ lệ ghi theo hệ thống dựa trên thương tích (%)",
}
PERIODS = {"full": ("2021-01","2023-08"), "from_2022": ("2022-01","2023-08"),
           "before_crash": ("2021-01","2023-04")}


def compare(pair, metric):
    count = metric in ("n_ksi_adj", "n_collisions")
    factor = pair.Wales.mean() / pair.England.mean() if count else 1.
    reference = pair.England * factor
    gap = pair.Wales - reference
    fit = sm.OLS(gap, sm.add_constant(np.arange(len(gap)))).fit(
        cov_type="HAC", cov_kwds={"maxlags": 3, "use_correction": True}, use_t=True)
    low, high = fit.conf_int().iloc[1]
    return {
        "months": len(gap),
        "scale": factor,
        "wales_mean": pair.Wales.mean(),
        "slope": fit.params.iloc[1],
        "lo95": low,
        "hi95": high,
        "mean_abs_gap": gap.abs().mean(),
        "yoy_gap_change": gap.diff(12).mean(),
    }, reference


def main():
    OUT.mkdir(exist_ok=True)
    panel = pd.read_parquet(ROOT / "rq4_monthly.parquet").query("phase == 'pre'")
    rows, series = [], []
    for scope, group in panel.groupby("scope"):
        for metric in METRICS:
            pair = group.pivot(index="month", columns="country", values=metric).sort_index()
            assert len(pair) == 32 and pair.notna().all().all()
            for window, (start, end) in PERIODS.items():
                part = pair.loc[start:end]
                stats, reference = compare(part, metric)
                rows.append(dict(scope=scope, metric=metric, window=window, **stats))
                if window == "full":
                    s = pair.assign(reference=reference, gap=pair.Wales-reference, scope=scope, metric=metric)
                    series.append(s.reset_index())
    series = pd.concat(series, ignore_index=True)
    series.to_csv(OUT / "monthly_comparison.csv", index=False)
    pd.DataFrame(rows).to_csv(OUT / "diagnostics.csv", index=False)
    for scope, subset in series.groupby("scope"):
        fig, axes = plt.subplots(2,2, figsize=(13,7.8), layout="constrained")
        for ax,(metric,title) in zip(axes.flat,METRICS.items()):
            d=subset[subset.metric.eq(metric)]
            ax.plot(d.month,d.Wales,color="#006d77",label="Wales")
            ax.plot(d.month,d.reference,"--",color="#aa4b14",label="England quy đổi" if metric.startswith("n_") else "England")
            ax.axvline(pd.Timestamp("2023-05-01"),color="#555",ls=":",lw=1)
            ax.set_title(title,loc="left",fontsize=12)
            ax.grid(axis="y",alpha=.2)
            ax.tick_params(axis="x",rotation=25)
            ax.legend(frameon=False,fontsize=9)
        fig.suptitle("So sánh theo tháng trước chính sách 20 mph",fontsize=17)
        fig.savefig(OUT / f"{scope}.png",dpi=145)
        plt.close(fig)


if __name__ == "__main__":
    main()
