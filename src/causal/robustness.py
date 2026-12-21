"""RQ4 sensitivity analysis. Run python -m src.causal.robustness."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.causal.did import ROOT, estimate
from src.config import PROCESSED_DIR

OUT = ROOT / "robustness"


def main():
    OUT.mkdir(exist_ok=True)
    data = pd.read_parquet(PROCESSED_DIR / "collision_analysis.parquet", columns=[
        "date", "local_authority_ons_district", "ksi_adj", "police_force"])
    data["country"] = data.local_authority_ons_district.str[0].map({"W":"Wales","E":"England","S":"Scotland"})
    data = data.dropna(subset=["country"]).copy()
    data["event"] = (data.date.dt.year-2023)*12 + data.date.dt.month-9

    def monthly(frame):
        return frame.groupby(["event","country"]).ksi_adj.sum().unstack().sort_index()

    countries = monthly(data)
    pair = countries[["Wales", "England"]]
    primary = estimate(pair, True)
    earlier = pd.read_csv(ROOT / "did" / "estimates.csv")
    base = earlier.query("scope=='all_roads' and window=='full' and metric=='n_ksi_adj'").iloc[0]
    assert np.isclose(primary["did"], base.did)
    rows = []

    def add(test, name, sample, lag=3):
        fit = estimate(sample, True, lag)
        rows.append(dict(test=test, variant=name, lag=lag, **fit))
        return fit

    # Calendar blocks share the same 32-month reference.
    for start,end in [(1,6),(7,12),(13,18),(19,24),(25,27)]:
        add("event", f"{start}-{end}",pair[(pair.index<0)|pair.index.to_series().between(start,end)])
    event = pd.DataFrame(rows)
    assert np.isclose(np.average(event.did, weights=event.n_post),base.did)
    # Two pseudo-interventions one and 1.5 years before rollout with symmetric windows.
    for shift in [-18,-12]:
        fake = pair.copy()
        fake.index = fake.index-shift
        fake = fake.loc[-11:11]
        assert fake.index.max()+shift < 0
        add("placebo", str(pd.Period("2023-09","M")+shift), fake)
    # Compare England with and without London using pre-existing geographic boundaries.
    london = data.local_authority_ons_district.str.startswith("E09")
    assert london.any() and data.loc[london,"country"].eq("England").all()
    alt = monthly(data.loc[~london])
    assert alt.Wales.equals(pair.Wales)
    add("control","England excluding London",alt)
    scotland = countries[["Wales","Scotland"]].rename(columns={"Scotland":"England"})
    add("control","Scotland",scotland)
    from src.causal.pretrends import compare
    controls = []
    for name, comparison in [("England",pair),("England excluding London",alt),("Scotland",scotland)]:
        for start in [-32,-20]:
            stats, _ = compare(comparison.loc[start:-1,["England","Wales"]], "n_ksi_adj")
            controls.append(dict(control=name,start=start,**stats))
    pd.DataFrame(controls).to_csv(OUT/"control_pretrends.csv",index=False)
    for lag in [0,3,6,12]:
        add("HAC","all_roads",pair,lag)
    # Include September by splitting at the effective date. Express each observed
    # partial month as its fraction of a month before forming period means.
    pre = data.date.lt("2023-09-17")
    sums = data.groupby([pre,"country"]).ksi_adj.sum().unstack()
    a = sums.loc[True]/(32+16/30)
    b = sums.loc[False]/(27+14/30)
    split = b.Wales - a.Wales*b.England/a.England
    pd.DataFrame(
        [
            {
                "before_months": 32 + 16 / 30,
                "after_months": 27 + 14 / 30,
                "observed": b.Wales,
                "expected": b.Wales - split,
                "did": split,
            }
        ]
    ).to_csv(OUT / "transition.csv", index=False)
    pd.DataFrame(rows).to_csv(OUT/"checks.csv",index=False)
    fig, ax = plt.subplots(figsize=(8,3.8),layout="constrained")
    x=np.arange(len(event))
    ax.errorbar(x,event.did,yerr=[event.did-event.low,event.high-event.did],fmt="o",capsize=5,color="#146a70")
    ax.axhline(0,color="gray",ls="--")
    ax.set_xticks(x,event.variant)
    ax.set_xlabel("Tháng kể từ 10/2023 (tháng thứ 1)")
    ax.set_ylabel("Chênh lệch số vụ KSI mỗi tháng")
    ax.set_title("Wales so với mức dự kiến theo England")
    fig.savefig(OUT/"event.png",dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
