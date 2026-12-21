"""Screen segment-level causal study candidates without imputing treatment."""
import pandas as pd

from src.config import PROCESSED_DIR, REPORTS_DIR

OUT = REPORTS_DIR / "causal" / "segment_feasibility"
COLUMNS = [
    "collision_index", "date", "hour", "local_authority_ons_district", "speed_limit",
    "light_conditions", "urban_or_rural_area", "location_easting_osgr",
    "location_northing_osgr", "ksi_adj", "ksi_raw",
]


def summarize(case, window, subset):
    geo = subset[["location_easting_osgr", "location_northing_osgr"]].notna().all(axis=1)
    return {
        "case": case,
        "window": window,
        "n": len(subset),
        "coordinates": int(geo.sum()),
        "ksi_raw": int(subset.ksi_raw.sum()),
        "ksi_adj": subset.ksi_adj.sum(),
    }


def main():
    d = pd.read_parquet(PROCESSED_DIR/"collision_analysis.parquet",columns=COLUMNS)
    if not d.collision_index.is_unique or d.date.isna().any():
        raise ValueError("Invalid collision keys or dates")
    wales = d.loc[d.local_authority_ons_district.str.startswith("W")]
    coventry = d.loc[d.local_authority_ons_district.eq("E08000026")]
    if wales.empty or coventry.empty:
        raise ValueError("Study areas unavailable")
    audit = [
        summarize("wales", "all_2021_2025", wales),
        summarize("wales", "urban_reported_20_or_30", wales.loc[
            wales.speed_limit.isin([20,30]) & wales.urban_or_rural_area.eq("Urban")]),
        summarize("wales", "pre_sep_2023", wales.loc[wales.date.lt("2023-09-01")]),
        summarize("wales", "post_sep_2023", wales.loc[wales.date.ge("2023-10-01")]),
        summarize("coventry", "all_2021_2025", coventry),
    ]
    windows = {
        "pre_full": ("2021-01-01","2024-05-01"),
        "rollout": ("2024-05-01","2024-08-01"),
        "operation": ("2024-08-01","2025-09-01"),
        "lights_back_on": ("2025-09-09","2026-01-01"),
        "same_season_pre": ("2023-08-01","2024-05-01"),
        "same_season_operation": ("2024-08-01","2025-05-01"),
    }
    overnight = coventry.loc[coventry.hour.between(1,4)]
    composition=[]
    for name,(start,end) in windows.items():
        sample=overnight.loc[overnight.date.ge(start)&overnight.date.lt(end)]
        audit.append(summarize("coventry_01_to_0459",name,sample))
        for light, rows in sample.groupby("light_conditions",observed=True,dropna=False):
            composition.append(
                {
                    "window": name,
                    "light_conditions": light,
                    "n": len(rows),
                    "ksi_adj": rows.ksi_adj.sum(),
                }
            )
    OUT.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(audit).to_csv(OUT/"coverage.csv",index=False)
    pd.DataFrame(composition).to_csv(OUT/"coventry_observed_lighting.csv",index=False)


if __name__ == "__main__":
    main()
