import json
import shutil
from unittest.mock import Mock

import pytest

from scripts import evidence


@pytest.fixture
def sample(tmp_path, monkeypatch):
    path = tmp_path / evidence.MANIFEST
    path.parent.mkdir()
    model = tmp_path / "fixture"
    model.write_bytes(b"synthetic")
    path.write_text(json.dumps({"fixture": evidence.digest(model)}))
    monkeypatch.setattr(evidence, "EXPECTED", evidence.digest(path))
    (tmp_path / "requirements-dev.txt").write_text("demo")
    return model


@pytest.mark.parametrize("defect", ["missing", "changed", "manifest", "link"])
def test_reject_before_registration(sample, defect):
    if defect == "missing":
        sample.unlink()
    if defect == "changed":
        sample.write_bytes(b"changed")
    if defect == "manifest":
        (sample.parent / evidence.MANIFEST).write_text("{}")
    if defect == "link":
        other = sample.with_suffix(".copy")
        shutil.copyfile(sample, other)
        sample.unlink()
        sample.symlink_to(other)
    register = Mock()
    with pytest.raises(ValueError):
        evidence.run(sample.parent, register)
    register.assert_not_called()


@pytest.mark.parametrize("scenario", ["success", "unrestored", "exception", "mutation"])
def test_review_journal(sample, scenario):
    def execute(_):
        if scenario == "exception":
            raise RuntimeError("sensitive provider details")
        if scenario == "mutation":
            sample.write_bytes(b"changed")
        return {
            "sandbox": True,
            "promoted": True,
            "rolled_back": scenario != "unrestored",
        }

    if scenario == "success":
        assert evidence.run(sample.parent, execute)["rolled_back"]
    else:
        with pytest.raises((ValueError, RuntimeError)):
            evidence.run(sample.parent, execute)
    (journal,) = (sample.parent / "mlruns/reviews").glob("*.jsonl")
    text = journal.read_text()
    assert "sensitive provider details" not in text
    start, end = map(json.loads, text.splitlines())
    assert start["approval"] is False
    assert end["status"] == ("verified" if scenario == "success" else "failed")
