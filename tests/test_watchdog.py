"""Synthetic health responses for the local single-worker topology."""

import json
from http.client import BadStatusLine
from unittest.mock import Mock, call

import pytest

from scripts import recovery, watchdog


def series(stamp="85"):
    return {
        "metric": {"job": "churnops", "instance": "api:8000"},
        "value": [100, stamp],
    }


def vector(*items):
    return json.dumps(
        {"status": "success", "data": {"resultType": "vector", "result": items}}
    ).encode()


def healthy(port, path):
    return {
        (8000, "/health"): b'{"status":"ok"}',
        (8000, "/ready"): b'{"status":"ready"}',
        (3000, "/api/health"): b'{"database":"ok"}',
        (9090, "/-/ready"): b"Ready",
        (9090, watchdog.QUERY_PATH): vector(series()),
    }[port, path]


def test_watchdog_success(capsys):
    checks = watchdog.inspect_stack(healthy, lambda: 100)
    assert set(checks) == {"api", "model", "grafana", "prometheus", "scrape"}
    assert watchdog.report(checks) == 0
    assert json.loads(capsys.readouterr().out) == checks
    assert watchdog.fresh(vector(series("55")), 100)


@pytest.mark.parametrize("stamp", ["54.99", "101", "NaN", "Inf", "unknown", None])
def test_query_time_cannot_mask_bad_scrape(stamp):
    checks = watchdog.inspect_stack(
        lambda port, path: (
            vector(series(stamp))
            if path == watchdog.QUERY_PATH
            else healthy(port, path)
        ),
        lambda: 100,
    )
    assert not checks["scrape"]
    assert sum(checks.values()) == 4


def test_target_identity_and_completeness():
    wrong = series()
    wrong["metric"]["instance"] = "other:8000"
    for payload in [vector(), vector(wrong), vector(series(), series())]:
        assert not watchdog.fresh(payload, 100)
    response = json.loads(vector(series()))
    response["warnings"] = ["partial data"]
    assert not watchdog.fresh(json.dumps(response).encode(), 100)


def test_check_all_components_without_logging_sensitive_values(capsys):
    get = Mock(
        side_effect=[
            TimeoutError("sensitive"),
            BadStatusLine("sensitive"),
            b'{"database":"error"}',
            ConnectionRefusedError(),
            b"sensitive",
        ]
    )
    checks = watchdog.inspect_stack(get)
    assert get.call_count == 5
    assert not any(checks.values())
    assert watchdog.report(checks) == 1
    assert "sensitive" not in capsys.readouterr().out


@pytest.mark.parametrize(
    ("status", "body"), [(302, b"moved"), (200, b""), (200, b"x" * 16385)]
)
def test_reject_redirect_and_bad_body_sizes(monkeypatch, status, body):
    connection = Mock()
    reply = connection.getresponse.return_value
    reply.status = status
    reply.read.return_value = body
    factory = Mock(return_value=connection)
    monkeypatch.setattr(watchdog, "HTTPConnection", factory)
    with pytest.raises(ValueError):
        watchdog.fetch(8000, "/ready")
    factory.assert_called_once_with("127.0.0.1", 8000, timeout=3)
    connection.request.assert_called_once_with("GET", "/ready")
    connection.close.assert_called_once()


@pytest.mark.parametrize("service", ["api", "prometheus", "grafana"])
def test_exact_outage_pattern(monkeypatch, service):
    def stopped(port, path):
        if port == {"api": 8000, "grafana": 3000, "prometheus": 9090}[service]:
            raise ConnectionRefusedError()
        if service == "api" and path == watchdog.QUERY_PATH:
            return vector()
        return healthy(port, path)

    checks = watchdog.inspect_stack(stopped, lambda: 100)
    monkeypatch.setattr(recovery, "inspect_stack", lambda: checks)
    recovery.verify_outage(service)
    checks["model"] = not checks["model"]
    with pytest.raises(RuntimeError, match="failure pattern"):
        recovery.verify_outage(service)


def test_restart_still_attempted_on_failed_diagnosis(monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("COMPOSE_PROJECT_NAME", "churnops_ci")
    run = Mock()
    monkeypatch.setattr(recovery.subprocess, "run", run)
    monkeypatch.setattr(recovery, "inspect_stack", lambda: {"api": False})
    with pytest.raises(RuntimeError, match="failure pattern"):
        recovery.restart("grafana")
    assert run.call_args_list == [
        call(["docker", "compose", action, "grafana"], check=True, timeout=45)
        for action in ("stop", "start")
    ]
