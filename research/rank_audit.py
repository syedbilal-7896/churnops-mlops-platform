"""One fixed development comparison. No selection or holdout evaluation."""

import json
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from scipy.special import expit
from sklearn.metrics import average_precision_score, brier_score_loss

from churnops.challenger import BUNDLE, Challenger
from churnops.data import CORE, load

PIN = "d5165f33e4eef5da63e71f21aef4e40adb230df293db0d9d07ae6b948029b2b8"


def audit():
    df = load()
    tr = df.query("split=='train'")
    va = df.query("split=='validation'")
    x = va[CORE].to_numpy(float)
    y = va.churn.to_numpy()
    model = Challenger(BUNDLE.read_bytes(), PIN)
    original = LGBMClassifier(random_state=42, n_jobs=1, verbosity=-1).fit(
        tr[CORE].to_numpy(float), tr.churn
    )
    default = original.booster_.predict(x, num_threads=1)
    margin = model.tree.predict(x, raw_score=True, num_threads=1)
    raw = expit(margin)
    calibrated = model.predict(x)
    np.testing.assert_array_equal(
        np.argsort(raw, kind="stable"), np.argsort(calibrated, kind="stable")
    )
    result = {
        "slope": model.a,
        "intercept": model.b,
        "rows": len(y),
        "groups": va.group.nunique(),
    }
    for name, p in [
        ("default", default),
        ("uncalibrated", raw),
        ("calibrated", calibrated),
    ]:
        result[name] = {
            "ap": float(average_precision_score(y, p)),
            "brier": float(brier_score_loss(y, p)),
        }
    pos = y == 1

    def order(p):
        return np.sign(p[pos, None] - p[~pos])

    result["changed_positive_negative_pairs"] = int(
        np.sum(order(default) != order(calibrated))
    )
    result["total_pairs"] = int(order(default).size)
    result["calibration_pair_changes"] = int(np.sum(order(raw) != order(calibrated)))
    return result


if __name__ == "__main__":
    Path("reports/rank-audit.json").write_text(json.dumps(audit(), indent=2) + "\n")
