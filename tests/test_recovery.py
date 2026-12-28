import pytest

from scripts.recovery import rehearse, wait_for


def test_scrape_transitions_and_recovery():
    calls = []
    states = iter(["1", "1", "0", "0", "1"])
    rehearse(
        calls.append,
        lambda desired: wait_for(desired, lambda: next(states), lambda _: None),
    )
    assert calls == ["stop", "start"]


def test_unobserved_outage_still_restarts():
    calls = []
    with pytest.raises(RuntimeError, match="reach 0"):
        rehearse(
            calls.append, lambda desired: wait_for(desired, lambda: "1", lambda _: None)
        )
    assert calls == ["stop", "start"]


def test_grafana_requires_single_healthy_series():
    from scripts.recovery import confirmed

    frame = {"data": {"values": [[1000], [1]]}}
    result = {"results": {"A": {"frames": [frame]}}}
    assert confirmed(result)
    frame["data"]["values"][-1][-1] = 0
    assert not confirmed(result)
    assert not confirmed({"results": {"A": {"error": "offline"}}})


def test_restart_services_in_order_with_transient_errors():
    from unittest.mock import Mock

    from scripts.recovery import restart_monitors

    changes = []
    probe = Mock(side_effect=[ConnectionRefusedError(), False, True, True])
    restart_monitors(changes.append, probe, lambda _: None)
    assert changes == ["prometheus", "grafana"]
    assert probe.call_count == 4


def test_no_second_restart_if_first_never_recovers():
    from scripts.recovery import restart_monitors

    changes = []
    with pytest.raises(RuntimeError, match="prometheus recovery timed out"):
        restart_monitors(
            changes.append,
            lambda _: False,
            lambda _: None,
            iter([0, 1, 2, 80]).__next__,
        )
    assert changes == ["prometheus"]


def test_monitor_scoping(monkeypatch):
    from scripts.recovery import restart

    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("COMPOSE_PROJECT_NAME", "local")
    with pytest.raises(RuntimeError, match="disposable"):
        restart("grafana")
    monkeypatch.setenv("COMPOSE_PROJECT_NAME", "churnops_ci")
    with pytest.raises(RuntimeError, match="disposable"):
        restart("api")


def test_recovery_needs_fresh_scrape_database_and_authenticated_query(monkeypatch):
    import io
    from unittest.mock import Mock

    from scripts import recovery

    call = Mock(side_effect=[None, "9", "10", "11", "12", "13"])
    monkeypatch.setattr(recovery, "sample", call)
    health = Mock(
        side_effect=[
            io.BytesIO(b'{"database":"bad"}'),
            io.BytesIO(b'{"database":"ok"}'),
            io.BytesIO(b'{"database":"ok"}'),
        ]
    )
    monkeypatch.setattr(recovery, "urlopen", health)
    auth = Mock(side_effect=[RuntimeError("unconfirmed query"), None])
    monkeypatch.setattr(recovery, "check_grafana", auth)
    for _ in range(4):
        assert not recovery.check_stack(10)
    auth.assert_not_called()
    with pytest.raises(RuntimeError, match="unconfirmed query"):
        recovery.check_stack(10)
    assert recovery.check_stack(10)
    assert auth.call_count == 2
