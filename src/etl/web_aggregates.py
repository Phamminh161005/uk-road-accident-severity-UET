"""Build map, time, factor, casualty and research aggregates for Streamlit."""

from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

from src.analysis.exploration import DRIVER_AGES, PEOPLE, ROAD, VEHICLE_COUNTS
from src.config import AGG_DIR, PROCESSED_DIR, REFERENCE_DIR, REPORTS_DIR
from src.etl.aggregate import overview_monthly

KEYS = ["collision_year", "country"]
DERIVED = {"min_driver_age_band", "vehicles_band"}
ROAD_INPUT = sorted((set(ROAD.values()) - DERIVED) | {"number_of_vehicles", "min_driver_age"})
MAP_FILTERS = ["collision_severity", "road_type", "weather_conditions"]
GRID_M = 20000
RESULTS = {
    "rq1": "rq1/standardized_ksi.csv",
    "rq1_counts": "rq1/sample_counts.csv",
    "rq2_counts": "rq2/sample_counts.csv",
    "rq2_terms": "rq2/model_terms.csv",
    "rq2": "rq2/standardized_ksi.csv",
    "rq3_metrics": "rq3/metrics.csv",
    "rq3_shap": "rq3/shap_importance.csv",
    "rq3_splits": "rq3/splits.csv",
    "rq4_pre": "causal/pretrends/diagnostics.csv",
    "rq4_monthly": "causal/rq4_monthly.csv",
    "rq4": "causal/did/estimates.csv",
    "rq3_recalibration": "rq3/recalibration/comparison.csv",
    "rq3_calibration_bins": "rq3/recalibration/bins.csv",
    "rq4_seasonality": "causal/diagnostics/seasonality.csv",
    "rq4_residual_acf": "causal/diagnostics/residual_acf.csv",
    "rq4_local_control": "causal/local_control/comparison.csv",
    "rq4_measurement": "causal/diagnostics/measurement_bridge.csv",
    "rq4_force_change": "causal/diagnostics/measurement_force_change.csv",
}


def totals(frame, keys):
    result = (
        frame.groupby(keys, observed=True, dropna=False)
        .agg(n=("ksi_adj", "size"), ksi_adj=("ksi_adj", "sum"))
        .reset_index()
    )
    if result.n.sum() != len(frame) or not np.isclose(result.ksi_adj.sum(), frame.ksi_adj.sum()):
        raise ValueError(f"Aggregation lost records: {keys}")
    return result


def exploration_tables(frame, people=False):
    """Precompute one- and two-way counts. Never publish sparse full-record combinations."""
    features = list(PEOPLE.values() if people else ROAD.values())
    data = frame[KEYS + ["ksi_adj", "ksi_raw"]].copy()
    if people:
        features.append("casualty_severity")
    else:
        frame = frame.assign(
            vehicles_band=pd.cut(
                frame.number_of_vehicles, [0, 1, 2, 3, 100], labels=VEHICLE_COUNTS
            ),
            min_driver_age_band=pd.cut(
                frame.min_driver_age, [0, 16, 24, 34, 44, 54, 64, 74, 120], labels=DRIVER_AGES
            ),
        )
    for field in features:
        data[field] = frame[field].astype("string").fillna("(missing)").astype("category")
    expected = [len(data), data.ksi_adj.sum(), data.ksi_raw.sum()]

    def aggregate(field, other=None):
        keys = KEYS + [field] + ([other] if other else [])
        result = (
            data.groupby(keys, observed=True, dropna=False)
            .agg(n=("ksi_adj", "size"), ksi_adj=("ksi_adj", "sum"), ksi_raw=("ksi_raw", "sum"))
            .reset_index()
        )
        if not np.allclose(result[["n", "ksi_adj", "ksi_raw"]].sum(), expected, rtol=1e-12):
            raise ValueError(f"Totals changed for {keys}")
        result["factor"] = field
        result["level"] = result.pop(field).astype("string")
        if other:
            result["second"] = other
            result["value"] = result.pop(other).astype("string")
        return result

    singles = [aggregate(f) for f in features if f != "casualty_severity"]
    pairs = [aggregate(a, b) for a, b in combinations(features, 2)]
    return pd.concat(singles, ignore_index=True), pd.concat(pairs, ignore_index=True)


