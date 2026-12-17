import os
from pathlib import Path

import mlflow
import pandas as pd
import shap
from evidently.metrics import DatasetDriftMetric
from evidently.report import Report
from sklearn.metrics import f1_score

from train import data, parse, select, split

NAME = "url-forest-v2"
ROOT = Path(os.getenv("STATE", "state")).resolve()
WINDOW = int(os.getenv("WINDOW", "200"))
THRESHOLD = float(os.getenv("DRIFT", "0.4"))


def drift(ref: pd.DataFrame, current: pd.DataFrame) -> float:
    report = Report(metrics=[DatasetDriftMetric()])
    report.run(reference_data=ref, current_data=current)
    return report.as_dict()["metrics"][0]["result"]["share_of_drifted_columns"]


class Engine:
    def __init__(self, events):
        self.events = events
        ROOT.mkdir(exist_ok=True, parents=True)
        mlflow.set_tracking_uri(f"sqlite:///{ROOT}/registry.db")
        self.client = mlflow.MlflowClient()
        exp = mlflow.get_experiment_by_name(NAME)
        self.exp = (
            exp.experiment_id
            if exp
            else mlflow.create_experiment(
                NAME, artifact_location=(ROOT / "runs").as_uri()
            )
        )
        x, y, g = data()
        a, b, c = split(g)
        self.ref, self.labels = x.loc[a], y.loc[a]
        self.groups = g.loc[a]
        self.blocked = set(g.loc[b.union(c)])
        self.blocked.update(data("audit.csv.gz")[2])
        self.gate = x.loc[b], y.loc[b]
        if not self.client.search_registered_models(filter_string=f"name = '{NAME}'"):
            self.client.create_registered_model(NAME)
        aliases = {
            k: str(v) for k, v in self.client.get_registered_model(NAME).aliases.items()
        }
        self.version = aliases.get("production")
        if not self.version:
            self.version = self.register(select(self.ref, self.labels, self.groups))
            self.alias("production", self.version)
        self.activate(self.version)
        self.shadow = aliases.get("staging")
        self.challenger = self.load(self.shadow) if self.shadow else None
        self.status = {"production": self.version, "staging": self.shadow}

    def register(self, model) -> str:
        with mlflow.start_run(experiment_id=self.exp) as run:
            mlflow.sklearn.log_model(
                model, "forest", pip_requirements=["scikit-learn==1.6.1"]
            )
            return str(
                mlflow.register_model(f"runs:/{run.info.run_id}/forest", NAME).version
            )

    def alias(self, key: str, v: str) -> None:
        self.client.set_registered_model_alias(NAME, key, v)

    def load(self, v: str):
        return mlflow.sklearn.load_model(f"models:/{NAME}/{v}")

    def activate(self, v: str) -> None:
        model = self.load(v)
        self.live = (v, model, shap.TreeExplainer(model))

    def predict(self, url: str) -> dict:
        row, _ = parse(url)
        frame = pd.DataFrame([row])
        v, model, explain = self.live
        p = float(model.predict_proba(frame)[0, 1])
        values = explain.shap_values(frame)[0, :, 1]
        top = sorted(zip(row, values), key=lambda item: abs(item[1]), reverse=True)[:3]
        shadow, candidate = self.shadow, self.challenger
        q = float(candidate.predict_proba(frame)[0, 1]) if candidate else None
        self.events.insert_one(
            {
                "features": row,
                "production": v,
                "score": p,
                "staging": shadow,
                "shadow_score": q,
            }
        )
        return {
            "phishing": p >= 0.5,
            "confidence": max(p, 1 - p),
            "risk": p,
            "version": v,
            "reasons": dict(top),
        }

    def tick(self) -> None:
        rows = self.events.recent(self.version, self.shadow)
        if len(rows) < WINDOW:
            return
        if self.shadow:
            x, y = self.gate
            old, new = [
                f1_score(y, m.predict(x)) for m in (self.live[1], self.challenger)
            ]
            self.status.update(
                old_f1=old,
                new_f1=new,
                disagreement=sum(
                    (r["score"] >= 0.5) != (r["shadow_score"] >= 0.5) for r in rows
                )
                / WINDOW,
            )
            if new > old:
                self.activate(self.shadow)
                self.alias("production", self.shadow)
                self.version = self.shadow
            self.client.delete_registered_model_alias(NAME, "staging")
            self.shadow = self.challenger = None
            self.status.update(
                production=self.version,
                staging=None,
                action="Promoted" if new > old else "Retained production",
            )
            return
        share = drift(self.ref, pd.DataFrame([r["features"] for r in rows]))
        self.status.update(drift=share)
        if share < THRESHOLD:
            return
        path = ROOT / "verified.csv"
        if not path.exists():
            self.status.update(action="Waiting for verified labels")
            return
        import hashlib

        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        registry = self.client.get_registered_model(NAME)
        if registry.tags.get("batch") == digest:
            return
        x, y, g = data(str(path))
        if self.blocked.intersection(g):
            raise ValueError("Evaluation domain in batch")
        model = select(
            *(
                pd.concat([a, b], ignore_index=True)
                for a, b in [(self.ref, x), (self.labels, y), (self.groups, g)]
            )
        )
        version = self.register(model)
        self.alias("staging", version)
        self.client.set_registered_model_tag(NAME, "batch", digest)
        self.challenger, self.shadow = model, version
        self.status.update(staging=version, action="Shadow evaluation")
