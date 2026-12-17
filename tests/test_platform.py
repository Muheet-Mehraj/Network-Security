import pandas as pd
from fastapi.testclient import TestClient

from phishing import api as app
from phishing.services import engine, events


def test_drift():
    x = pd.DataFrame({"length": range(200)})
    assert engine.drift(x, x + 500) == 1


def test_service(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "ROOT", tmp_path)
    monkeypatch.setattr(events, "ROOT", tmp_path)
    monkeypatch.delenv("MONGO_URI", raising=False)
    with TestClient(app.app) as client:
        assert client.get("/").is_success
        for asset in ("/inspect.js", "/tldts.js"):
            assert client.get(asset).is_success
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
