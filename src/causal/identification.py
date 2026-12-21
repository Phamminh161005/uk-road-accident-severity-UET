"""Inspect the RQ4 causal graph separately from the DiD estimator."""
import sys
from pathlib import Path

from src.causal.did import OUT, ROOT

sys.path.insert(0, str(Path(sys.prefix) / "rq4-tools"))
import networkx as nx
import pandas as pd
from dowhy import CausalModel


def main():
    data = pd.read_parquet(ROOT / "rq4_monthly.parquet").query(
        "scope == 'all_roads' and phase != 'transition'"
    )
    graph = nx.DiGraph()
    for key in ["country", "month"]:
        for dest in ["treatment", "true_ksi", "recording"]:
            graph.add_edge(key, dest)
    graph.add_edges_from([
        ("treatment", "limit"), ("limit", "speed"), ("speed", "true_ksi"),
        ("treatment", "traffic"), ("traffic", "true_ksi"),
        ("recording", "n_ksi_adj"), ("true_ksi", "n_ksi_adj")
    ])
    assert nx.is_directed_acyclic_graph(graph)
    model = CausalModel(data=data, treatment="treatment", outcome="n_ksi_adj",
                        graph=graph, missing_nodes_as_confounders=False)
    result = model.identify_effect()
    overlap = data.groupby(["country", "month"]).treatment.nunique().gt(1).sum()
    OUT.mkdir(exist_ok=True)
    (OUT / "identification.txt").write_text(
        f"Edges: {list(graph.edges)}\nBackdoor: {result.get_backdoor_variables()}\n"
        f"Strata with overlap: {overlap}/{len(data)}\n{result}", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
