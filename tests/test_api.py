"""Contract checks use synthetic inputs and a known logistic score."""

import asyncio
import json
import math
from hashlib import sha256

import httpx
import pytest
from fastapi.testclient import TestClient

from churnops.api import Customer, create_app, score

ROW = dict(zip(Customer.model_fields, [1, 0, 15, 2, 500, 35, 20, 7, 1], strict=True))
MODEL = {
    "features": list(ROW),
    "coef": [0.5] + [0] * 8,
    "intercept": -1,
    "threshold": 0.4,
    "version": "test",
}


@pytest.fixture
def artifact(monkeypatch, tmp_path):
    p = tmp_path / "model.json"
    p.write_text(json.dumps(MODEL))
    monkeypatch.setenv("CHURNOPS_MODEL", str(p))
    for name in ("SHA256", "API_KEY", "THRESHOLD", "RPM", "MODE"):
        monkeypatch.delenv(f"CHURNOPS_{name}", raising=False)
    return p


def test_contract(artifact):
    with TestClient(create_app()) as c:
        assert c.get("/").json()["docs"] == "/docs"
        assert c.get("/health").is_success and c.get("/ready").is_success
        assert c.get("/version").json()["model"] == "test"
        assert "/predict" in c.get("/openapi.json").json()["paths"]
        result = c.post("/predict", json=ROW)
        assert result.headers["X-Request-ID"]
        assert result.json()["probability"] == pytest.approx(1 / (1 + math.exp(0.5)))
        assert result.json()["risk"] == "low"
        assert "contributions" not in result.json()
        assert c.post("/predict/batch", json=[ROW, ROW]).json() == [result.json()] * 2
        details = c.post("/explain", json=ROW).json()
        assert details["intercept"] + sum(details["contributions"].values()) == -0.5
        assert "churnops_probability_count 4.0" in c.get("/metrics").text
        for bad in [
            {},
            ROW | {"tariff_plan": 3},
            ROW | {"complains": True},
            ROW | {"call_failure": 1e9},
            ROW | {"name": "secret"},
        ]:
            r = c.post("/predict", json=bad)
            assert r.status_code == 422 and "secret" not in r.text
        for rows in [[], [ROW] * 101]:
            assert c.post("/predict/batch", json=rows).status_code == 422


def test_missing(artifact, monkeypatch):
    artifact.unlink()
    with TestClient(create_app()) as c:
        assert c.get("/health").is_success
        assert c.get("/ready").status_code == 503
        assert c.post("/predict", json=ROW).status_code == 503
    artifact.write_text(json.dumps(MODEL | {"features": []}))
    assert TestClient(create_app()).get("/ready").status_code == 503
    monkeypatch.setenv("CHURNOPS_SHA256", "bad")
    artifact.write_text(json.dumps(MODEL))
    assert TestClient(create_app()).get("/ready").status_code == 503


def test_controls(artifact, monkeypatch):
    monkeypatch.setenv("CHURNOPS_SHA256", sha256(artifact.read_bytes()).hexdigest())
    monkeypatch.setenv("CHURNOPS_THRESHOLD", "0.1")
    monkeypatch.setenv("CHURNOPS_RPM", "1")
    monkeypatch.setenv("CHURNOPS_API_KEY", "test")
    with TestClient(create_app()) as c:
        assert c.post("/predict", json=ROW).status_code == 401
        assert c.get("/metrics").status_code == 401
        c.headers.update({"X-API-Key": "test"})
        assert c.post("/predict", json=ROW).json()["risk"] == "high"
        assert c.post("/predict", json=ROW).status_code == 429


def test_parallel_requests(artifact):
    async def run():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app()), base_url="http://test"
        ) as c:
            responses = await asyncio.gather(
                *(c.post("/predict", json=ROW) for _ in range(10))
            )
            assert len({r.headers["x-request-id"] for r in responses}) == 10
            assert all(
                r.json()["probability"] == score(ROW, MODEL)["probability"]
                for r in responses
            )

    asyncio.run(run())


