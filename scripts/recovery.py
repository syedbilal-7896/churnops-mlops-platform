"""Stop only the disposable CI worker and verify two fresh scrape transitions."""

import base64
import json
import os
import subprocess
import time
from http.client import HTTPConnection
from urllib.request import urlopen

QUERY = "http://127.0.0.1:9090/api/v1/query?query=up%7Bjob%3D%22churnops%22%7D"


def sample():
    with urlopen(QUERY, timeout=4) as response:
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


def rehearse(change=compose, wait=wait_for):
    wait("1")
    try:
        change("stop")
        wait("0")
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
        "expr": 'up{job="churnops"}',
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


if __name__ == "__main__":
    if (
        os.getenv("GITHUB_ACTIONS") != "true"
        or os.getenv("COMPOSE_PROJECT_NAME") != "churnops_ci"
    ):
        raise SystemExit("Requires disposable CI stack")
    rehearse()
    check_grafana()
    print("Recovery verified: healthy, unavailable, healthy")
