"""Local Prefect entry point for scheduled or drift-triggered review."""

from datetime import date
from pathlib import Path

from prefect import flow, task

from orchestration.gate import review


@flow(name="ChurnOps cohort review", persist_result=False)
def assess(cohort: str, history: str, cutoff: date) -> str:
    return task(review, persist_result=False)(
        Path(cohort), Path(history), cutoff, date.today()
    )


if __name__ == "__main__":
    import sys

    print(assess(sys.argv[1], sys.argv[2], date.fromisoformat(sys.argv[3])))
