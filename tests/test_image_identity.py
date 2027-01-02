import hashlib
import io
import json
import tarfile

import pytest

from scripts.image_identity import config_id

LAYERS = ["sha256:" + "a" * 64, "sha256:" + "b" * 64]


def export(path, *, legacy=False, wrong=False, count=1, arch="amd64"):
    data = json.dumps(
        {"os": "linux", "architecture": arch, "rootfs": {"diff_ids": LAYERS}}
    ).encode()
    digest = hashlib.sha256(data).hexdigest()
    name = digest + ".json" if legacy else "blobs/sha256/" + digest
    if wrong:
        name = "blobs/sha256/" + "c" * 64
    with tarfile.open(path, "w") as tar:
        for filename, raw in [
            (name, data),
            ("manifest.json", json.dumps([{"Config": name}] * count).encode()),
        ]:
            item = tarfile.TarInfo(filename)
            item.size = len(raw)
            tar.addfile(item, io.BytesIO(raw))
    return "sha256:" + digest


@pytest.mark.parametrize("legacy", [True, False])
def test_config_digest(tmp_path, legacy):
    path = tmp_path / "image.tar"
    expected = export(path, legacy=legacy)
    assert config_id(path, LAYERS) == expected


@pytest.mark.parametrize(
    "options,layers",
    [
        ({"wrong": True}, LAYERS),
        ({"count": 2}, LAYERS),
        ({"arch": "arm64"}, LAYERS),
        ({}, []),
        ({}, LAYERS[::-1]),
    ],
)
def test_reject_unverified_export(tmp_path, options, layers):
    path = tmp_path / "image.tar"
    export(path, **options)
    with pytest.raises(ValueError):
        config_id(path, layers)
