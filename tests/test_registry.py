import pytest
from mlflow import MlflowClient

from churnops.registry import NAME, register


def test_registration(tmp_path, monkeypatch):
    version = register(tmp_path)
    assert register(tmp_path) == version
    uri = f"sqlite:///{tmp_path / 'registry.db'}"
    client = MlflowClient(tracking_uri=uri, registry_uri=uri)
    candidate = client.get_model_version_by_alias(NAME, "candidate")
    assert candidate.version == version
    assert client.get_run(candidate.run_id).data.metrics["tp"] == 93
    assert len(client.list_artifacts(candidate.run_id, "bundle")) == 6
    monkeypatch.setenv("CHURNOPS_THRESHOLD", "0.3")
    with pytest.raises(ValueError):
        register(tmp_path)
