import numpy as np
import pandas as pd
import pytest

from src.causal.prepare_data import COLUMNS, prepare
from src.config import PROCESSED_DIR


@pytest.mark.skipif(
    not (PROCESSED_DIR / "collision_analysis.parquet").is_file(),
    reason="Requires the collision-level table. Run the STATS19 ETL in README.md first.",
)
def test_monthly_panel_matches_collision_records():
    source = pd.read_parquet(PROCESSED_DIR / "collision_analysis.parquet", columns=COLUMNS)
    panel = prepare(source)
    assert len(panel) == 360
    assert not panel.duplicated(["scope", "country", "month"]).any()
    assert panel.post.isna().equals(panel.month.eq("2023-09-01"))
    for scope, group in panel.groupby("scope"):
        for (country, month), row in group.set_index(["country", "month"]).iterrows():
            assert row.treated == int(country == "Wales")
            if row.phase != "transition":
                assert row.treatment == int(country == "Wales" and month > pd.Timestamp("2023-09-01"))
        selected = source[source.local_authority_ons_district.str[0].isin(["W", "E"])]
        if scope == "urban_20_30":
            selected = selected[selected.speed_limit.isin([20, 30]) & (selected.urban_or_rural_area == "Urban")]
        if scope == "without_dyfed_powys":
            selected = selected[selected.police_force != "Dyfed-Powys"]
        assert group.n_collisions.sum() == len(selected)
        assert group.n_ksi_raw.sum() == selected.ksi_raw.sum()
        assert group.n_injury_based.sum() == selected.collision_injury_based.sum()
        assert np.isclose(group.n_ksi_adj.sum(), selected.ksi_adj.sum())
        assert np.allclose(group.ksi_rate_adj, 100 * group.n_ksi_adj / group.n_collisions)