def map_cells(collision):
    """Preserve unmappable rows separately for filter-specific coverage counts."""
    columns = ["location_easting_osgr", "location_northing_osgr", "latitude", "longitude"]
    district = "local_authority_ons_district"
    frame = collision[KEYS + MAP_FILTERS + columns + [district, "ksi_adj"]].copy()
    for field in MAP_FILTERS:
        frame[field] = frame[field].astype("string").fillna("(missing)")
    codes = pd.read_csv(REFERENCE_DIR / "codebook.csv")
    lookup = codes.loc[codes.field.eq(district)].set_index("code").label
    frame["district"] = (
        frame[district].map(lookup).fillna(frame[district]) + " (" + frame[district] + ")"
    )
    unknown = ~frame[district].isin(lookup.index)
    frame.loc[unknown, "district"] = frame.loc[unknown, district]
    ok = frame[columns].notna().all(axis=1)
    for dest, col in zip(["east_cell", "north_cell"], columns[:2], strict=True):
        frame[dest] = (frame[col] // GRID_M).where(ok).astype("Int16")
    return totals(frame, KEYS + MAP_FILTERS + ["district", "east_cell", "north_cell"])


def grid_geometry(cells):
    """Transform British National Grid corners and centres for MapLibre."""
    from pyproj import Transformer

    grid = cells[["east_cell", "north_cell"]].dropna().drop_duplicates().reset_index(drop=True)
    project = Transformer.from_crs(27700, 4326, always_xy=True)
    for key, x, y in [("centre", 0.5, 0.5), ("sw", 0, 0), ("se", 1, 0), ("ne", 1, 1), ("nw", 0, 1)]:
        lon, lat = project.transform(
            (grid.east_cell.to_numpy(dtype=float) + x) * GRID_M,
            (grid.north_cell.to_numpy(dtype=float) + y) * GRID_M,
            errcheck=True,
        )
        grid[key + "_lon"], grid[key + "_lat"] = lon, lat
    return grid


def time_groups(collision):
    light = collision.light_conditions.astype("string")
    frame = collision.assign(daylight=light.str.split(" - ").str[0].fillna("(missing)"))
    return totals(frame, KEYS + ["hour", "day_of_week", "daylight"])


def policy_periods(panel):
    """Apply the existing DiD estimator to consecutive post-policy periods."""
    from src.causal.did import estimate

    rows = []
    for scope, group in panel.groupby("scope"):
        for metric in ("n_ksi_adj", "n_collisions", "ksi_rate_adj"):
            pair = group.pivot(index="event_time", columns="country", values=metric).sort_index()
            if list(pair.index) != list(range(-32, 28)) or pair.isna().any().any():
                raise ValueError("Incomplete policy panel")
            for start in range(1, 28, 6):
                stop = min(start + 5, 27)
                period = pair.loc[(pair.index < 0) | pair.index.to_series().between(start, stop)]
                result = estimate(period, metric != "ksi_rate_adj")
                rows.append(dict(scope=scope, metric=metric, start=start, stop=stop, **result))
    return pd.DataFrame(rows)


def main():
    columns = set(
        KEYS
        + ROAD_INPUT
        + MAP_FILTERS
        + [
            "ksi_adj",
            "ksi_raw",
            "collision_index",
            "number_of_casualties",
            "month",
            "hour",
            "day_of_week",
            "local_authority_ons_district",
            "location_easting_osgr",
            "location_northing_osgr",
            "latitude",
            "longitude",
        ]
    )
    collision = pd.read_parquet(
        PROCESSED_DIR / "collision_analysis.parquet", columns=sorted(columns)
    )
    people = pd.read_parquet(
        PROCESSED_DIR / "casualty_analysis.parquet",
        columns=KEYS + list(PEOPLE.values()) + ["ksi_adj", "ksi_raw", "casualty_severity"],
    )
    AGG_DIR.mkdir(parents=True, exist_ok=True)
    cells = map_cells(collision)
    road, road_pairs = exploration_tables(collision)
    person, person_pairs = exploration_tables(people, people=True)
    tables = {
        "overview_monthly": overview_monthly(collision),
        "map_districts": cells,
        "map_grid": grid_geometry(cells),
        "time_light": time_groups(collision),
        "road_pairs": road_pairs,
        "casualty_pairs": person_pairs,
        "road_factors": road,
        "casualty_factors": person,
    }
    for name, path in RESULTS.items():
        tables[f"research_{name}"] = pd.read_csv(REPORTS_DIR / Path(path))
    tables["research_rq4_periods"] = policy_periods(tables["research_rq4_monthly"])
    for name, table in tables.items():
        table.to_parquet(AGG_DIR / f"{name}.parquet", index=False)
        print(name, len(table))


if __name__ == "__main__":
    main()
