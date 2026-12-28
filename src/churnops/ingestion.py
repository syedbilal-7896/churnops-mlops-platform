"""Download and verify the original UCI 563 CSV without extracting arbitrary files."""

import csv
import hashlib
import io
import json
import tempfile
import urllib.request
import zipfile
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/563/iranian+churn+dataset.zip"
DIGEST = "90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1"
LIMIT = 1_000_000


def ingest(archive: bytes, destination: Path) -> dict:
    if len(archive) > LIMIT:
        raise ValueError("Oversized archive")
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        entry = z.getinfo("Customer Churn.csv")
        if entry.file_size > LIMIT:
            raise ValueError("Oversized CSV")
        raw = z.read(entry)
    digest = hashlib.sha256(raw).hexdigest()
    if digest != DIGEST:
        raise ValueError("CSV checksum changed. Review upstream before updating.")
    reader = csv.reader(io.StringIO(raw.decode("utf-8")))
    columns = next(reader)
    rows = duplicates = 0
    seen = set()
    for row in reader:
        if (
            len(row) != len(columns)
            or any(not field.strip() for field in row)
            or row[-1] not in {"0", "1"}
        ):
            raise ValueError(f"Invalid record at line {reader.line_num}")
        rows += 1
        duplicates += tuple(row) in seen
        seen.add(tuple(row))
    if rows != 3150 or len(columns) != 14 or columns[-1] != "Churn":
        raise ValueError("Unexpected UCI schema")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as f:
        temp = Path(f.name)
        f.write(raw)
    try:
        temp.replace(destination)
    finally:
        temp.unlink(missing_ok=True)
    return {
        "source": URL,
        "sha256": digest,
        "rows": rows,
        "columns": len(columns),
        "duplicate_rows": duplicates,
    }


def main() -> None:
    with urllib.request.urlopen(URL, timeout=30) as response:
        print(
            json.dumps(
                ingest(response.read(LIMIT + 1), Path("data/raw/churn.csv")),
                sort_keys=True,
            )
        )
