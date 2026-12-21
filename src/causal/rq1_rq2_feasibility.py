"""Assess observed support for RQ1 and RQ2 among police-recorded injury collisions."""
import pandas as pd

from src.config import PROCESSED_DIR, REPORTS_DIR

OUT = REPORTS_DIR / "causal" / "rq1_rq2"
BASE = ["country", "collision_year", "first_road_class", "road_type", "urban_or_rural_area"]


def main():
    d = pd.read_parquet(PROCESSED_DIR / "collision_analysis.parquet", columns=[
        "collision_index", "ksi_adj", "speed_limit", "light_conditions", "hour", *BASE])
    assert d.collision_index.is_unique and d.ksi_adj.between(0, 1).all()
    OUT.mkdir(parents=True, exist_ok=True)
    summaries, supports = [], []
    for rq, label, levels in [
        ("RQ1","speed_limit",[30,20]),
        ("RQ2","light_conditions",["Darkness - no lighting","Darkness - lights lit"]),
    ]:
        sample = d.loc[d[label].isin(levels)].copy()
        sample["arm"] = sample[label].eq(levels[1]).astype(int)
        sample["hour_band"] = sample.hour // 4
        keys = BASE if rq == "RQ1" else [*BASE, "speed_limit", "hour_band"]
        for arm, rows in sample.groupby("arm"):
            summaries.append(
                {
                    "rq": rq,
                    "arm": arm,
                    "exposure": levels[arm],
                    "n": len(rows),
                    "n_ksi_adj": rows.ksi_adj.sum(),
                    "ksi_pct": 100 * rows.ksi_adj.mean(),
                }
            )
        complete = sample.dropna(subset=keys)
        cells = complete.groupby(keys+["arm"], observed=True).size().unstack(fill_value=0)
        cells.columns=["n_control","n_exposed"]
        cells.to_csv(OUT / f"{rq}_strata.csv")
        for area, sub in [("all",cells), *cells.groupby(level="urban_or_rural_area",observed=True)]:
            total = sub.sum(axis=1)
            denominator = len(sample) if area=="all" else sample.urban_or_rural_area.eq(area).sum()
            for minimum in [1,10]:
                valid = sub.min(axis=1)>=minimum
                supports.append(
                    {
                        "rq": rq,
                        "area": area,
                        "minimum": minimum,
                        "eligible": denominator,
                        "complete": total.sum(),
                        "supported": total[valid].sum(),
                        "pct": 100 * total[valid].sum() / denominator,
                    }
                )
        assert cells.to_numpy().sum()==len(complete)
    pd.DataFrame(summaries).to_csv(OUT/"arms.csv",index=False)
    pd.DataFrame(supports).to_csv(OUT/"support.csv",index=False)


if __name__ == "__main__":
    main()
