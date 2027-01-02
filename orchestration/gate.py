"""Evaluate eligibility for human review without mutating production state."""

import csv
from datetime import date
from pathlib import Path


def review(cohort: Path, history: Path, cutoff: date, today: date) -> str:
    """Legacy count-only screen for compatibility. Never authorize prospective use."""
    known = set(history.read_text().splitlines())
    if not known or "" in known:
        raise ValueError("Require a populated history")
    seen: set[str] = set()
    events = 0
    with cohort.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["id", "label_date", "churn"]:
            raise ValueError("Unexpected cohort schema")
        for row in reader:
            key = row["id"]
            if (
                None in row
                or not key
                or not key.isascii()
                or not key.isalnum()
                or key in seen
                or key in known
            ):
                return "blocked: stale or invalid id"
            if (
                row["churn"] not in ("0", "1")
                or not row["label_date"]
                or not cutoff < date.fromisoformat(row["label_date"]) <= today
            ):
                return "blocked: invalid outcome"
            seen.add(key)
            events += int(row["churn"])
    if len(seen) < 200 or min(events, len(seen) - events) < 30:
        return "blocked: insufficient evidence"
    return "review required: eligible for cohort audit"


def prospective(
    cohort: Path,
    history: Path,
    cutoff: date,
    today: date,
    attestation: Path,
    *,
    with_features: bool = False,
    minimum_per_class: int = 30,
    minimum_total: int = 200,
) -> str:
    """Check independently reviewed metadata before allowing a human audit."""
    import calendar
    import hashlib
    import io
    import json
    import re

    from churnops.schema import Customer

    if (
        type(minimum_total) is not int
        or type(minimum_per_class) is not int
        or minimum_total < 200
        or minimum_per_class < 30
    ):
        return "blocked: invalid study limits"
    fields = list(Customer.model_fields) if with_features else []

    def bounded(path, limit):
        with path.open("rb") as f:
            content = f.read(limit + 1)
        if len(content) > limit:
            raise ValueError("Intake exceeds local limit")
        return content

    def unique(pairs):
        if len(pairs) != len(dict(pairs)):
            raise ValueError("Ambiguous manifest")
        return dict(pairs)

    try:
        raw = bounded(cohort, 16_777_216)
        previous = bounded(history, 16_777_216)
        meta = json.loads(
            bounded(attestation, 1_048_576).decode("utf-8"), object_pairs_hook=unique
        )
        digest = hashlib.sha256(raw).hexdigest()
        if (
            not isinstance(meta, dict)
            or set(meta)
            != {
                "approved_for_review",
                "cohort_sha256",
                "history_sha256",
                "prior_sha256",
                "cutoff",
            }
            or meta["approved_for_review"] is not True
        ):
            return "blocked: approval required"
        prior = meta["prior_sha256"]
        if (
            meta["cutoff"] != cutoff.isoformat()
            or cutoff >= today
            or meta["cohort_sha256"] != digest
            or meta["history_sha256"] != hashlib.sha256(previous).hexdigest()
            or not isinstance(prior, list)
            or not prior
            or any(
                not isinstance(s, str) or not re.fullmatch("[a-f0-9]{64}", s)
                for s in prior
            )
            or digest in prior
        ):
            return "blocked: unverified or repeated cohort"
        ids = previous.decode("ascii").splitlines()
        seen = set(ids)
        if not seen or len(ids) != len(seen) or any(not x.isalnum() for x in ids):
            return "blocked: invalid history"
        reader = csv.reader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True)
        if next(reader, None) != [
            "id",
            "feature_date",
            "prediction_date",
            "label_date",
            "churn",
            *fields,
        ]:
            return "blocked: unexpected schema"
        counts = [0, 0]
        for key, feature, prediction, label, outcome, *values in reader:
            if len(values) != len(fields) or any(
                not re.fullmatch(r"0|[1-9][0-9]{0,4}", v) for v in values
            ):
                return "blocked: invalid predictor format"
            if with_features:
                Customer.model_validate(
                    dict(zip(fields, map(int, values), strict=True))
                )
            if (
                not key.isascii()
                or not key.isalnum()
                or key in seen
                or outcome not in ("0", "1")
            ):
                return "blocked: invalid record"
            seen.add(key)
            f, p, l = map(date.fromisoformat, (feature, prediction, label))
            year, month = divmod(p.month + 2, 12)
            last_day = calendar.monthrange(p.year + year, month + 1)[1]
            maturity = date(p.year + year, month + 1, min(p.day, last_day))
            if (f.isoformat(), p.isoformat(), l.isoformat()) != (
                feature,
                prediction,
                label,
            ) or not (f <= p and cutoff < p and maturity <= l <= today):
                return "blocked: invalid chronology"
            if with_features and maturity != l:
                return "blocked: incompatible horizon"
            counts[int(outcome)] += 1
        if sum(counts) < minimum_total or min(counts) < minimum_per_class:
            return "blocked: insufficient evidence"
        return "review required: eligible for cohort audit"
    except (ValueError, OSError, csv.Error, OverflowError, RecursionError):
        return "blocked: malformed or unavailable evidence"
