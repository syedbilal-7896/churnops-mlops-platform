"""Train a review-only calibrated LightGBM bundle on development data."""

import hashlib
import json
from itertools import product
from pathlib import Path
from time import perf_counter_ns

import lightgbm as lgb
import numpy as np
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score as ap
from sklearn.metrics import fbeta_score
from sklearn.model_selection import StratifiedGroupKFold

from churnops.api import Artifact, Customer, score
from churnops.data import CORE, load
from churnops.ingestion import DIGEST
from churnops.train import metrics

BUNDLE = Path("artifacts/challenger.json")
REPORT = Path("reports/challenger.json")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def fit(x, y, leaves, rounds):
    return lgb.train(
        {
            "objective": "binary",
            "learning_rate": 0.08,
            "num_leaves": leaves,
            "min_data_in_leaf": 20,
            "seed": 42,
            "num_threads": 1,
            "deterministic": True,
            "force_col_wise": True,
            "verbosity": -1,
        },
        lgb.Dataset(x, label=y, feature_name=CORE),
        num_boost_round=rounds,
    )


class Challenger:
    def __init__(self, raw, expected):
        if digest(raw) != expected:
            raise ValueError("Unapproved artifact digest")
        obj = json.loads(raw)
        self.tree = lgb.Booster(model_str=obj["tree"])
        if (
            obj["version"] != "lgb-v1"
            or obj["dataset"] != DIGEST
            or obj["features"] != CORE
            or self.tree.feature_name() != CORE
        ):
            raise ValueError("Incompatible signature")
        self.a, self.b = obj["sigmoid"]
        self.threshold = obj["threshold"]
        if not 0 < self.threshold < 1 or not np.isfinite([self.a, self.b]).all():
            raise ValueError("Invalid calibration")

    def predict(self, x):
        return expit(
            self.a * self.tree.predict(x, raw_score=True, num_threads=1) + self.b
        )

    def serve(self, row):
        valid = Customer(**row).model_dump()
        return float(self.predict(np.array([[valid[k] for k in CORE]], dtype=float))[0])


def latency(fn, rows):
    fn(rows[0])
    samples = []
    for row in rows:
        start = perf_counter_ns()
        fn(row)
        samples.append((perf_counter_ns() - start) / 1e6)
    return np.percentile(samples, [50, 95]).tolist()


def compare(frame, bundle=BUNDLE, report=REPORT):
    tr = frame.query("split=='train'")
    va = frame.query("split=='validation'")
    if set(tr.group) & set(va.group):
        raise ValueError("Group overlap")
    x, y = tr[CORE].to_numpy(float), tr.churn.to_numpy()
    v, z = va[CORE].to_numpy(float), va.churn.to_numpy()
    folds = list(
        StratifiedGroupKFold(3, shuffle=True, random_state=42).split(x, y, tr.group)
    )
    trials = []
    margins = []
    for leaves, rounds in product([7, 15], [40, 80]):
        oof = np.empty(len(y))
        values = []
        for i, j in folds:
            tree = fit(x[i], y[i], leaves, rounds)
            oof[j] = tree.predict(x[j], raw_score=True, num_threads=1)
            values.append(float(ap(y[j], oof[j])))
        trials.append(
            {
                "leaves": leaves,
                "rounds": rounds,
                "folds": values,
                "mean": float(np.mean(values)),
            }
        )
        margins.append(oof)
    best = int(np.argmax([t["mean"] for t in trials]))
    choice = trials[best]
    cal = LogisticRegression().fit(margins[best][:, None], y)
    tree = fit(x, y, choice["leaves"], choice["rounds"])
    p = cal.predict_proba(tree.predict(v, raw_score=True, num_threads=1)[:, None])[:, 1]
    threshold = max(
        np.arange(5, 96) / 100, key=lambda t: fbeta_score(z, p >= t, beta=2)
    )
    raw = json.dumps(
        {
            "features": CORE,
            "dataset": DIGEST,
            "version": "lgb-v1",
            "tree": tree.model_to_string(),
            "sigmoid": [cal.coef_[0, 0], cal.intercept_[0]],
            "threshold": threshold,
        },
        sort_keys=True,
    ).encode()
    candidate = Challenger(raw, digest(raw))
    rows = va[CORE].to_dict("records")
    np.testing.assert_allclose(
        p, [candidate.serve(r) for r in rows], rtol=0, atol=1e-12
    )
    linear = Path("artifacts/model.json").read_bytes()
    if (
        digest(linear)
        != json.loads(Path("reports/demo.json").read_text())["model_sha256"]
    ):
        raise ValueError("Unapproved baseline")
    baseline = Artifact.model_validate_json(linear).model_dump()

    def predict(row):
        return score(Customer(**row).model_dump(), baseline)["probability"]

    q = np.asarray([predict(row) for row in rows])
    groups = list(va.groupby("group").indices.values())
    rng = np.random.default_rng(42)
    stats = []
    for _ in range(500):
        ix = np.concatenate(
            [groups[i] for i in rng.integers(len(groups), size=len(groups))]
        )
        a = ap(z[ix], p[ix])
        stats.append(
            [
                a,
                a - ap(z[ix], q[ix]),
                np.mean((p[ix] - z[ix]) ** 2 - (q[ix] - z[ix]) ** 2),
            ]
        )
    result = {
        "sha256": digest(raw),
        "baseline_sha256": digest(linear),
        "dataset_sha256": DIGEST,
        "parity": True,
        "validation_groups": len(groups),
        "validation_rows": len(rows),
        "trials": trials,
        "selected": best,
        "baseline": metrics(z, q, baseline["threshold"]),
        "candidate": metrics(z, p, threshold),
        "intervals": dict(
            zip(
                ["ap", "delta_ap", "delta_brier"],
                np.percentile(stats, [2.5, 97.5], axis=0).T.tolist(),
                strict=True,
            )
        ),
        "latency_ms_p50_p95": {
            "candidate": latency(candidate.serve, rows),
            "baseline": latency(predict, rows),
        },
    }
    bundle.write_bytes(raw)
    report.write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    compare(load())
