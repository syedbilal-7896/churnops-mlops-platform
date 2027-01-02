import json
from pathlib import Path

from streamlit.testing.v1 import AppTest

from churnops.api import Customer

APP = Path(__file__).resolve().parents[1] / "dashboard/app.py"


def test_navigation_and_simulation():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not app.exception
    for page in app.radio[0].options[1:]:
        app.radio[0].set_value(page).run()
        assert not app.exception, page
        if page == "Business scenario simulator":
            assert app.metric[2].value == "$-500"
            app.slider[1].set_value(0).run()
            assert app.metric[2].value == "$-5,000"


def test_synthetic_customer(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("CHURNOPS_SHA256", raising=False)
    monkeypatch.delenv("CHURNOPS_THRESHOLD", raising=False)
    path = tmp_path / "artifacts"
    path.mkdir()
    (path / "model.json").write_text(
        json.dumps(
            {
                "features": list(Customer.model_fields),
                "coef": [1] + [0] * 8,
                "intercept": -2,
                "version": "fixture",
                "threshold": 0.6,
            }
        )
    )
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    app.radio[0].set_value("Individual churn prediction").run()
    assert app.metric[0].value == "50.0%"
    app.number_input[0].set_value(3).run()
    assert app.metric[1].value == "Review"


def test_csv_contract():
    import csv
    import runpy

    import pytest

    parse = runpy.run_path(str(APP))["parse_batch"]
    header = ",".join(Customer.model_fields).encode() + b"\n"
    row = b"2,0,24,2,2400,65,17,14,1\n"
    assert len(parse(header + row * 500)) == 500
    for raw in (
        header,
        header + row * 501,
        b"x" * 500001,
        header + b"extra," + row,
        header + b"=2" + row[1:],
        header + b"37" + row[1:],
        header + b"\xff",
        header + b'"',
        header + b"\x00" + row,
        header + row + b"\n",
        header + row[:-3] + b"3\n",
    ):
        with pytest.raises((ValueError, csv.Error)):
            parse(raw)


def test_missing_and_invalid_snapshot(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert "make data" in app.info[0].value
    raw = tmp_path / "data/raw"
    raw.mkdir(parents=True)
    (raw / "churn.csv").write_text("tampered")
    app.run()
    assert app.error and not app.exception


def test_accessible_chart_details(monkeypatch):
    import pandas as pd

    # Synthetic rows keep the text alternative test independent of the UCI download.
    exists = Path.exists
    monkeypatch.setattr(
        Path, "exists", lambda path: path == Path("data/raw/churn.csv") or exists(path)
    )
    monkeypatch.setattr(
        "churnops.data.load",
        lambda: pd.DataFrame(
            {
                "split": ["train", "train", "train"],
                "churn": [0, 1, 1],
                "subscription_length": [12, 12, 36],
            }
        ),
    )
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert app.expander[0].label == "Read churn counts by group"
    counts = app.expander[0].markdown
    assert len(counts) == 2
    assert "1 of 2 records churned (50.0%)" in counts[0].value
    assert all("records churned (" in line.value for line in counts)
    app.radio[0].set_value("Explainable AI").run()
    assert len(app.expander[0].text) == len(Customer.model_fields)
    assert all("log odds" in line.value for line in app.expander[0].text)
    app.radio[0].set_value("Model performance").run()
    assert len(app.expander[0].text) >= 8
    assert all("average precision" in line.value for line in app.expander[0].text)
