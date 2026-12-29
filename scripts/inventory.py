"""Check scan completeness independently of the existing vulnerability gates."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

PYTHON = {"api", "dashboard", "development", "drift", "orchestration"}
BINARIES = {
    "prometheus": {"bin/prometheus", "bin/promtool"},
    "grafana": {
        "usr/share/grafana/bin/grafana",
        (
            "usr/share/grafana/data/plugins-bundled/prometheus/"
            "gpx_grafana-prometheus-datasource_linux_amd64"
        ),
    },
}
IMAGES = {"api", "dashboard", *BINARIES}


def package(name: str, version: str) -> tuple[str, str]:
    return re.sub(r"[-_.]+", "-", name).lower(), version


def locked(path: Path) -> Counter:
    pins = Counter()
    names = set()
    for line in path.read_text().splitlines():
        pin = line.strip()
        if not pin or pin.startswith("#"):
            continue
        match = re.fullmatch(r"([a-zA-Z0-9._-]+)==([a-zA-Z0-9.+!_-]+)", pin)
        if not match:
            raise ValueError(f"Expected exact pin in {path}")
        name, version = package(*match.groups())
        if name in names:
            raise ValueError(f"Duplicate lock entry for {name}")
        names.add(name)
        pins[name, version] += 1
    if not pins:
        raise ValueError("Empty lock")
    return pins


def compare(expected: Counter, actual: Counter, source: str):
    if expected != actual:
        raise ValueError(
            f"{source} differs from lock: missing {list((expected - actual).elements())}, "
            f"unexpected {list((actual - expected).elements())}"
        )


def verify_python(pins, audit):
    seen = Counter()
    for dep in audit["dependencies"]:
        if "skip_reason" in dep or not isinstance(dep.get("vulns"), list):
            raise ValueError("Incomplete Python audit")
        seen[package(dep["name"], dep["version"])] += 1
    compare(pins, seen, "pip-audit")


def verify_image(role, image_id, scan, bom, pins):
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", image_id):
        raise ValueError("Missing or invalid local image ID")
    ids = [
        p["value"]
        for p in bom["metadata"]["component"]["properties"]
        if p["name"] == "aquasecurity:trivy:ImageID"
    ]
    if scan["Metadata"]["ImageID"] != image_id or ids != [image_id]:
        raise ValueError("Scan or SBOM image ID mismatch")
    if bom["bomFormat"] != "CycloneDX" or not bom["components"]:
        raise ValueError("Invalid SBOM")
    results = scan["Results"]
    if not any(r["Class"] == "os-pkgs" for r in results):
        raise ValueError("Missing OS scanner target")
    components = bom["components"]
    if role in BINARIES:
        targets = {r["Target"] for r in results if r["Type"] == "gobinary"}
        names = {c["name"] for c in components}
        if not BINARIES[role] <= targets & names:
            raise ValueError("Missing required Go binary in scan or SBOM")
    else:
        if not any(r["Type"] == "python-pkg" for r in results):
            raise ValueError("Missing Python scanner target")
        actual = Counter(
            package(c["name"], c["version"])
            for c in components
            if c.get("purl", "").startswith("pkg:pypi/")
        )
        compare(pins, actual, "runtime SBOM")


def check(role: str, directory: Path):
    def read(filename):
        return json.loads((directory / filename).read_bytes())

    pins = Counter()
    if role in PYTHON:
        path = (
            Path("requirements-dev.txt")
            if role == "development"
            else Path(f"locks/{role}.txt")
        )
        pins = locked(path)
        verify_python(pins, read("dependencies.json"))
    if role in IMAGES:
        image_id = (directory / "image-id.txt").read_text().strip()
        verify_image(role, image_id, read("image.json"), read("sbom.json"), pins)
    print(
        f"{role} inventory complete ({len(pins)} Python pins, image={role in IMAGES})"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=sorted(PYTHON | IMAGES))
    parser.add_argument("--directory", type=Path, default=Path("."))
    args = parser.parse_args()
    check(args.role, args.directory)
