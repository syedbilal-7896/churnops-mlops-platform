"""Verify the closed benchmark as bytes only. No model or label loading."""

import hashlib
import json
import platform
import sys
from datetime import UTC, datetime
from pathlib import Path

MANIFEST = Path("reports/frozen-manifest.json")
EXPECTED = "b68272e816c620747b8f2f1ceadb4a6c18a9b9f9a49c6b23f37022935071aa2b"


def digest(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing or linked file {path.name}")
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def verify(root: Path):
    manifest = root / MANIFEST
    if digest(manifest) != EXPECTED:
        raise ValueError("Unrecognized manifest")
    pins = json.loads(manifest.read_bytes())
    for name, expected in pins.items():
        if digest(root / name) != expected:
            raise ValueError(f"Evidence mismatch for {name}")
    return pins


def run(root: Path, execute):
    pins = verify(root)
    audit = root / "mlruns" / "reviews"
    audit.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC)
    record = {
        "started": now.isoformat(),
        "python": platform.python_version(),
        "inputs": pins,
        "development_lock": digest(root / "requirements-dev.txt"),
        "scope": "local-sandbox",
        "approval": False,
    }
    with (audit / (now.strftime("%Y%m%dT%H%M%S%fZ") + ".jsonl")).open("x") as output:

        def write(event):
            print(json.dumps(event), file=output, flush=True)

        write(record)
        try:
            result = execute(root / "mlruns")
            verify(root)
            if (
                result["sandbox"] is not True
                or result["promoted"] != result["rolled_back"]
            ):
                raise RuntimeError("Unverified rollback")
        except Exception as exc:
            write({"status": "failed", "exception": type(exc).__name__})
            raise
        write({"status": "verified", "result": result})
    return result


if __name__ == "__main__":
    if sys.argv[1:] == ["drill"]:
        from churnops.promotion import drill

        print(json.dumps(run(Path.cwd(), drill)))
    elif len(sys.argv) == 1:
        print(f"Verified {len(verify(Path.cwd()))} frozen files")
    else:
        raise SystemExit("Use evidence.py [drill]")
