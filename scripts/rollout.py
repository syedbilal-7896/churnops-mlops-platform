"""Release a reviewed Git revision to an existing demo. Never create resources."""

import json
import math
import os
import re
import time
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from scripts.smoke import APPROVED_DIGEST, ROW


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def call(url, body=None, key=None, expected=200):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["X-API-Key"] = key
    req = Request(url, None if body is None else json.dumps(body).encode(), headers)
    try:
        with build_opener(NoRedirect).open(req, timeout=20) as reply:
            if reply.status != expected:
                raise RuntimeError("Unexpected response")
            return json.loads(reply.read(65536))
    except HTTPError as exc:
        if exc.code != expected:
            raise RuntimeError("Unexpected HTTP status") from None
        return None


def validate(base, hook, key, candidate, prior):
    if not re.fullmatch(r"https://[a-z0-9-]+\.onrender\.com", base):
        raise ValueError("Invalid demo origin")
    if not re.fullmatch(
        r"https://api\.render\.com/deploy/srv-[a-z0-9]+\?key=[a-zA-Z0-9._~-]+", hook
    ):
        raise ValueError("Invalid service hook")
    if (
        len(key.strip()) < 32
        or candidate == prior
        or not all(re.fullmatch("[0-9a-f]{40}", s) for s in [candidate, prior])
    ):
        raise ValueError("Invalid key or revisions")


def verify(base, key, sha, request=call):
    version = request(base + "/version")
    if version.get("artifact_sha256") != APPROVED_DIGEST:
        raise RuntimeError("Unexpected serving artifact")
    if (version.get("revision"), version.get("model"), version.get("threshold")) != (
        sha,
        "linear-v1",
        0.18,
    ):
        raise RuntimeError("Unexpected version")
    for path, expected in (("/health", "ok"), ("/ready", "ready")):
        if request(base + path) != {"status": expected}:
            raise RuntimeError(f"Unexpected {path} payload")
    request(base + "/predict", ROW, expected=401)
    request(base + "/metrics", expected=401)
    request(base + "/openapi.json", expected=404)
    request(base + "/predict", {}, key, expected=422)
    one = request(base + "/predict", ROW, key)
    if (
        not math.isclose(one["probability"], 0.01720458018894789, abs_tol=1e-10)
        or one["risk"] != "low"
        or one["version"] != version["model"]
        or one["threshold"] != version["threshold"]
    ):
        raise RuntimeError("Synthetic canary mismatch")
    if request(base + "/predict/batch", [ROW, ROW], key) != [one, one]:
        raise RuntimeError("Scoring paths disagree")
    explanation = request(base + "/explain", ROW, key)
    terms = explanation["contributions"]
    if (
        any(explanation[field] != value for field, value in one.items())
        or set(terms) != set(ROW)
        or not math.isclose(
            explanation["intercept"] + math.fsum(terms.values()),
            math.log(one["probability"] / (1 - one["probability"])),
            abs_tol=1e-10,
        )
    ):
        raise RuntimeError("Inconsistent explanation")
    if request(base + "/version") != version:
        raise RuntimeError("Serving revision changed during probe")


def deploy(candidate, prior, current, trigger, probe, pause=time.sleep):
    if current() != prior:
        raise RuntimeError("Approved rollback is not live")
    probe(prior)

    def wait(target, previous):
        for _ in range(40):
            pause(15)
            try:
                live = current()
            except (OSError, RuntimeError, ValueError):
                continue
            if live == target:
                return
            if live != previous:
                raise RuntimeError("Concurrent release, manual review required")
        raise RuntimeError("Unconfirmed rollout, inspect provider before retrying")

    trigger(candidate)
    wait(candidate, prior)
    try:
        probe(candidate)
    except (
        RuntimeError,
        OSError,
        ValueError,
        TypeError,
        LookupError,
        AttributeError,
        OverflowError,
    ):
        if current() != candidate:
            raise RuntimeError("State changed, rollback stopped") from None
        trigger(prior)
        wait(prior, candidate)
        probe(prior)
        raise RuntimeError(
            "Candidate failed, prior revision restored and verified"
        ) from None


if __name__ == "__main__":
    env = os.environ
    base, hook, key, sha, old = (
        env[name]
        for name in (
            "DEMO_ORIGIN",
            "RENDER_HOOK",
            "DEMO_KEY",
            "TARGET_SHA",
            "ROLLBACK_SHA",
        )
    )
    validate(base, hook, key, sha, old)
    if (
        sha != env["APPROVED_SHA"]
        or env["GITHUB_REPOSITORY"] != "syedbilal-7896/churnops-mlops-platform"
        or env["GITHUB_REF"] != "refs/heads/main"
    ):
        raise SystemExit("Unapproved revision")
    try:
        deploy(
            sha,
            old,
            lambda: call(base + "/version")["revision"],
            lambda rev: call(hook + "&ref=" + rev, {}),
            lambda rev: verify(base, key, rev),
        )
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from None
    except (OSError, ValueError, TypeError, LookupError, AttributeError, OverflowError):
        raise SystemExit(
            "Cannot verify release. Review service events before retrying."
        ) from None
