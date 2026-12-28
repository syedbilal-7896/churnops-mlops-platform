from datetime import date

import pytest

from orchestration.gate import review


@pytest.mark.parametrize(
    "change,expected",
    [
        ("", "review required"),
        ("existing", "blocked"),
        ("duplicate", "blocked"),
        ("future", "blocked"),
        ("small", "blocked"),
        ("constant", "blocked"),
    ],
)
def test_review(tmp_path, change, expected):
    history = tmp_path / "history"
    history.write_text("prior")
    cohort = tmp_path / "cohort"
    rows = [f"{i},2026-02-01,{i % 2}" for i in range(200)]
    if change == "duplicate":
        rows[1] = rows[0]
    if change == "existing":
        history.write_text("0")
    if change == "future":
        rows[0] = "0,2027-01-02,0"
    if change == "small":
        rows.pop()
    if change == "constant":
        rows = [r[:-1] + "1" for r in rows]
    cohort.write_text("id,label_date,churn\n" + "\n".join(rows))
    assert review(cohort, history, date(2026, 1, 1), date(2026, 3, 1)).startswith(
        expected
    )


@pytest.mark.parametrize(
    "case",
    [
        "eligible",
        "early",
        "late_feature",
        "future",
        "duplicate",
        "history",
        "replay",
        "changed",
        "changed_history",
        "no_permission",
        "bad_permission",
        "missing",
        "malformed",
        "small",
        "constant",
        "old",
        "missing_prior",
    ],
)
def test_prospective(tmp_path, case):
    import hashlib
    import json

    from orchestration.gate import prospective

    history = tmp_path / "history"
    history.write_text("0" if case == "history" else "past")
    cohort = tmp_path / "cohort"
    rows = [f"{i},2024-10-30,2024-11-30,2025-02-28,{i % 2}" for i in range(200)]
    if case == "early":
        rows[0] = rows[0].replace("02-28", "02-27")
    if case == "late_feature":
        rows[0] = rows[0].replace("10-30", "12-01")
    if case == "old":
        rows[0] = "0,2024-09-29,2024-10-01,2025-02-28,0"
    if case == "future":
        rows[0] = rows[0].replace("02-28", "03-02")
    if case == "duplicate":
        rows[0] = rows[1]
    if case == "malformed":
        rows[0] = "invalid"
    if case == "small":
        rows.pop()
    if case == "constant":
        rows = [r[:-1] + "1" for r in rows]
    cohort.write_text(
        "id,feature_date,prediction_date,label_date,churn\n" + "\n".join(rows)
    )
    digest = hashlib.sha256(cohort.read_bytes()).hexdigest()
    manifest = tmp_path / "manifest"
    meta = {
        "approved_for_review": case != "no_permission",
        "cutoff": "2024-10-01",
        "history_sha256": hashlib.sha256(history.read_bytes()).hexdigest(),
        "cohort_sha256": digest,
        "prior_sha256": [digest] if case == "replay" else ["a" * 64],
    }
    if case == "bad_permission":
        meta["approved_for_review"] = "true"
    if case == "missing_prior":
        meta["prior_sha256"] = []
    if case != "missing":
        manifest.write_text(json.dumps(meta))
    if case == "changed":
        cohort.write_text(cohort.read_text() + "\n")
    if case == "changed_history":
        history.write_text("other")
    result = prospective(cohort, history, date(2024, 10, 1), date(2025, 3, 1), manifest)
    assert result.startswith("review required" if case == "eligible" else "blocked")
