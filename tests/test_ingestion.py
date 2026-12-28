"""Synthetic fixtures. Real data is checked separately."""

import hashlib
import io
import zipfile

import pytest

from churnops import ingestion as app


def pack(raw, name="Customer Churn.csv"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(name, raw)
    return buf.getvalue()


def fixture(monkeypatch, label="1", n=3150):
    raw = (
        ",".join([f"x{i}" for i in range(13)] + ["Churn"])
        + "\n"
        + ("2," * 13 + label + "\n") * n
    ).encode()
    monkeypatch.setattr(app, "DIGEST", hashlib.sha256(raw).hexdigest())
    return pack(raw)


def test_cli(monkeypatch, tmp_path, capsys):
    archive = fixture(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        app.urllib.request, "urlopen", lambda url, timeout: io.BytesIO(archive)
    )
    app.main()
    assert '"duplicate_rows": 3149' in capsys.readouterr().out
    assert (
        hashlib.sha256((tmp_path / "data/raw/churn.csv").read_bytes()).hexdigest()
        == app.DIGEST
    )


@pytest.mark.parametrize("label,n", [("2", 3150), ("", 3150), ("1", 1)])
def test_invalid(monkeypatch, tmp_path, label, n):
    with pytest.raises(ValueError):
        app.ingest(fixture(monkeypatch, label, n), tmp_path / "target")


def test_preserves_previous(tmp_path):
    target = tmp_path / "out"
    target.write_bytes(b"old")
    with pytest.raises(ValueError, match="checksum"):
        app.ingest(pack(b"changed"), target)
    assert target.read_bytes() == b"old"


def test_unexpected_member(tmp_path):
    with pytest.raises(KeyError):
        app.ingest(pack(b"bad", "../unexpected"), tmp_path / "out")


def test_limit(tmp_path):
    with pytest.raises(ValueError, match="Oversized"):
        app.ingest(bytes(app.LIMIT + 1), tmp_path / "out")
