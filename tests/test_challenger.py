import json

import pytest

from churnops.challenger import BUNDLE, REPORT, Challenger, compare, digest
from churnops.data import load


def test_reproduction(tmp_path):
    report = json.loads(REPORT.read_text())
    dev = load().query("split!='test'")
    rebuilt = compare(dev, tmp_path / "bundle", tmp_path / "report")
    assert rebuilt["candidate"]["ap"] == pytest.approx(report["candidate"]["ap"])
    assert rebuilt["candidate"]["brier"] == pytest.approx(report["candidate"]["brier"])
    assert rebuilt["validation_groups"] == 568
    raw = BUNDLE.read_bytes()
    Challenger(raw, report["sha256"])
    with pytest.raises(ValueError, match="digest"):
        Challenger(raw + b" ", report["sha256"])
    invalid = json.loads(raw)
    invalid["features"].reverse()
    data = json.dumps(invalid).encode()
    with pytest.raises(ValueError, match="signature"):
        Challenger(data, digest(data))
