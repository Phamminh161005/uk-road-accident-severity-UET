import numpy as np
import pandas as pd

from src.analysis import rq2_fractional_logit as rq2


def test_support_requires_both_arms(monkeypatch):
    monkeypatch.setattr(rq2, "STRATA", ["group"])
    data = pd.DataFrame({"group": ["A"]*4 + ["B"]*3 + ["C"]*3,
                         "lit": [0, 0, 1, 1, 0, 0, 1, 1, 1, 1]})
    assert rq2.supported_rows(data, minimum=2).tolist() == [True]*4 + [False]*6


def test_lighting_standardization_keeps_interaction(monkeypatch):
    monkeypatch.setattr(rq2, "FIELDS", [rq2.AREA])
    records = []
    rates = {"Rural": (.40, .30), "Urban": (.30, .25)}
    for cluster in range(8):
        for area, (base, lit) in rates.items():
            for arm, prob in enumerate((base, lit)):
                shift = (cluster-3.5) * (.001 if arm else .002)
                records.append((area, arm, str(cluster), prob+shift))
    data = pd.DataFrame(records, columns=[rq2.AREA, "lit", "police_force", "ksi_adj"])
    result, _ = rq2.fit(data, "synthetic")
    differences = result.query("metric=='lit_minus_no_lighting_pp'").set_index("area").value
    assert np.allclose(differences.loc[["Rural", "Urban", "all"]], [-10, -5, -7.5])
    assert (result.lower <= result.value).all()
    assert (result.upper >= result.value).all()
