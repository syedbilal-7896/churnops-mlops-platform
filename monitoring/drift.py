"""Controlled feature drift exercise. Uses only historical training predictors."""

import json
from pathlib import Path

from evidently import Report
from evidently.metrics import ValueDrift

from churnops.data import load


def main() -> None:
    col = "seconds_of_use"
    ref = load().query("split == 'train'")[[col]]
    threshold = 0.1
    cases = []
    for factor in (1.0, 1.5):
        current = (ref * factor).round().clip(upper=ref[col].max()).astype(int)
        report = Report(
            [ValueDrift(column=col, method="wasserstein", threshold=threshold)]
        )
        snapshot = report.run(current_data=current, reference_data=ref)
        score = float(snapshot.dict()["metrics"][0]["value"])
        cases.append({"factor": factor, "distance": score, "alert": score >= threshold})
    if [case["alert"] for case in cases] != [False, True]:
        raise RuntimeError("Unexpected control or intervention outcome")
    result = {
        "source": "UCI 563 training only",
        "simulation": True,
        "feature": col,
        "rows": len(ref),
        "metric": "normalized Wasserstein",
        "threshold": threshold,
        "cases": cases,
    }
    Path("reports").mkdir(exist_ok=True)
    Path("reports/drift.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
