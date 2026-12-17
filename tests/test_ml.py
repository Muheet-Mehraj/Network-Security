import pytest

from phishing.config import DATA
from phishing.ml.datasets import data, split
from phishing.ml.features import parse


def test_groups():
    x, y, g = data()
    assert len(x) == 20000 and set(y) == {0, 1}
    a, b, c = [set(g.loc[i]) for i in split(g)]
    assert not (a & b or b & c or a & c)


@pytest.mark.parametrize(
    "url",
    ["file:///etc/passwd", "https://", "ftp://host", "https://a:99999", "http://a b"],
)
def test_invalid(url):
    with pytest.raises(ValueError):
        parse(url)


def test_features():
    assert parse("https://a.b.example.org/login")[1] == "example.org"
    assert parse("http://xn--bcher-kva.example")[0]["punycode"]


def test_collection_bias():
    assert parse("https://example.org/")[0] == parse("https://www.example.org/about")[0]
    assert set(data()[2]).isdisjoint(data(DATA / "audit.csv.gz")[2])
