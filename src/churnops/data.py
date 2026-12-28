"""Validate the pinned benchmark and partition without target information."""

import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

from churnops.ingestion import DIGEST

COLUMNS = [
    "call_failure",
    "complains",
    "subscription_length",
    "charge_amount",
    "seconds_of_use",
    "frequency_of_use",
    "frequency_of_sms",
    "distinct_called_numbers",
    "age_group",
    "tariff_plan",
    "status",
    "age",
    "customer_value",
    "churn",
]
CORE = COLUMNS[:8] + ["tariff_plan"]
DOMAINS = {
    "complains": (0, 1),
    "churn": (0, 1),
    "tariff_plan": (1, 2),
    "status": (1, 2),
    "age_group": range(1, 6),
    "charge_amount": range(11),
    "age": range(1, 121),
}


def partition(df: pd.DataFrame) -> pd.DataFrame:
    """Assign the same partition even after reordering rows or flipping labels."""
    if list(df.columns) != COLUMNS or df.empty:
        raise ValueError("Unexpected columns or empty frame")
    for col in COLUMNS:
        values = df[col]
        if (
            not pd.api.types.is_numeric_dtype(values)
            or pd.api.types.is_bool_dtype(values)
            or values.isna().any()
            or not np.isfinite(values).all()
            or (values < 0).any()
        ):
            raise ValueError(f"Invalid numeric data in {col}")
        if col != "customer_value" and not pd.api.types.is_integer_dtype(values):
            raise ValueError(f"Expected integers in {col}")
        if col in DOMAINS and not values.isin(DOMAINS[col]).all():
            raise ValueError(f"Out of domain: {col}")
    keys = df[CORE].astype(str).agg(",".join, axis=1)
    group = keys.map(lambda s: hashlib.sha256(s.encode()).hexdigest())
    split = group.map(
        lambda s: {0: "test", 1: "validation"}.get(int(s, 16) % 5, "train")
    )
    return df.assign(group=group, split=split)


def load(path: Path = Path("data/raw/churn.csv")) -> pd.DataFrame:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected snapshot. Run make data.")
    df = pd.read_csv(io.BytesIO(raw))
    df.columns = ["_".join(c.lower().split()) for c in df.columns]
    return partition(df)


def audit(df: pd.DataFrame) -> dict:
    collisions = {}
    for name, drop in {
        "all": [],
        "without_status": ["status"],
        "without_value": ["customer_value"],
        "without_both": ["status", "customer_value"],
        "core": ["status", "customer_value", "age", "age_group"],
    }.items():
        by = df.groupby([c for c in COLUMNS[:-1] if c not in drop])
        clashes = int((by.split.nunique() > 1).sum())
        if clashes:
            raise ValueError("Cross-partition predictor collision")
        collisions[name] = {
            "groups": by.ngroups,
            "excess_rows": len(df) - by.ngroups,
            "conflicting_groups": int((by.churn.nunique() > 1).sum()),
            "cross_split_groups": clashes,
        }
    train = df.loc[df.split == "train", COLUMNS]
    numeric = train[
        [
            "subscription_length",
            "seconds_of_use",
            "frequency_of_use",
            "frequency_of_sms",
            "distinct_called_numbers",
            "call_failure",
            "customer_value",
        ]
    ]
    q1, q3 = numeric.quantile(0.25), numeric.quantile(0.75)
    span = 1.5 * (q3 - q1)
    return {
        "csv_sha256": DIGEST,
        "rows": len(df),
        "missing_cells": int(df.isna().sum().sum()),
        "repeated_full_rows": int(df.duplicated(COLUMNS).sum()),
        "predictors": collisions,
        "charge_level_10": int((df.charge_amount == 10).sum()),
        "more_distinct_than_calls": int(
            (df.distinct_called_numbers > df.frequency_of_use).sum()
        ),
        "age_by_group": df.groupby("age_group")
        .age.unique()
        .map(list)
        .map(lambda ages: list(map(int, ages)))
        .to_dict(),
        "split_sizes": df.split.value_counts().to_dict(),
        "train_label_counts": train.churn.value_counts().to_dict(),
        "train_tukey_flags": ((numeric < q1 - span) | (numeric > q3 + span))
        .sum()
        .to_dict(),
    }


def main() -> None:
    df = load()
    report = audit(df)
    manifest = (
        df[["group", "split"]]
        .to_csv(index_label="source_index", lineterminator="\n")
        .encode()
    )
    report["manifest_sha256"] = hashlib.sha256(manifest).hexdigest()
    Path("data/splits.csv").write_bytes(manifest)
    Path("reports").mkdir(exist_ok=True)
    Path("reports/quality.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    main()
