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
    for name in ("SHA256", "API_KEY", "THRESHOLD", "RPM"):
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
