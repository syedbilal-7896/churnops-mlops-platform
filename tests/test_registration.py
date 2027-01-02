import hashlib
import json

import pytest

from orchestration.register import TEXT, register


@pytest.fixture
def case(tmp_path):
    tmp_path.chmod(0o700)
    model = tmp_path / "model.fixture"
    model.write_bytes(b"synthetic")
    approval = tmp_path / "approval.fixture"
    approval.write_bytes(b"synthetic reviewer evidence")
    plan = dict.fromkeys(TEXT, "synthetic")
    plan.update(
        study_id="simulation-01",
        threshold=0.3,
        minimum_per_class=381,
        minimum_total=2741,
        horizon_months=3,
        model_sha256=hashlib.sha256(model.read_bytes()).hexdigest(),
    )
    return (tmp_path, tmp_path / "plan", model, approval), plan


def test_reservation(case):
    args, plan = case
    args[1].write_text(json.dumps(plan))
    path = register(*args)
    record = json.loads(path.read_bytes())
    assert record["study"] == plan
    assert (
        record["approval_sha256"] == hashlib.sha256(args[-1].read_bytes()).hexdigest()
    )
    assert record["status"].startswith("pending")
    assert path.stat().st_mode & 0o777 == 0o600
    with pytest.raises(FileExistsError):
        register(*args)


@pytest.mark.parametrize(
    "change",
    [
        {"study_id": "../escape"},
        {"threshold": True},
        {"threshold": float("nan")},
        {"minimum_per_class": 29},
        {"minimum_total": 761},
        {"minimum_total": 199, "minimum_per_class": 30},
        {"minimum_total": 800.0},
        {"model_sha256": "unverified"},
        {"permission_ref": " "},
        {"horizon_months": 4},
        {"outcomes": [1]},
    ],
)
def test_reject(case, change):
    args, plan = case
    args[1].write_text(json.dumps(plan | change))
    with pytest.raises(ValueError):
        register(*args)
    assert not list(args[0].glob("*.json"))
