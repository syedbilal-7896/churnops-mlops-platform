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
