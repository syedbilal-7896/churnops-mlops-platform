import json
from pathlib import Path

import pytest

from churnops.challenger import digest
from research.holdout import DEST, PINS, preflight


def test_archive_is_locked():
    result = json.loads(DEST.read_text())
    assert result["pins"] == PINS
    assert result["rows"] == 601
    for path, pin in PINS.items():
        assert digest(Path(path).read_bytes()) == pin
    with pytest.raises(FileExistsError):
        preflight()


def test_runtime_boundaries():
    for role in ("api", "dashboard"):
        deps = Path(f"locks/{role}.txt").read_text().lower()
        assert "lightgbm" not in deps
        assert "mlflow" not in deps
        if role == "api":
            assert "pillow" not in deps and "streamlit" not in deps
