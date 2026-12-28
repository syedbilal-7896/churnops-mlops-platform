"""Protocol 3. Never invoke from CI, scheduled jobs or ordinary training."""

import json
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score as ap

from churnops.api import Artifact, score
from churnops.challenger import Challenger, digest
from churnops.data import CORE, load
from churnops.train import metrics

DEST = Path("reports/holdout.json")
PINS = {
    "data/raw/churn.csv": "90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1",
    "data/splits.csv": "337e31414e356321560f1b5d7c9b43096a9010cf4245c3c2363f15e7164d8a0a",
    "artifacts/model.json": "4099156b50740e196240d1048b21fc341d9165d0c69b069485bf1a72b3a69a10",
    "artifacts/challenger.json": "d5165f33e4eef5da63e71f21aef4e40adb230df293db0d9d07ae6b948029b2b8",
}


def preflight():
    if DEST.exists():
        raise FileExistsError("Holdout already consumed")
    blobs = {path: Path(path).read_bytes() for path in PINS}
    if any(digest(blobs[k]) != v for k, v in PINS.items()):
        raise ValueError("Frozen input mismatch")
    df = load()
    manifest = (
        df[["group", "split"]]
        .to_csv(index_label="source_index", lineterminator="\n")
        .encode()
    )
    if (
        manifest != blobs["data/splits.csv"]
        or df.groupby("group").split.nunique().max() != 1
    ):
        raise ValueError("Partition mismatch")
    model = Challenger(
        blobs["artifacts/challenger.json"], PINS["artifacts/challenger.json"]
    )
    baseline = Artifact.model_validate_json(blobs["artifacts/model.json"]).model_dump()
    if (
        model.threshold != 0.28
        or baseline["threshold"] != 0.18
        or baseline["features"] != CORE
        or (df.split == "test").sum() != 601
    ):
        raise ValueError("Protocol mismatch")
    return df, model, baseline


def evaluate_once():
    df, model, baseline = preflight()
    with DEST.open("x") as out:
        test = df.query("split=='test'")
        rows = test[CORE].to_dict("records")
        p = np.array([model.serve(r) for r in rows])
        q = np.array([score(r, baseline)["probability"] for r in rows])
        y = test.churn.to_numpy()
        groups = list(test.groupby("group").indices.values())
        rng = np.random.default_rng(42)
        result = {
            "protocol": "6930a7fbaa293f26f88209ed1c75124660c08c02",
            "pins": PINS,
            "rows": len(rows),
            "groups": len(groups),
            "candidate": metrics(y, p, 0.28),
            "baseline": metrics(y, q, 0.18),
        }
        samples = []
        for _ in range(2000):
            ix = np.concatenate(
                [groups[i] for i in rng.integers(len(groups), size=len(groups))]
            )
            a, b = ap(y[ix], p[ix]), ap(y[ix], q[ix])
            c, d = np.mean((p[ix] - y[ix]) ** 2), np.mean((q[ix] - y[ix]) ** 2)
            samples.append([a, b, a - b, c, d, c - d])
        result["intervals"] = dict(
            zip(
                [
                    "candidate_ap",
                    "baseline_ap",
                    "delta_ap",
                    "candidate_brier",
                    "baseline_brier",
                    "delta_brier",
                ],
                np.percentile(samples, [2.5, 97.5], axis=0).T.tolist(),
                strict=True,
            )
        )
        json.dump(result, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    evaluate_once()
