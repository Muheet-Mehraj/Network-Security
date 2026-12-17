import pandas as pd
import pytest
from fastapi.testclient import TestClient

import app
import engine
from train import data, parse, split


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


def test_drift():
    x = pd.DataFrame({"length": range(200)})
    assert engine.drift(x, x + 500) == 1


def test_service(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "ROOT", tmp_path)
    monkeypatch.setattr(app, "ROOT", tmp_path)
    monkeypatch.delenv("MONGO_URI", raising=False)
    with TestClient(app.app) as client:
        assert client.get("/").is_success
        assert client.post("/predict", json={"url": "xxx"}).status_code == 422
        r = client.post("/predict", json={"url": "https://example.org"}).json()
        assert 0.5 <= r["confidence"] <= 1 and len(r["reasons"]) == 3
        e = app.app.state.engine
        assert "example.org" not in str(e.events.recent(e.version, None))
        monkeypatch.setattr(engine, "WINDOW", 1)
        monkeypatch.setattr(engine, "drift", lambda a, b: 1)
        e.tick()
        assert "Waiting" in e.status["action"]
        (tmp_path / "verified.csv").write_text(
            "URL,label\nhttps://one.invalid,1\nhttp://two.invalid,0\n"
        )
        e.tick()
        assert e.shadow
        e.predict("http://test.invalid")
        old = e.version
        e.challenger = e.live[1]
        e.tick()
        assert e.version == old and not e.shadow
        e.shadow = "2"
        e.challenger = e.live[1]
        e.predict("https://example.org")
        scores = iter([0.8, 0.9])
        monkeypatch.setattr(engine, "f1_score", lambda *args: next(scores))
        e.tick()
        assert e.version == "2" and not e.shadow


def test_collection_bias():
    assert parse("https://example.org/")[0] == parse("https://www.example.org/about")[0]
    assert set(data()[2]).isdisjoint(data("audit.csv.gz")[2])
