"""Exercise real loopback delivery across a receiver process restart."""

import pytest

from scripts.alerts import SIGNALS, Notifications, deliver, event, receiver


def test_restart_replays_committed_event_once(tmp_path):
    database = tmp_path / "receipts.sqlite"
    with receiver(database) as (port, receipts):
        publisher = Notifications(port)
        publisher.update({k: k != "grafana" for k in SIGNALS})
        accepted = receipts[1]
    with receiver(database) as (new_port, restored):
        deliver(new_port, accepted)
        assert len(restored) == 1
        with pytest.raises(RuntimeError, match="409"):
            deliver(new_port, event(1, "resolved", ("grafana",)))
        publisher.port = new_port
        publisher.update(dict.fromkeys(SIGNALS, True))
        assert dict(restored) == {1: accepted, 2: event(2, "resolved", ("grafana",))}


def test_directory_rejected(tmp_path):
    with pytest.raises(ValueError, match="regular local"), receiver(tmp_path):
        pytest.fail("Invalid database accepted")
