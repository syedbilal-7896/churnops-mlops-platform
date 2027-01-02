"""Static contract tests. Running containers requires a separate smoke test."""

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MON = ROOT / "monitoring"


def read(path):
    return yaml.safe_load((MON / path).read_text())


def test_scrape_contract():
    overlay = read("compose.yaml")
    api = read("../compose.yaml")["services"]["api"]
    job = read("prometheus.yml")["scrape_configs"][0]
    assert (
        "api:" + api["ports"][0].split(":")[-1] in job["static_configs"][0]["targets"]
    )
    assert job["metrics_path"] == "/metrics"
    secret = job["http_headers"]["X-API-Key"]["files"][0].split("/")[-1]
    assert secret in overlay["services"]["prometheus"]["secrets"]
    assert overlay["secrets"][secret]["environment"] in api["environment"]
    for service in overlay["services"].values():
        assert all(port.startswith("127.0.0.1:") for port in service["ports"])
        for volume in service["volumes"]:
            assert (ROOT / volume.split(":")[0]).exists()
    rules = read("alerts.yml")["groups"][0]["rules"]
    assert len(rules) == 4
    assert {r["alert"] for r in rules} == {
        "ScrapeFailed",
        "RepeatedInferenceErrors",
        "ModelNotReady",
        "ScrapeTargetMissing",
    }
    missing = next(r for r in rules if r["alert"] == "ScrapeTargetMissing")
    assert f'instance="{job["static_configs"][0]["targets"][0]}"' in missing["expr"]


def test_provisioning():
    ds = read("provisioning/datasources/metrics.yml")["datasources"][0]
    provider = read("provisioning/dashboards/provider.yml")["providers"][0]
    assert provider["options"]["path"] == "/opt/boards"
    panels = json.loads((MON / "boards/service.json").read_text())["panels"]
    assert len(panels) == len({p["id"] for p in panels}) == 5
    assert any(
        t["expr"] == 'churnops_model_ready{job="churnops"}'
        for p in panels
        for t in p["targets"]
    )
    assert all(p["datasource"]["uid"] == ds["uid"] for p in panels)


def test_promtool_exercises_the_watchdog_query():
    from scripts.watchdog import FRESH

    cases = read("rules.test.yml")["tests"]
    queries = [
        check
        for case in cases
        for check in case.get("promql_expr_test", [])
        if check["expr"] == FRESH
    ]
    assert {bool(check["exp_samples"]) for check in queries} == {True, False}
