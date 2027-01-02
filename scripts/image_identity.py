"""Identify the Linux runtime config in a single docker save export."""

import hashlib
import json
import sys
import tarfile
from pathlib import Path


def config_id(archive: Path, layers: list[str]) -> str:
    if not layers:
        raise ValueError("Missing Docker layer evidence")
    with tarfile.open(archive, "r:") as tar:

        def read(name: str) -> bytes:
            member = tar.getmember(name)
            if not member.isfile() or member.size > 8 * 1024 * 1024:
                raise ValueError("Invalid image metadata member")
            with tar.extractfile(member) as stream:
                return stream.read()

        matches = []
        for item in json.loads(read("manifest.json")):
            name = item["Config"]
            raw = read(name)
            config = json.loads(raw)
            if (config.get("os"), config.get("architecture")) != ("linux", "amd64"):
                continue
            digest = hashlib.sha256(raw).hexdigest()
            if name not in {f"blobs/sha256/{digest}", f"{digest}.json"}:
                raise ValueError("Unexpected image configuration digest")
            if config["rootfs"]["diff_ids"] != layers:
                raise ValueError("Export differs from Docker layer order")
            matches.append("sha256:" + digest)
        if len(matches) != 1:
            raise ValueError("Expected one Linux amd64 image")
        return matches[0]


if __name__ == "__main__":
    print(config_id(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())))
