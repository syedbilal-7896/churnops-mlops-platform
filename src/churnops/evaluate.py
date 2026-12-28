"""Recompute the committed demo's validation metrics without fitting."""

import hashlib
import json
from pathlib import Path

import numpy as np

from churnops.api import Customer, read_model, score
from churnops.data import CORE, load
from churnops.train import metrics


def evaluate():
    path = Path("artifacts/model.json")
    expected = json.loads(Path("reports/demo.json").read_text())["model_sha256"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("Artifact digest mismatch")
    model = read_model(path)
    if not model:
        raise ValueError("Invalid artifact")
    frame = load().query("split == 'validation'")
    rows = frame[CORE].to_dict("records")
    p = np.array(
        [score(Customer(**r).model_dump(), model)["probability"] for r in rows]
    )
    return metrics(frame.churn, p, model["threshold"])


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
