"""Rehearse a cold API restore from a private, allowlisted file backup."""

import hashlib
import json
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import URLError

from scripts.rollout import call, verify
from scripts.smoke import APPROVED_DIGEST

FILES = (
    "Dockerfile",
    "locks/api.txt",
    "artifacts/model.json",
    "src/churnops/__init__.py",
    "src/churnops/api.py",
    "src/churnops/schema.py",
)


def snapshot(root: Path) -> dict[str, bytes]:
    data = {}
    for name in FILES:
        path = root / name
        if path.resolve() != root.resolve() / name or not path.is_file():
            raise ValueError(f"Missing or linked input: {name}")
        with path.open("rb") as source:
            content = source.read(1_048_577)
        if not 0 < len(content) <= 1_048_576:
            raise ValueError("Invalid backup file size")
        data[name] = content
    if hashlib.sha256(data["artifacts/model.json"]).hexdigest() != APPROVED_DIGEST:
        raise ValueError("Unapproved scorer")
    return data


def fingerprints(data):
    return {name: hashlib.sha256(value).hexdigest() for name, value in data.items()}


def write_new(root, data):
    root.mkdir(mode=0o700)
    for name in FILES:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as target:
            target.write(data[name])


def restore(backup, destination, trusted):
    data = snapshot(backup)
    if fingerprints(data) != trusted:
        raise ValueError("Backup differs from trusted snapshot")
    write_new(destination, data)
    if fingerprints(snapshot(destination)) != trusted:
        raise ValueError("Restore mismatch")


def probe(root, revision):
    key = secrets.token_hex(32)
    # Isolate the import path even if the development package is installed editable.
    code = """
import sys, pathlib, uvicorn
sys.path.insert(0,str(pathlib.Path('src').resolve()))
from churnops import api,schema
for module in (api,schema):
    if pathlib.Path(module.__file__).resolve().parent != pathlib.Path('src/churnops').resolve():
        raise RuntimeError('Wrong import origin')
uvicorn.run(api.app,fd=int(sys.argv[1]),access_log=False,proxy_headers=False)
"""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        base = f"http://127.0.0.1:{sock.getsockname()[1]}"
        proc = subprocess.Popen(
            [sys.executable, "-I", "-c", code, str(sock.fileno())],
            cwd=root,
            env={
                "CHURNOPS_MODE": "protected",
                "CHURNOPS_API_KEY": key,
                "CHURNOPS_SHA256": APPROVED_DIGEST,
                "RENDER_GIT_COMMIT": revision,
            },
            pass_fds=(sock.fileno(),),
        )
        try:
            deadline = time.monotonic() + 25
            while time.monotonic() < deadline and proc.poll() is None:
                try:
                    call(base + "/ready")
                    break
                except URLError:
                    time.sleep(0.05)
            else:
                raise RuntimeError("Restored API failed startup")
            verify(base, key, revision)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


if __name__ == "__main__":
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    subprocess.run(
        ["git", "diff", "--exit-code", "--quiet", "HEAD", "--", *FILES], check=True
    )
    with tempfile.TemporaryDirectory() as folder:
        source = snapshot(Path.cwd())
        trusted = fingerprints(source)
        backup = Path(folder) / "backup"
        write_new(backup, source)
        target = Path(folder) / "restored"
        start = time.monotonic()
        restore(backup, target, trusted)
        probe(target, revision)
        print(
            json.dumps(
                {
                    "restored_files": len(trusted),
                    "revision": revision,
                    "protected_canary": "passed",
                    "seconds": round(time.monotonic() - start, 3),
                }
            )
        )
