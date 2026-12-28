"""Track the local JSON bundle as an MLflow custom artifact, never a pickle."""

import json
import os
from pathlib import Path

from mlflow import MlflowClient

from churnops.api import Customer
from churnops.evaluate import evaluate

NAME = "ChurnOps-linear"


def register(root: Path):
    if os.getenv("CHURNOPS_THRESHOLD"):
        raise ValueError("Clear threshold overrides before registration")
    metrics = evaluate()
    report = json.loads(Path("reports/demo.json").read_text())
    digest = report["model_sha256"]
    root = root.resolve()
    root.mkdir(exist_ok=True, parents=True)
    uri = f"sqlite:///{root / 'registry.db'}"
    client = MlflowClient(tracking_uri=uri, registry_uri=uri)
    exp = client.get_experiment_by_name(NAME)
    exp_id = (
        exp.experiment_id
        if exp
        else client.create_experiment(
            NAME, artifact_location=(root / "bundles").as_uri()
        )
    )
    if not client.search_registered_models(filter_string=f"name='{NAME}'"):
        client.create_registered_model(NAME)
    for existing in client.search_model_versions(f"name='{NAME}'"):
        if existing.tags.get("digest") == digest:
            return existing.version
    run = client.create_run(exp_id, run_name="validation")
    rid = run.info.run_id
    try:
        for key, value in report["parameters"].items():
            client.log_param(rid, key, str(value))
        for key, value in metrics.items():
            client.log_metric(rid, key, float(value))
        client.log_dict(rid, Customer.model_json_schema(), "bundle/input.json")
        for path in [
            "artifacts/model.json",
            "reports/demo.json",
            "reports/quality.json",
            "reports/models.csv",
            "reports/trials.csv",
        ]:
            client.log_artifact(rid, path, "bundle")
    except Exception:
        client.set_terminated(rid, "FAILED")
        raise
    client.set_terminated(rid)
    source = run.info.artifact_uri + "/bundle"
    version = client.create_model_version(
        NAME,
        source,
        run.info.run_id,
        tags={"digest": digest, "format": "churnops-json-v1"},
    )
    client.set_registered_model_alias(NAME, "candidate", version.version)
    return version.version


if __name__ == "__main__":
    print(register(Path("mlruns")))
