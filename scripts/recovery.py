"""Exercise worker and monitoring recovery in the disposable CI stack."""

import base64
import json
import os
import subprocess
import time
from http.client import HTTPConnection, HTTPException
from urllib.request import urlopen

from scripts.alerts import Notifications, receiver
from scripts.watchdog import QUERY_PATH, READY, inspect_stack, report

QUERY = "http://127.0.0.1:9090/api/v1/query?query=up%7Bjob%3D%22churnops%22%7D"


def sample(url=QUERY):
    with urlopen(url, timeout=4) as response:
        series = json.load(response)["data"]["result"]
    if not series:
        return None
    if len(series) != 1 or series[0]["metric"]["instance"] != "api:8000":
        raise RuntimeError("Expected exactly one local worker")
    return series[0]["value"][1]


def wait_for(expected, probe=sample, pause=time.sleep):
    for _ in range(26):
        if probe() == expected:
            return
        pause(2)
    raise RuntimeError(f"Protected scrape did not reach {expected}")


def compose(action):
    subprocess.run(["docker", "compose", action, "api"], check=True, timeout=45)


def rehearse(change=compose, wait=wait_for, observe=None):
    wait("1")
    try:
        change("stop")
        wait("0")
        if observe:
            observe("api")
    finally:
        change("start")
    wait("1")


def confirmed(result):
    query = result["results"]["A"]
    if query.get("error"):
        return False
    frames = query.get("frames", [])
    return len(frames) == 1 and frames[0]["data"]["values"][-1][-1] == 1


def check_grafana():
    auth = base64.b64encode(
        ("admin:" + os.environ["GRAFANA_ADMIN_PASSWORD"]).encode()
    ).decode()
    query = {
        "refId": "A",
        "datasource": {"type": "prometheus", "uid": "churnops"},
        "expr": READY,
        "instant": True,
        "range": False,
        "intervalMs": 15000,
        "maxDataPoints": 100,
    }
    body = json.dumps({"from": "now-5m", "to": "now", "queries": [query]})
    conn = HTTPConnection("127.0.0.1", 3000, timeout=15)
    try:
        conn.request(
            "POST",
            "/api/ds/query",
            body,
            {"Content-Type": "application/json", "Authorization": "Basic " + auth},
        )
        reply = conn.getresponse()
        if reply.status != 200 or not confirmed(json.load(reply)):
            raise RuntimeError(
                f"Grafana failed to confirm recovered scrape (HTTP {reply.status})"
            )
    finally:
        conn.close()


def verify_outage(service):
    expected = {
        "api": {"api", "model", "scrape"},
        "prometheus": {"prometheus", "scrape"},
        "grafana": {"grafana"},
    }
    checks = inspect_stack()
    report(checks)
    failed = {name for name, ok in checks.items() if not ok}
    if failed != expected[service]:
        raise RuntimeError(f"Unexpected failure pattern during {service} outage")
    print(f"Watchdog isolated {service} outage", flush=True)
    return checks


def restart(service, observe=verify_outage):
    if (
        os.getenv("GITHUB_ACTIONS") != "true"
        or os.getenv("COMPOSE_PROJECT_NAME") != "churnops_ci"
        or service not in {"prometheus", "grafana"}
    ):
        raise RuntimeError("Requires disposable CI monitoring service")
    try:
        subprocess.run(["docker", "compose", "stop", service], check=True, timeout=45)
        observe(service)
    finally:
        subprocess.run(["docker", "compose", "start", service], check=True, timeout=45)


def check_stack(since):
    # Require both worker signals to come from the same post-start scrape.
    value = sample("http://127.0.0.1:9090" + QUERY_PATH)
    if value is None or not float(value) > since:
        return False
    with urlopen("http://127.0.0.1:3000/api/health", timeout=4) as response:
        if json.load(response).get("database") != "ok":
            return False
    check_grafana()
    return True


def restart_monitors(
    change=restart,
    probe=check_stack,
    pause=time.sleep,
    clock=time.monotonic,
    recovered=None,
):
    for service in ("prometheus", "grafana"):
        start = clock()
        change(service)
        since = time.time()
        deadline = clock() + 75
        while clock() < deadline:
            try:
                if probe(since):
                    if recovered:
                        recovered(service)
                    print(
                        f"{service} recovery verified in {clock() - start:.2f}s",
                        flush=True,
                    )
                    break
            except (OSError, HTTPException):
                # Transient connection failures during startup are expected.
                pass
            pause(2)
        else:
            raise RuntimeError(f"{service} recovery timed out")


if __name__ == "__main__":
    if (
        os.getenv("GITHUB_ACTIONS") != "true"
        or os.getenv("COMPOSE_PROJECT_NAME") != "churnops_ci"
    ):
        raise SystemExit("Requires disposable CI stack")
    with receiver() as (port, received):
        channel = Notifications(port)
        started = {}

        def observe(service):
            checks = verify_outage(service)
            channel.update(checks)
            channel.update(checks)  # Same sample must not send a second notification.
            print(
                f"{service} detection and delivery in {time.monotonic() - started[service]:.2f}s",
                flush=True,
            )

        def resolved(service):
            checks = inspect_stack()
            if report(checks):
                raise RuntimeError(f"{service} recovery incomplete")
            channel.update(checks)

        def cycle(service):
            started[service] = time.monotonic()
            restart(service, observe)

        def worker(action):
            if action == "stop":
                started["api"] = time.monotonic()
            compose(action)

        rehearse(change=worker, observe=observe)
        check_grafana()
        resolved("api")
        print("Recovery verified: healthy, unavailable, healthy")
        restart_monitors(change=cycle, recovered=resolved)
        if len(received) != 6 or channel.sent != 6 or channel.active:
            raise RuntimeError("Expected three complete outage notification pairs")
        print("Local delivery verified for all three outages")
