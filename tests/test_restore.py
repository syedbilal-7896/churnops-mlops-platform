from pathlib import Path

import pytest

from scripts.restore import fingerprints, restore, snapshot, write_new


@pytest.fixture
def vault(tmp_path):
    data = snapshot(Path.cwd())
    backup = tmp_path / "backup"
    write_new(backup, data)
    return backup, tmp_path / "restored", fingerprints(data)


def test_allowlist_and_no_overwrite(vault):
    backup, target, trusted = vault
    (backup / ".env").write_text("synthetic")
    restore(*vault)
    assert not (target / ".env").exists()
    assert fingerprints(snapshot(target)) == trusted
    with pytest.raises(FileExistsError):
        restore(*vault)


@pytest.mark.parametrize("fault", ["model", "code", "missing", "linked"])
def test_invalid_backup_never_published(vault, fault):
    backup, target, _ = vault
    code = backup / "src/churnops/api.py"
    if fault == "model":
        (backup / "artifacts/model.json").write_bytes(b"{}")
    elif fault == "code":
        code.write_bytes(b"wrong")
    elif fault == "missing":
        code.unlink()
    else:
        code.rename(backup / "copy")
        code.symlink_to(backup / "copy")
    with pytest.raises(ValueError):
        restore(*vault)
    assert not target.exists()
