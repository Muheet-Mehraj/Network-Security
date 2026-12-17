import re
from urllib.parse import urlsplit

import pandas as pd
import tldextract
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import (
    GroupShuffleSplit,
    StratifiedGroupKFold,
    cross_val_score,
)

suffix = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)


def parse(url: str) -> tuple[dict, str]:
    if re.search(r"[\s\x00-\x1f\\]", url) or len(url) > 4096:
        raise ValueError
    u = urlsplit(url)
    h = (u.hostname or "").rstrip(".")
    if u.scheme not in ("http", "https") or not h or u.port == 0:
        raise ValueError
    h = h.encode("idna").decode()
    if not re.fullmatch("[a-z0-9.:-]+", h):
        raise ValueError
    domain = suffix(h)
    h = h.removeprefix("www.")
    return {
        "host_length": len(h),
        "digits": sum(c.isdigit() for c in h),
        "hyphens": h.count("-"),
        "http": int(u.scheme == "http"),
        "userinfo": int("@" in u.netloc),
        "punycode": int("xn--" in h),
    }, domain.top_domain_under_public_suffix or h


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
    df[keep].to_csv("urls.csv.gz", index=False)


def data(path: str = "urls.csv.gz") -> tuple:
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
    xx, yy, gg = data("audit.csv.gz")
    assert set(g).isdisjoint(gg)
    print(classification_report(yy, model.predict(xx), digits=5))
    df = pd.read_csv("Network_Data/phisingData.csv")
    y = (df.pop("Result") == -1).astype(int)
    evaluate(df, y, pd.util.hash_pandas_object(df, index=False))
