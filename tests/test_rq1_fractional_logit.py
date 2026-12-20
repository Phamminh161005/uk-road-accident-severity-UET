import numpy as np
import pandas as pd

from src.analysis import rq1_fractional_logit as rq1


def test_fractional_logit_standardization(monkeypatch):
    monkeypatch.setattr(rq1, "FIELDS", ["road_group"])
    rows = []
    for cluster in range(8):
        for road, baseline in [("A", .2), ("B", .4)]:
            for arm in (0, 1):
                value = baseline if not arm else baseline / (2 - baseline)
                rows.append((arm, road, str(cluster), value + (cluster - 3.5) / 1000))
    data = pd.DataFrame(rows, columns=["speed20", "road_group", "police_force", "ksi_adj"])
    result, terms = rq1.fit(data, "check")
    means = result.set_index("metric").value
    assert np.isclose(means["30_mph"], 30)
    assert np.isclose(means["20_mph"], 100 * (.2 / 1.8 + .4 / 1.6) / 2)
    assert np.isclose(means["20_minus_30_pp"], means["20_mph"] - means["30_mph"])
    assert np.isclose(terms.loc[terms.term.eq("speed20"), "odds_ratio"].item(), .5)
    assert (result.lower <= result.value).all() and (result.upper >= result.value).all()
