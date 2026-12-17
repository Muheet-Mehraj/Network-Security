import pandas as pd
from evidently.metrics import DatasetDriftMetric
from evidently.report import Report


def drift(ref: pd.DataFrame, current: pd.DataFrame) -> float:
    report = Report(metrics=[DatasetDriftMetric()])
    report.run(reference_data=ref, current_data=current)
    return report.as_dict()["metrics"][0]["result"]["share_of_drifted_columns"]
