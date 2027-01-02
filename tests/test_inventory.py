from collections import Counter

import pytest

from scripts.inventory import BINARIES, locked, verify_image, verify_python

IMAGE = "sha256:" + "1" * 64
PINS = Counter({("test-pkg", "1.0"): 1})
DEP = {"name": "Test_pkg", "version": "1.0", "vulns": []}


@pytest.mark.parametrize("bad", ["# empty", "test>=1", "a==1\nA==2", "bad==*"])
def test_lock_fails_closed(tmp_path, bad):
    path = tmp_path / "fixture.txt"
    path.write_text(bad)
    with pytest.raises(ValueError):
        locked(path)


def test_audited_even_with_findings(tmp_path):
    path = tmp_path / "fixture.txt"
    path.write_text("# example\ntest.pkg==1.0\n")
    pins = locked(path)
    assert pins == PINS
    # Evidence completeness is independent of the vulnerability decision.
    verify_python(pins, {"dependencies": [DEP | {"vulns": [{"id": "example"}]}]})


@pytest.mark.parametrize(
    "rows",
    [
        [],
        [DEP, DEP],
        [DEP | {"skip_reason": "unavailable"}],
        [DEP | {"version": "2"}],
        [DEP | {"vulns": None}],
    ],
)
def test_incomplete_audits(rows):
    with pytest.raises(ValueError):
        verify_python(PINS, {"dependencies": rows})


def reports():
    scan = {
        "Metadata": {"ImageID": IMAGE},
        "Results": [
            {"Class": "os-pkgs", "Type": "alpine"},
            {"Class": "lang-pkgs", "Type": "python-pkg"},
        ],
    }
    props = [{"name": "aquasecurity:trivy:ImageID", "value": IMAGE}]
    bom = {
        "bomFormat": "CycloneDX",
        "metadata": {"component": {"properties": props}},
        "components": [
            {"name": "test_pkg", "version": "1.0", "purl": "pkg:pypi/test-pkg@1.0"}
        ],
    }
    return scan, bom


@pytest.mark.parametrize(
    "change", ["os", "python", "extra", "wrong-id", "sbom-id", "scan-id", "empty"]
)
def test_runtime_inventory(change):
    scan, bom = reports()
    verify_image("api", IMAGE, scan, bom, PINS)
    identity = IMAGE
    if change == "os":
        scan["Results"].pop(0)
    if change == "python":
        scan["Results"].pop()
    if change == "extra":
        bom["components"].append(
            {"name": "extra", "version": "1", "purl": "pkg:pypi/extra@1"}
        )
    if change == "wrong-id":
        identity = "sha256:" + "2" * 64
    if change == "sbom-id":
        bom["metadata"]["component"]["properties"].clear()
    if change == "scan-id":
        scan["Metadata"]["ImageID"] = "sha256:" + "3" * 64
    if change == "empty":
        bom["components"].clear()
    with pytest.raises(ValueError):
        verify_image("api", identity, scan, bom, PINS)


@pytest.mark.parametrize("role", ["prometheus", "grafana"])
def test_required_binary_in_both_reports(role):
    scan, bom = reports()
    for target in BINARIES[role]:
        scan["Results"].append(
            {"Class": "lang-pkgs", "Type": "gobinary", "Target": target}
        )
        bom["components"].append({"name": target})
    verify_image(role, IMAGE, scan, bom, Counter())
    component = bom["components"].pop()
    with pytest.raises(ValueError):
        verify_image(role, IMAGE, scan, bom, Counter())
    bom["components"].append(component)
    scan["Results"].pop()
    with pytest.raises(ValueError):
        verify_image(role, IMAGE, scan, bom, Counter())
