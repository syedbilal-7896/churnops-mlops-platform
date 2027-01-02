"""Synthetic checks sent exclusively to an ephemeral loopback receiver."""

import json
from unittest.mock import Mock

import pytest

from scripts import alerts


def snapshot(*failed):
    return {key: key not in failed for key in alerts.SIGNALS}


def test_loopback_groups_and_deduplicates_with_partial_resolution():
    with alerts.receiver() as (port, received):
        client = alerts.Notifications(port)
        client.update(snapshot())
        client.update(snapshot("api", "model", "scrape"))
        client.update(snapshot("api", "model", "scrape"))
        alerts.deliver(port, received[1])
        client.update(snapshot("model"))
        client.update(snapshot())
        client.update(snapshot())
        assert [
            (v["status"], v["signals"]) for v in map(json.loads, received.values())
        ] == [
            ("firing", ["api", "model", "scrape"]),
            ("resolved", ["api", "scrape"]),
            ("resolved", ["model"]),
        ]
        assert client.sent == 3 and not client.active


def test_conflicting_replay_and_unexpected_fields_rejected():
    with alerts.receiver() as (port, received):
        alerts.deliver(port, alerts.event(1, "firing", ("model",)))
        with pytest.raises(RuntimeError, match="409"):
            alerts.deliver(port, alerts.event(1, "resolved", ("model",)))
        with pytest.raises(RuntimeError, match="400"):
            alerts.deliver(port, alerts.event(2, "firing", ("unknown",)))
        assert len(received) == 1


def test_receiver_unavailable_and_recovery():
    with alerts.receiver() as (port, _):
        client = alerts.Notifications(port)
    with pytest.raises(RuntimeError, match="three attempts"):
        client.update(snapshot("prometheus", "scrape"))
    assert client.sent == 0 and client.pending
    with alerts.receiver() as (new_port, received):
        client.port = new_port
        client.update(snapshot())
        assert [json.loads(b)["status"] for b in received.values()] == [
            "firing",
            "resolved",
        ]
        assert not client.pending and not client.active


def test_retry_after_transient_http_failures(monkeypatch):
    connection = Mock()
    connection.getresponse.side_effect = [
        Mock(status=503),
        Mock(status=429),
        Mock(status=204),
    ]
    monkeypatch.setattr(alerts, "HTTPConnection", lambda *a, **kw: connection)
    alerts.deliver(1, b"fixture")
    assert connection.request.call_count == connection.close.call_count == 3


def test_partial_snapshot_cannot_resolve():
    with alerts.receiver() as (port, received):
        client = alerts.Notifications(port)
        client.update(snapshot("grafana"))
        with pytest.raises(ValueError):
            client.update({"grafana": True})
        assert len(received) == 1 and client.active == {"grafana"}
