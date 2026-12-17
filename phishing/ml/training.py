import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import (
    StratifiedGroupKFold,
    cross_val_score,
)

from phishing.config import DATA, PROJECT

from .datasets import data, split


def select(x: pd.DataFrame, y: pd.Series, g: pd.Series) -> RandomForestClassifier:
    folds = list(StratifiedGroupKFold(3, shuffle=True, random_state=42).split(x, y, g))

    def score(model):
        value = cross_val_score(model, x, y, cv=folds, scoring="f1").mean()
        print(model.max_depth, value, flush=True)
        return value

    return max(
        [
            RandomForestClassifier(n_estimators=60, max_depth=d, random_state=42)
            for d in (6, 12)
        ],
        key=score,
    ).fit(x, y)


def evaluate(x, y, g) -> None:
    a, _, b = split(g)
    model = select(x.loc[a], y.loc[a], g.loc[a])
    print(classification_report(y.loc[b], model.predict(x.loc[b]), digits=5))


if __name__ == "__main__":
    x, y, g = data()
    a, _, _ = split(g)
    model = select(x.loc[a], y.loc[a], g.loc[a])
    xx, yy, gg = data(DATA / "audit.csv.gz")
    assert set(g).isdisjoint(gg)
    print(classification_report(yy, model.predict(xx), digits=5))
    df = pd.read_csv(PROJECT / "legacy/Network_Data/phisingData.csv")
    y = (df.pop("Result") == -1).astype(int)
    evaluate(df, y, pd.util.hash_pandas_object(df, index=False))
