import json
from hashlib import sha256
from unittest.mock import Mock

import pytest

from churnops.promotion import DIGEST, drill, eligible, rehearse


def report():
    return {
        "baseline": {"ap": 0.5, "brier": 0.15},
        "candidate": {"ap": 0.6, "brier": 0.15},
        "parity": True,
        "dataset_sha256": DIGEST,
        "sha256": sha256(b"{}").hexdigest(),
        "baseline_sha256": sha256(b'{"v":1}').hexdigest(),
    }


def test_drill(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for d in ("reports", "artifacts"):
        (tmp_path / d).mkdir()
    (tmp_path / "artifacts/model.json").write_bytes(b'{"v":1}')
    artifact = tmp_path / "artifacts/challenger.json"
    artifact.write_bytes(b"{}")
    (tmp_path / "reports/challenger.json").write_text(json.dumps(report()))
    result = drill(tmp_path)
    assert (
        result["promoted"] and result["rolled_back"] and str(result["champion"]) == "1"
    )
    artifact.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Artifact"):
        drill(tmp_path)


def test_gates():
    assert not eligible(report() | {"parity": False})
    for ap, brier in [(0.5, 0.1), (0.9, 0.16)]:
        assert not eligible(report() | {"candidate": {"ap": ap, "brier": brier}})
    with pytest.raises(ValueError):
        eligible(report() | {"candidate": {"ap": float("nan")}})


def test_restore():
    client = Mock()
    old = Mock(version="1")
    client.get_model_version_by_alias.side_effect = [old, old, old, old]
    assert not rehearse(client, "1", "2", False)["promoted"]
    with pytest.raises(RuntimeError):
        rehearse(client, "1", "2", True)
    assert client.set_registered_model_alias.call_args.args[-2:] == ("champion", "1")
