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
