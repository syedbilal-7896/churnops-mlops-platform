from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml
from fastapi.testclient import TestClient

from churnops.api import create_app
from scripts.rollout import NoRedirect, deploy, validate, verify

NEW = "a" * 40
OLD = "b" * 40
KEY = "k" * 40
BASE = "https://example.onrender.com"
HOOK = "https://api.render.com/deploy/srv-synthetic?key=fixture"


@pytest.mark.parametrize(
    "bad",
    [
        ("http://example.onrender.com", HOOK, KEY, NEW, OLD),
        (BASE + ".invalid", HOOK, KEY, NEW, OLD),
        (BASE, HOOK + "&ref=other", KEY, NEW, OLD),
        (BASE, HOOK.replace("api.render.com", "invalid"), KEY, NEW, OLD),
        (BASE, HOOK, "short", NEW, OLD),
        (BASE, HOOK, KEY, OLD, OLD),
        (BASE, HOOK, KEY, "main", OLD),
    ],
)
def test_reject(bad):
    with pytest.raises(ValueError):
        validate(*bad)


def test_protected_probe(monkeypatch):
    validate(BASE, HOOK, KEY, NEW, OLD)
    monkeypatch.setenv("RENDER_GIT_COMMIT", NEW)
    monkeypatch.setenv("CHURNOPS_MODE", "protected")
    monkeypatch.setenv("CHURNOPS_API_KEY", KEY)
    monkeypatch.setenv(
        "CHURNOPS_SHA256",
        "4099156b50740e196240d1048b21fc341d9165d0c69b069485bf1a72b3a69a10",
    )
    with TestClient(create_app()) as c:

        def request(url, body=None, key=None, expected=200):
            r = c.request(
                "POST" if body is not None else "GET",
                url[len(BASE) :],
                json=body,
                headers={"X-API-Key": key} if key else {},
            )
            assert r.status_code == expected
            return r.json() if expected == 200 else None

        verify(BASE, KEY, NEW, request)
        with pytest.raises(RuntimeError):
            verify(BASE, KEY, OLD, request)
    assert NoRedirect().redirect_request() is None


def test_success():
    fired = []
    probe = Mock()
    deploy(
        NEW,
        OLD,
        Mock(side_effect=[OLD, OLD, OSError(), NEW]),
        fired.append,
        probe,
        lambda _: None,
    )
    assert fired == [NEW]
    assert [c.args[0] for c in probe.call_args_list] == [OLD, NEW]


def test_restore():
    fired = []
    probe = Mock(side_effect=[None, RuntimeError("bad canary"), None])
    deploy_state = Mock(side_effect=[OLD, NEW, NEW, OLD])
    with pytest.raises(RuntimeError, match="restored and verified"):
        deploy(NEW, OLD, deploy_state, fired.append, probe, lambda _: None)
    assert fired == [NEW, OLD]
    assert probe.call_count == 3


@pytest.mark.parametrize(
    "revisions,count", [([NEW], 0), ([OLD, "c" * 40], 1), ([OLD] * 41, 1)]
)
def test_ambiguous(revisions, count):
    fired = []
    with pytest.raises(RuntimeError):
        deploy(
            NEW, OLD, Mock(side_effect=revisions), fired.append, Mock(), lambda _: None
        )
    assert len(fired) == count


def test_no_untrusted_deployment():
    wf = yaml.safe_load(Path(".github/workflows/demo.yml").read_text())
    job = wf["jobs"]["release"]
    assert job["environment"] == "approved-free-demo"
    assert set(wf["permissions"].values()) == {"read"}
    for check in (
        "head_sha == github.sha",
        "head_repository.full_name == github.repository",
        "conclusion == 'success'",
        "event == 'push'",
        "CHURNOPS_FREE_DEMO",
    ):
        assert check in job["if"]
    assert "ci.yml assurance.yml" in job["steps"][1]["run"]


@pytest.mark.parametrize("extra", [{}, {"artifact_sha256": "0" * 64}])
def test_wrong_artifact_stops_before_sending_credentials(extra):
    request = Mock(
        return_value={"revision": NEW, "model": "linear-v1", "threshold": 0.18, **extra}
    )
    with pytest.raises(RuntimeError, match="serving artifact"):
        verify(BASE, KEY, NEW, request)
    request.assert_called_once_with(BASE + "/version")


@pytest.mark.parametrize("path", ["/health", "/ready"])
def test_false_healthy_status_rejected_before_credentials(path):
    from scripts.smoke import APPROVED_DIGEST

    def request(url):
        if url.endswith("/version"):
            return {
                "revision": NEW,
                "model": "linear-v1",
                "threshold": 0.18,
                "artifact_sha256": APPROVED_DIGEST,
            }
        return {"status": "unavailable" if url.endswith(path) else "ok"}

    with pytest.raises(RuntimeError, match="payload"):
        verify(BASE, KEY, NEW, request)


@pytest.mark.parametrize(
    "fault", ["version", "threshold", "contributions", "intercept", "revision"]
)
def test_cross_endpoint_inconsistency_is_rejected(monkeypatch, fault):
    from scripts.smoke import APPROVED_DIGEST

    monkeypatch.setenv("RENDER_GIT_COMMIT", NEW)
    monkeypatch.setenv("CHURNOPS_MODE", "protected")
    monkeypatch.setenv("CHURNOPS_API_KEY", KEY)
    monkeypatch.setenv("CHURNOPS_SHA256", APPROVED_DIGEST)
    with TestClient(create_app()) as client:
        seen_version = False

        def request(url, body=None, key=None, expected=200):
            nonlocal seen_version
            path = url[len(BASE) :]
            response = client.request(
                "POST" if body is not None else "GET",
                path,
                json=body,
                headers={"X-API-Key": key} if key else {},
            )
            assert response.status_code == expected
            data = response.json()
            if path == "/explain" and fault != "revision":
                data[fault] = {
                    "version": "other",
                    "threshold": 0.9,
                    "contributions": {},
                    "intercept": 10,
                }[fault]
            if path == "/version":
                if seen_version and fault == "revision":
                    data["revision"] = OLD
                seen_version = True
            return data

        with pytest.raises(
            RuntimeError, match="Inconsistent explanation|Serving revision changed"
        ):
            verify(BASE, KEY, NEW, request)
