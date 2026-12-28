"""Development comparison. Never evaluate held-out test rows here."""

import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import optuna
import pandas as pd
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from scipy.special import expit
from sklearn import metrics as m
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (
    StratifiedGroupKFold,
    cross_val_predict,
    cross_val_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from churnops.data import COLUMNS, CORE, load
from churnops.ingestion import DIGEST


def metrics(y, p, t=0.5):
    pred = p >= t
    tn, fp, fn, tp = m.confusion_matrix(y, pred).ravel()
    return {
        "ap": m.average_precision_score(y, p),
        "roc_auc": m.roc_auc_score(y, p),
        "brier": m.brier_score_loss(y, p),
        "log_loss": m.log_loss(y, p),
        "accuracy": m.accuracy_score(y, pred),
        "balanced": m.balanced_accuracy_score(y, pred),
        "precision": m.precision_score(y, pred, zero_division=0),
        "recall": m.recall_score(y, pred),
        "specificity": tn / (tn + fp),
        "f1": m.f1_score(y, pred),
        "f2": m.fbeta_score(y, pred, beta=2),
        "mcc": m.matthews_corrcoef(y, pred),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
        "threshold": t,
    }


def linear(C=1.0, class_weight=None):
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(alpha=1 / C, class_weight=class_weight, max_iter=500),
    )


def run():
    df = load()
    tr = df[df.split == "train"]
    va = df[df.split == "validation"]
    y = tr.churn.to_numpy()
    z = va.churn.to_numpy()
    report = Path("reports")
    report.mkdir(exist_ok=True)
    records = []
    for name, drop in {
        "all": [],
        "no_status": ["status"],
        "no_value": ["customer_value"],
        "neither": ["status", "customer_value"],
        "core": ["status", "customer_value", "age", "age_group"],
    }.items():
        cols = [k for k in COLUMNS[:-1] if k not in drop]
        X = tr[cols].to_numpy(dtype=float)
        V = va[cols].to_numpy(dtype=float)
        for key, est in {
            "prior": DummyClassifier(),
            "logistic": linear(),
            "tree": DecisionTreeClassifier(random_state=42),
            "forest": RandomForestClassifier(random_state=42),
            "extra": ExtraTreesClassifier(random_state=42),
            "xgb": XGBClassifier(random_state=42, n_jobs=1),
            "lightgbm": LGBMClassifier(random_state=42, n_jobs=1, verbosity=-1),
            "cat": CatBoostClassifier(
                iterations=100,
                random_seed=42,
                thread_count=1,
                verbose=False,
                allow_writing_files=False,
            ),
        }.items():
            start = perf_counter()
            est.fit(X, y)
            elapsed = perf_counter() - start
            p = est.predict_proba(V)[:, 1]
            records.append(
                dict(model=key, scenario=name, fit_seconds=elapsed, **metrics(z, p))
            )
    assert cols == CORE
    folds = list(
        StratifiedGroupKFold(3, shuffle=True, random_state=42).split(X, y, tr.group)
    )
    study = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=42, n_startup_trials=3),
    )

    def objective(trial):
        estimator = linear(
            trial.suggest_float("C", 0.001, 100, log=True),
            trial.suggest_categorical("class_weight", [None, "balanced"]),
        )
        return cross_val_score(
            estimator, X, y, cv=folds, scoring="average_precision"
        ).mean()

    study.optimize(objective, n_trials=6)
    study.trials_dataframe(attrs=("number", "value", "params")).to_csv(
        report / "trials.csv", index=False
    )
    pipe = linear(**study.best_params)
    oof = cross_val_predict(pipe, X, y, cv=folds, method="decision_function")
    cal = LogisticRegression().fit(oof[:, None], y)
    scale, lr = pipe.fit(X, y).steps
    w = cal.coef_[0, 0] * lr[1].coef_[0] / scale[1].scale_
    b = cal.intercept_[0] + cal.coef_[0, 0] * lr[1].intercept_[0] - w @ scale[1].mean_
    p = expit(V @ w + b)
    np.testing.assert_allclose(
        p, cal.predict_proba(pipe.decision_function(V)[:, None])[:, 1]
    )
    t = max(np.arange(5, 96) / 100, key=lambda x: m.fbeta_score(z, p >= x, beta=2))
    records.append(dict(model="demo", scenario="core", **metrics(z, p, t)))
    pd.DataFrame(records).to_csv(
        report / "models.csv", index=False, float_format="%.8g"
    )
    model = {
        "version": "linear-v1",
        "features": CORE,
        "coef": w.tolist(),
        "intercept": b,
        "threshold": t,
        "dataset": DIGEST,
    }
    dest = Path("artifacts/model.json")
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(model, indent=2) + "\n")
    rng = np.random.default_rng(42)
    groups = list(va.groupby("group").indices.values())
    scores = []
    for _ in range(500):
        idx = np.concatenate(
            [groups[i] for i in rng.integers(len(groups), size=len(groups))]
        )
        scores.append(m.average_precision_score(z[idx], p[idx]))
    summary = {
        "validation_ap_interval": np.quantile(scores, [0.025, 0.975]).tolist(),
        "model_sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
        "parameters": study.best_params,
    }
    (report / "demo.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(summary)


if __name__ == "__main__":
    run()
