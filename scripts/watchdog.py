"""One read-only host check of the local ChurnOps stack. No Docker socket or keys."""

import json
import time
from http.client import HTTPConnection, HTTPException
from urllib.parse import urlencode

UP = 'up{job="churnops"}'
MODEL = 'churnops_model_ready{job="churnops"}'
READY = f"({UP} == 1) and on(job, instance) ({MODEL} == 1)"
# A healthy but older model gauge must not certify the current scrape.
FRESH = (
    f"(timestamp({UP}) == on(job, instance) timestamp({MODEL})) "
    f"and on(job, instance) ({READY})"
)
QUERY_PATH = "/api/v1/query?" + urlencode({"query": FRESH})
MAX_AGE = 45  # Three configured scrape intervals.
MAX_BYTES = 16384


def fetch(port: int, path: str) -> bytes:
    connection = HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        connection.request("GET", path)
        reply = connection.getresponse()
        if reply.status != 200:
            raise ValueError("Unexpected HTTP status")
        payload = reply.read(MAX_BYTES + 1)
        if not payload or len(payload) > MAX_BYTES:
            raise ValueError("Unexpected payload size")
        return payload
    finally:
        connection.close()


def fresh(payload: bytes, now: float) -> bool:
    result = json.loads(payload)
    if result["status"] != "success" or result.get("warnings"):
        return False
    data = result["data"]
    if data["resultType"] != "vector" or len(data["result"]) != 1:
        return False
    item = data["result"][0]
    if item["metric"] != {"job": "churnops", "instance": "api:8000"}:
        return False
    # The first value is query time. The second is the actual scrape timestamp.
    _, stamp = item["value"]
    return isinstance(stamp, str) and 0 <= now - float(stamp) <= MAX_AGE


def inspect_stack(get=fetch, clock=time.time) -> dict[str, bool]:
    probes = {
        "api": lambda: json.loads(get(8000, "/health"))["status"] == "ok",
        "model": lambda: json.loads(get(8000, "/ready"))["status"] == "ready",
        "grafana": lambda: json.loads(get(3000, "/api/health"))["database"] == "ok",
        "prometheus": lambda: bool(get(9090, "/-/ready")),
        "scrape": lambda: fresh(get(9090, QUERY_PATH), clock()),
    }
    checks = {}
    for name, check in probes.items():
        try:
            checks[name] = check()
        except (
            OSError,
            HTTPException,
            ValueError,
            LookupError,
            TypeError,
            RecursionError,
        ):
            # Never echo response bodies or exception details into status logs.
            checks[name] = False
    return checks


def report(checks: dict[str, bool]) -> int:
    print(json.dumps(checks, sort_keys=True), flush=True)
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(report(inspect_stack()))
