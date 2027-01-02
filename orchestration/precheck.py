"""Custodian-only intake against a separately pinned prospective reservation."""

import hashlib
import json
from datetime import UTC, date, datetime
from pathlib import Path

from orchestration.gate import prospective
from orchestration.register import digest, study, unique


def precheck(
    receipt: Path,
    trusted_sha256: str,
    protocol: Path,
    artifact: Path,
    approval: Path,
    cohort: Path,
    history: Path,
    attestation: Path,
    cutoff: date,
    today: date,
) -> str:
    """Return a review decision without disclosing counts or scoring a model."""
    try:
        if receipt.is_symlink() or not receipt.is_file():
            return "blocked: invalid reservation"
        with receipt.open("rb") as stream:
            raw = stream.read(524289)
        if len(raw) > 524288 or hashlib.sha256(raw).hexdigest() != trusted_sha256:
            return "blocked: unverified reservation"
        record = json.loads(raw, object_pairs_hook=unique)
        design, plan = study(protocol, artifact)
        recorded = datetime.fromisoformat(record["recorded_utc"])
        if (
            recorded.tzinfo is None
            or recorded.astimezone(UTC).date() > cutoff
            or record["study"] != plan
            or record["protocol_sha256"] != hashlib.sha256(design).hexdigest()
            or record["approval_sha256"] != digest(approval)
            or record["status"] != "pending independent verification"
        ):
            return "blocked: reservation mismatch"
    except (ValueError, OSError, LookupError, TypeError, RecursionError, OverflowError):
        return "blocked: invalid study evidence"
    return prospective(
        cohort,
        history,
        cutoff,
        today,
        attestation,
        with_features=True,
        minimum_per_class=plan["minimum_per_class"],
        minimum_total=plan["minimum_total"],
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("trusted_sha256")
    for field in (
        "protocol",
        "artifact",
        "approval",
        "cohort",
        "history",
        "attestation",
    ):
        parser.add_argument(field, type=Path)
    parser.add_argument("cutoff", type=date.fromisoformat)
    decision = precheck(**vars(parser.parse_args()), today=datetime.now(UTC).date())
    print(decision)
    raise SystemExit(0 if decision.startswith("review required:") else 1)
