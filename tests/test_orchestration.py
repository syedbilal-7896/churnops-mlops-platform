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
