"""Prepare monthly Wales/England collision outcomes for RQ4."""

import numpy as np
import pandas as pd

from src.config import POLICY_DATE, PROCESSED_DIR, REPORTS_DIR, YEARS

COLUMNS = ["collision_index", "date", "local_authority_ons_district", "police_force",
           "urban_or_rural_area", "speed_limit", "ksi_adj", "ksi_raw", "collision_injury_based"]


def prepare(source):
    if source.collision_index.isna().any() or not source.collision_index.is_unique:
        raise ValueError("Missing or duplicate collision identifier")
    if not source.ksi_adj.between(0, 1).fillna(False).all():
        raise ValueError("Invalid adjusted KSI")
    if not source.ksi_raw.isin([0, 1]).all() or source.collision_injury_based.isna().any():
        raise ValueError("Invalid severity or reporting indicator")
    prefix = source.local_authority_ons_district.str[0]
    if not prefix.isin(["E", "W", "S"]).all():
        raise ValueError("Unknown location")
    df = source.loc[prefix.isin(["E", "W"])].copy()
    df["country"] = prefix.loc[df.index].map({"E": "England", "W": "Wales"})
    df["month"] = df.date.dt.to_period("M").dt.to_timestamp()
    months = pd.date_range(f"{min(YEARS)}-01-01", f"{max(YEARS)}-12-01", freq="MS")
    grid = pd.MultiIndex.from_product([["England", "Wales"], months], names=["country", "month"])
    if not df.month.isin(months).all() or df.groupby(["country", "month"]).ngroups != len(grid):
        raise ValueError("Check source coverage before treating absent months as zero")
    scopes = {"all_roads": df, "urban_20_30": df.loc[df.urban_or_rural_area.eq("Urban") &
                                                   df.speed_limit.isin([20, 30])],
              "without_dyfed_powys": df.loc[df.police_force.ne("Dyfed-Powys")]}
    if df.police_force.isna().any():
        raise ValueError("Unknown police force")
    panels = []
    for scope, rows in scopes.items():
        panel = rows.groupby(["country", "month"]).agg(
            n_collisions=("collision_index", "size"), n_ksi_adj=("ksi_adj", "sum"),
            n_ksi_raw=("ksi_raw", "sum"), n_injury_based=("collision_injury_based", "sum"),
        ).reindex(grid, fill_value=0).reset_index()
        month = panel.month
        start = pd.Timestamp(POLICY_DATE)
        event = (month.dt.year - start.year) * 12 + month.dt.month - start.month
        panel["event_time"] = event
        panel["phase"] = np.select([event < 0, event == 0], ["pre", "transition"], default="post")
        panel["treated"] = panel.country.eq("Wales").astype(int)
        panel["post"] = event.gt(0).astype("Int8").mask(event.eq(0))
        panel["treatment"] = panel.treated * panel.post
        denominator = panel.n_collisions.replace(0, np.nan)
        panel["ksi_rate_adj"] = 100 * panel.n_ksi_adj / denominator
        panel["injury_based_share"] = 100 * panel.n_injury_based / denominator
        panel.insert(0, "scope", scope)
        for country, sub in rows.groupby("country"):
            totals = panel.loc[panel.country.eq(country)]
            if totals.n_collisions.sum() != len(sub) or not np.isclose(
                totals.n_ksi_adj.sum(), sub.ksi_adj.sum(), rtol=0, atol=1e-8
            ):
                raise ValueError(f"Reconciliation failed for {country}, {scope}")
        panels.append(panel)
    return pd.concat(panels, ignore_index=True)


def main():
    source = pd.read_parquet(PROCESSED_DIR / "collision_analysis.parquet", columns=COLUMNS)
    panel = prepare(source)
    out = REPORTS_DIR / "causal"
    out.mkdir(exist_ok=True, parents=True)
    panel.to_parquet(out / "rq4_monthly.parquet", index=False)
    panel.to_csv(out / "rq4_monthly.csv", index=False, encoding="utf-8-sig")
    audit = panel.groupby(["scope", "country", "phase"], sort=False).agg(
        months=("month", "size"), n_collisions=("n_collisions", "sum"), n_ksi_adj=("n_ksi_adj", "sum")
    ).reset_index()
    audit.to_csv(out / "rq4_filter_counts.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