def test_size_limits_and_validation(artifact):
    with TestClient(create_app()) as client:
        for body in [b"x" * 65537, iter([b"x" * 32000, b"y" * 34000])]:
            r = client.post(
                "/predict", content=body, headers={"Content-Type": "application/json"}
            )
            assert r.status_code == 413
            assert r.headers["Cache-Control"] == "no-store"
            assert r.headers["X-Request-ID"]
        r = client.post(
            "/predict", content=b"{", headers={"Content-Type": "application/json"}
        )
        assert r.status_code == 422
        assert client.post("/predict/batch", json=[ROW] * 100).is_success


def test_protected(artifact, monkeypatch):
    monkeypatch.setenv("CHURNOPS_MODE", "protected")
    with pytest.raises(ValueError):
        create_app()
    token = "a" * 32
    monkeypatch.setenv("CHURNOPS_API_KEY", token)
    monkeypatch.setenv("CHURNOPS_SHA256", sha256(artifact.read_bytes()).hexdigest())
    monkeypatch.setenv("CHURNOPS_RPM", "1")
    with TestClient(create_app()) as c:
        assert c.get("/openapi.json").status_code == 404
        assert c.get("/docs").status_code == 404
        assert c.get("/").json()["docs"] is None
        assert c.get("/ready").is_success
        assert c.get("/metrics", headers=[("X-API-Key", token)] * 2).status_code == 401
        c.headers.update({"X-API-Key": token})
        assert c.get("/metrics").is_success
        assert c.post("/predict", json=ROW).is_success
        r = c.post("/explain", json=ROW, headers={"X-Forwarded-For": "127.0.0.1"})
        assert r.status_code == 429 and 1 <= int(r.headers["Retry-After"]) <= 60


def test_redacted_failure(artifact, monkeypatch, caplog):
    caplog.set_level("INFO", logger="churnops.api")

    def fail(row, model):
        raise RuntimeError("private customer")

    monkeypatch.setattr("churnops.api.score", fail)
    with TestClient(create_app()) as c:
        r = c.post("/predict", json=ROW, headers={"X-API-Key": "private customer"})
        assert r.status_code == 500
        assert "private customer" not in r.text + caplog.text
        assert r.headers["X-Request-ID"] in caplog.text


def test_version_identifies_loaded_snapshot(artifact):
    expected = sha256(artifact.read_bytes()).hexdigest()
    with TestClient(create_app()) as client:
        artifact.write_text(json.dumps(MODEL | {"intercept": 2}))
        assert client.get("/version").json()["artifact_sha256"] == expected
        assert (
            client.post("/predict", json=ROW).json()["probability"]
            == score(ROW, MODEL)["probability"]
        )
    with TestClient(create_app()) as restarted:
        assert (
            restarted.get("/version").json()["artifact_sha256"]
            == sha256(artifact.read_bytes()).hexdigest()
        )


@pytest.mark.parametrize("failure", ["missing", "invalid", "digest", "none"])
def test_readiness_metric_before_traffic(artifact, monkeypatch, failure):
    token = "synthetic-monitoring-key-" * 2
    monkeypatch.setenv("CHURNOPS_MODE", "protected")
    monkeypatch.setenv("CHURNOPS_API_KEY", token)
    if failure == "invalid":
        artifact.write_text("{}")
    digest = sha256(artifact.read_bytes()).hexdigest()
    if failure == "missing":
        artifact.unlink()
    monkeypatch.setenv("CHURNOPS_SHA256", "0" * 64 if failure == "digest" else digest)
    ready = failure == "none"
    with TestClient(create_app()) as client:
        assert client.get("/metrics").status_code == 401
        metrics = client.get("/metrics", headers={"X-API-Key": token})
        assert metrics.status_code == 200
        samples = [
            s for s in metrics.text.splitlines() if s.startswith("churnops_model_ready")
        ]
        assert samples == [f"churnops_model_ready {float(ready)}"]
        assert all(
            secret not in metrics.text for secret in (str(artifact), token, digest)
        )
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == (200 if ready else 503)
