"""Bounded Linux loopback benchmark. Never accepts a remote target."""

import asyncio
import hashlib
import json
import math
import os
import platform
import secrets
import socket
import sys
import time
from pathlib import Path

import httpx

from churnops.api import Customer, read_model, score

ROW = dict(zip(Customer.model_fields, [1, 0, 15, 2, 500, 35, 20, 7, 1], strict=True))
MODEL = Path("artifacts/model.json")
clock = time.perf_counter


def percentiles(seconds: list[float]) -> dict:
    values = sorted(seconds)
    return {
        f"p{p}_ms": round(1000 * values[math.ceil(len(values) * p / 100) - 1], 4)
        for p in (50, 95, 99)
    }


def memory(pid: int) -> dict:
    return {
        line.split(":")[0] + "_KiB": int(line.split()[1])
        for line in Path(f"/proc/{pid}/status").read_text().splitlines()
        if line.startswith(("VmRSS:", "VmHWM:"))
    }


async def bench(
    client: httpx.AsyncClient, expected: float, path: str, batch: int, workers: int
) -> dict:
    payload = [ROW] * batch if batch > 1 else ROW

    async def request():
        t = clock()
        try:
            r = await client.post(path, json=payload)
            elapsed = clock() - t
            r.raise_for_status()
            data = r.json()
            values = data if batch > 1 else [data]
            valid = len(values) == batch and all(
                math.isclose(x["probability"], expected) for x in values
            )
            return elapsed, valid
        except (httpx.HTTPError, KeyError, TypeError, ValueError):
            return clock() - t, False

    for _ in range(10):
        if not (await request())[1]:
            raise RuntimeError("Warm-up failed")

    async def worker():
        return [await request() for _ in range(104 // workers)]

    t = clock()
    result = await asyncio.gather(*(worker() for _ in range(workers)))
    elapsed = clock() - t
    samples = [x for run in result for x in run]
    good = sum(valid for _, valid in samples)
    return {
        "path": path,
        "batch": batch,
        "concurrency": workers,
        "requests": len(samples),
        "error_rate": 1 - good / len(samples),
        "successful_rps": round(good / elapsed, 2),
        **percentiles([v for v, _ in samples]),
    }


async def main():
    token = secrets.token_hex(32)
    digest = hashlib.sha256(MODEL.read_bytes()).hexdigest()
    if digest != json.loads(Path("reports/demo.json").read_text())["model_sha256"]:
        raise ValueError("Unexpected demo digest")
    env = {
        **os.environ,
        "CHURNOPS_MODE": "protected",
        "CHURNOPS_API_KEY": token,
        "CHURNOPS_RPM": "10000",
        "CHURNOPS_MODEL": str(MODEL),
        "CHURNOPS_SHA256": digest,
        "CHURNOPS_THRESHOLD": "",
    }
    os.environ.update(
        {k: v for k, v in env.items() if k in ("CHURNOPS_SHA256", "CHURNOPS_THRESHOLD")}
    )
    times = []
    for _ in range(100):
        t = clock()
        model = read_model(MODEL)
        times.append(clock() - t)
        if model is None:
            raise RuntimeError("Model unavailable")
    expected = score(ROW, model)["probability"]
    print(
        platform.platform(),
        platform.python_version(),
        next(
            (
                line
                for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")
            ),
            "unknown",
        ),
        len(os.sched_getaffinity(0)),
    )
    print(digest, percentiles(times))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        async with httpx.AsyncClient(
            base_url=url, headers={"X-API-Key": token}, trust_env=False, timeout=5
        ) as client:
            start = clock()
            proc = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "uvicorn",
                "churnops.api:app",
                "--fd",
                str(sock.fileno()),
                "--no-access-log",
                "--no-proxy-headers",
                env=env,
                pass_fds=(sock.fileno(),),
            )
            try:
                while proc.returncode is None and clock() - start < 15:
                    try:
                        if (await client.get("/ready")).is_success:
                            break
                    except httpx.ConnectError:
                        pass
                    await asyncio.sleep(0.01)
                else:
                    raise RuntimeError("Startup failed")
                print(
                    "startup_ms", round(1000 * (clock() - start), 2), memory(proc.pid)
                )
                for path, batch in [
                    ("/predict", 1),
                    ("/explain", 1),
                    ("/predict/batch", 32),
                ]:
                    for workers in (1, 8):
                        print(
                            await bench(client, expected, path, batch, workers),
                            flush=True,
                        )
                print("end", memory(proc.pid))
            finally:
                proc.terminate()
                await asyncio.wait_for(proc.wait(), timeout=10)


if __name__ == "__main__":
    asyncio.run(main())
