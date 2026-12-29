"""Smoke test a protected loopback worker with a synthetic fixture."""

import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

APPROVED_DIGEST = "4099156b50740e196240d1048b21fc341d9165d0c69b069485bf1a72b3a69a10"

ROW = {
    "call_failure": 1,
    "complains": 0,
    "subscription_length": 15,
    "charge_amount": 2,
    "seconds_of_use": 500,
    "frequency_of_use": 35,
    "frequency_of_sms": 20,
    "distinct_called_numbers": 7,
    "tariff_plan": 1,
}


def check(route, data=None, authenticated=True, status=200):
    headers = {"Content-Type": "application/json"}
    if authenticated:
        headers["X-API-Key"] = os.environ["CHURNOPS_API_KEY"]
    request = Request(
        "http://127.0.0.1:8000/" + route,
        json.dumps(data).encode() if data is not None else None,
        headers,
    )
    try:
        with urlopen(request, timeout=5) as response:
            if response.status != status:
                raise RuntimeError(f"Unexpected status on {route}")
            return json.load(response)
    except HTTPError as exc:
        if exc.code != status:
            raise
    return None


if __name__ == "__main__":
    check("health")
    check("ready")
    info = check("version")
    if info.get("artifact_sha256") != APPROVED_DIGEST:
        raise RuntimeError("Unexpected serving artifact")
    if info["model"] != "linear-v1" or info["threshold"] != 0.18:
        raise RuntimeError("Unexpected model configuration")
    check("metrics", authenticated=False, status=401)
    check("predict", ROW, authenticated=False, status=401)
    check("predict", {}, status=422)
    check("openapi.json", status=404)
    single = check("predict", ROW)
    batch = check("predict/batch", [ROW, ROW])
    explanation = check("explain", ROW)
    if batch != [single, single] or explanation["probability"] != single["probability"]:
        raise RuntimeError("Prediction paths disagree")
    print("Protected linear-v1 smoke test passed")
