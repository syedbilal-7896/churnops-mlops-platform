"""Reserve an outcome-blind study ID in a private local directory."""

import hashlib
import json
import math
import os
import re
from datetime import UTC, datetime
from pathlib import Path

TEXT = {
    "sampling_frame",
    "exclusions",
    "subgroups",
    "failure_rule",
    "endpoint",
    "permission_ref",
    "linkage_ref",
    "review_ref",
}


def digest(path: Path) -> str:
    if path.is_symlink() or not path.is_file() or not path.stat().st_size:
        raise ValueError("Require regular nonempty evidence")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def unique(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError("Ambiguous protocol")
    return dict(pairs)


def study(protocol: Path, artifact: Path) -> tuple[bytes, dict]:
    if (
        protocol.is_symlink()
        or not protocol.is_file()
        or protocol.stat().st_size > 65536
    ):
        raise ValueError("Invalid study file")
    raw = protocol.read_bytes()
    plan = json.loads(raw, object_pairs_hook=unique)
    fields = TEXT | {
        "study_id",
        "model_sha256",
        "threshold",
        "minimum_per_class",
        "minimum_total",
        "horizon_months",
    }
    if (
        not isinstance(plan, dict)
        or set(plan) != fields
        or any(type(plan[k]) is not str or not plan[k].strip() for k in TEXT)
    ):
        raise ValueError("Incomplete study design")
    key = plan["study_id"]
    threshold = plan["threshold"]
    if (
        not isinstance(key, str)
        or not re.fullmatch("[a-z][a-z0-9-]{2,63}", key)
        or type(threshold) not in (float, int)
        or not 0 < threshold < 1
        or not math.isfinite(threshold)
        or type(plan["minimum_per_class"]) is not int
        or plan["minimum_per_class"] < 30
        or type(plan["minimum_total"]) is not int
        or plan["minimum_total"] < max(200, 2 * plan["minimum_per_class"])
        or type(plan["horizon_months"]) is not int
        or plan["horizon_months"] != 3
        or plan["model_sha256"] != digest(artifact)
    ):
        raise ValueError("Incompatible protocol or model")
    return raw, plan


def register(directory: Path, protocol: Path, artifact: Path, approval: Path) -> Path:
    """Record metadata only. No access to predictors or outcomes."""
    if (
        directory.is_symlink()
        or not directory.is_dir()
        or directory.stat().st_mode & 0o077
    ):
        raise ValueError("Use a private directory")
    raw, plan = study(protocol, artifact)
    key = plan["study_id"]
    record = {
        "study": plan,
        "protocol_sha256": hashlib.sha256(raw).hexdigest(),
        "approval_sha256": digest(approval),
        "recorded_utc": datetime.now(UTC).isoformat(),
        "status": "pending independent verification",
    }
    payload = json.dumps(record, sort_keys=True, allow_nan=False).encode()
    target = directory / (key + ".json")
    with os.fdopen(
        os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb"
    ) as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    return target


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("directory", "protocol", "artifact", "approval"):
        parser.add_argument(field, type=Path)
    print(register(**vars(parser.parse_args())).name)
