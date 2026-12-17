from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from phishing.config import DATA

from .features import parse


def sample(path: str) -> None:
    df = (
        pd.read_csv(path, usecols=["URL", "label"])
        .drop_duplicates("URL")
        .sample(20000, random_state=42)
    )
    keep = []
    for url in df.URL:
        try:
            parse(url)
        except ValueError:
            keep.append(False)
        else:
            keep.append(True)
    df[keep].to_csv(DATA / "urls.csv.gz", index=False)


def data(path: str | Path = DATA / "urls.csv.gz") -> tuple:
    df = pd.read_csv(path)
    if set(df.label) != {0, 1} or df.URL.duplicated().any():
        raise ValueError
    rows, groups = zip(*(parse(url) for url in df.URL))
    return pd.DataFrame(rows), 1 - df.label, pd.Series(groups)


def split(groups: pd.Series) -> tuple:
    def divide(g, fraction):
        a, b = next(
            GroupShuffleSplit(1, test_size=fraction, random_state=42).split(g, groups=g)
        )
        return g.index[a], g.index[b]

    dev, test = divide(groups, 0.2)
    train, gate = divide(groups.loc[dev], 0.2)
    return train, gate, test
