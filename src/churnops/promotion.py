"""Rehearse alias changes in a fresh MLflow SQLite sandbox only."""

import json
from hashlib import sha256
from pathlib import Path
from tempfile import mkdtemp

from mlflow import MlflowClient

from churnops.ingestion import DIGEST

NAME = "ChurnOps-sandbox"


def eligible(report: dict) -> bool:
    baseline, candidate = report["baseline"], report["candidate"]
    for stats in (baseline, candidate):
        for k in ("ap", "brier"):
            if type(stats[k]) not in (float, int) or not 0 <= stats[k] <= 1:
                raise ValueError("Invalid metrics")
    return (
        report["parity"] is True
        and candidate["ap"] > baseline["ap"]
        and candidate["brier"] <= baseline["brier"]
    )


def rehearse(client: MlflowClient, old: str, new: str, passed: bool) -> dict:
    def change(v: str):
        client.set_registered_model_alias(NAME, "champion", v)
        if client.get_model_version_by_alias(NAME, "champion").version != v:
            raise RuntimeError("Alias verification failed")

    change(old)
    client.set_registered_model_alias(NAME, "challenger", new)
    if passed:
        try:
            change(new)
        finally:
            change(old)
    return {
        "sandbox": True,
        "promoted": passed,
        "rolled_back": passed,
        "champion": old,
        "challenger": new,
    }


def drill(root: Path) -> dict:
    report = json.loads(Path("reports/challenger.json").read_text())
    if report["dataset_sha256"] != DIGEST:
        raise ValueError("Dataset mismatch")
    passed = eligible(report)
    root.mkdir(parents=True, exist_ok=True)
    sandbox = Path(mkdtemp(prefix="drill-", dir=root.resolve()))
    uri = f"sqlite:///{sandbox / 'drill.db'}"
    client = MlflowClient(tracking_uri=uri, registry_uri=uri)
    client.create_registered_model(NAME)
    versions = []
    for filename, key in [
        ("model.json", "baseline_sha256"),
        ("challenger.json", "sha256"),
    ]:
        raw = (Path("artifacts") / filename).read_bytes()
        digest = sha256(raw).hexdigest()
        if digest != report[key]:
            raise ValueError("Artifact mismatch")
        target = sandbox / filename
        target.write_bytes(raw)
        version = client.create_model_version(
            NAME, target.as_uri(), tags={"sha256": digest, "dataset": DIGEST}
        )
        versions.append(version.version)
    return rehearse(client, versions[0], versions[1], passed)


if __name__ == "__main__":
    print(json.dumps(drill(Path("mlruns"))))
