"""Offline split invariants on synthetic rows."""

import hashlib
import json

import pandas as pd
import pytest

from churnops import data


@pytest.fixture
def rows():
    return pd.DataFrame(
        [[n, 0, 9, 10, 5, 1, 1, 1, 2, 1, 1, 25, 2.4, 0] for n in range(50)],
        columns=data.COLUMNS,
    )


def test_order_and_target_independence(rows):
    a = data.partition(rows)
    b = data.partition(rows.assign(churn=1).iloc[::-1]).sort_index()
    assert a.group.equals(b.group)
    assert a.split.equals(b.split)
    assert set(a.split) == {"train", "validation", "test"}


def test_exclusions(rows):
    extras = rows.assign(age_group=3, age=30, status=2, customer_value=5.1, churn=1)
    frame = data.partition(pd.concat([rows, extras], ignore_index=True))
    assert frame.groupby("group").split.nunique().max() == 1
    assert data.audit(frame)["predictors"]["core"]["conflicting_groups"] == len(rows)
    frame.loc[0, "split"] = "invalid"
    with pytest.raises(ValueError, match="collision"):
        data.audit(frame)


@pytest.mark.parametrize(
    "col,value",
    [
        ("complains", 2),
        ("status", 0),
        ("age", 121),
        ("churn", 2),
        ("charge_amount", 11),
        ("subscription_length", -1),
        ("customer_value", float("inf")),
        ("age_group", 1.3),
        ("call_failure", None),
    ],
)
def test_bad_row(rows, col, value):
    with pytest.raises(ValueError):
        data.partition(rows.assign(**{col: value}))


def test_manifest(tmp_path, monkeypatch, rows):
    monkeypatch.chdir(tmp_path)
    raw = tmp_path / "data/raw/churn.csv"
    raw.parent.mkdir(parents=True)
    rows.to_csv(raw, index=False)
    with pytest.raises(ValueError, match="snapshot"):
        data.load()
    monkeypatch.setattr(data, "DIGEST", hashlib.sha256(raw.read_bytes()).hexdigest())
    data.main()
    manifest = (tmp_path / "data/splits.csv").read_bytes()
    report = json.loads((tmp_path / "reports/quality.json").read_text())
    assert report["manifest_sha256"] == hashlib.sha256(manifest).hexdigest()
    assert b"churn" not in manifest
    data.main()
    assert manifest == (tmp_path / "data/splits.csv").read_bytes()
