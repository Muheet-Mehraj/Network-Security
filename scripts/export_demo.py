import json

from phishing.config import DEMO
from phishing.ml.datasets import data, split
from phishing.ml.training import select


def export() -> None:
    x, y, g = data()
    a, _, _ = split(g)
    model = select(x.loc[a], y.loc[a], g.loc[a])
    trees = []
    for estimator in model.estimators_:
        t = estimator.tree_
        trees.append(
            list(
                zip(
                    t.feature.tolist(),
                    t.threshold.tolist(),
                    t.children_left.tolist(),
                    t.children_right.tolist(),
                    t.weighted_n_node_samples.tolist(),
                    t.value[:, 0, 1].tolist(),
                )
            )
        )
    (DEMO / "model.json").write_text(json.dumps(trees, separators=(",", ":")))


if __name__ == "__main__":
    export()
