"""Build only the five browser assets and compare scores to linear-v1."""

import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

from churnops.api import read_model, score
from churnops.schema import Customer
from scripts.smoke import APPROVED_DIGEST, ROW

ASSETS = ("index.html", "style.css", "app.js", "score.js")


def build(out: Path):
    model = read_model(Path("artifacts/model.json"))
    if (
        not model
        or model["artifact_sha256"] != APPROVED_DIGEST
        or model["threshold"] != 0.18
    ):
        raise ValueError("Expected the approved linear artifact and threshold")
    bounds = {
        key: [spec["minimum"], spec["maximum"]]
        for key, spec in Customer.model_json_schema()["properties"].items()
    }
    if list(bounds) != model["features"]:
        raise ValueError("Serving schema mismatch")
    payload = {
        "model": {
            k: model[k]
            for k in ("features", "version", "coef", "threshold", "intercept")
        },
        "bounds": bounds,
    }
    out.mkdir()
    for name in ASSETS:
        src = Path("demo") / name
        if src.is_symlink() or not src.is_file():
            raise ValueError("Unexpected asset")
        (out / name).write_bytes(src.read_bytes())
    (out / "model.js").write_text(
        "window.CHURNOPS=" + json.dumps(payload, allow_nan=False) + ";\n"
    )
    rng = random.Random(42)
    rows = [ROW, *[{k: v[i] for k, v in bounds.items()} for i in (0, 1)]]
    rows.extend({k: rng.randint(*v) for k, v in bounds.items()} for _ in range(1000))
    expected = [score(Customer.model_validate(row).model_dump(), model) for row in rows]
    subprocess.run(
        ["node", "scripts/check-lab.cjs", str(out.resolve())],
        input=json.dumps([rows, expected]),
        text=True,
        check=True,
    )
    print(
        json.dumps(
            {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(out.iterdir())
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]))
