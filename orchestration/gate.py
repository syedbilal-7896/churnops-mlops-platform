"""Evaluate eligibility for human review without mutating production state."""

import csv
from datetime import date
from pathlib import Path


def review(cohort: Path, history: Path, cutoff: date, today: date) -> str:
    """Require a reviewed history of pseudonymous IDs and matured binary outcomes."""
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
