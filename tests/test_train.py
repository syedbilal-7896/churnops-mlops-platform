"""Full reference run in isolation. Never replace the committed demo."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from churnops import train
from churnops.api import Customer, read_model, score
from churnops.data import CORE, load


def test_benchmark(tmp_path, monkeypatch):
    df = load()
    reference = json.loads(Path("artifacts/model.json").read_text())
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(train, "load", lambda: df[df.split != "test"])
    train.run()
    model = read_model(Path("artifacts/model.json"))
    assert model["features"] == CORE
    val = df.loc[df.split == "validation"]
    rows = [Customer(**row).model_dump() for row in val[CORE].to_dict("records")]
    p = np.asarray([score(row, model)["probability"] for row in rows])
    np.testing.assert_allclose(
        p, [score(row, reference)["probability"] for row in rows], atol=1e-5
    )
    results = pd.read_csv("reports/models.csv")
    assert len(results) == 41
    assert results.groupby("scenario").size().min() == 8
    assert model["threshold"] == reference["threshold"]
    assert abs(train.metrics(val.churn, p)["ap"] - results.iloc[-1].ap) < 1e-6


def test_registered_digest():
    from churnops.evaluate import evaluate

    assert evaluate()["tp"] == 93
