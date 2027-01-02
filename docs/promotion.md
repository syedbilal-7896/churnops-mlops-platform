# Sandbox promotion drill

From an unchanged checkout after make data validate, run
`make drill`. Every run creates a separate local
mlruns/drill-* directory with its own SQLite registry and copied bundles.
The drill checks the pinned dataset and both artifact hashes. It requires
scoring parity, higher validation average precision and no Brier increase.
A passing challenger temporarily receives the sandbox champion alias.
The drill restores and verifies the baseline even on alias verification
failure. Failure to restore raises an error. Discard that isolated sandbox.

This exercises registry transitions only. A report checksum cannot prove
report authenticity. Independently verify report provenance, feature
availability, latency and calibration, freeze selection and obtain review
before any serving change. No test data or live aliases are accessed.

## Review journal

The supported entry point runs [evidence.py](../scripts/evidence.py) before and after registration. It checks eight byte-level digests in the [frozen manifest](../reports/frozen-manifest.json), including the original validation report. A changed report paired with a changed model must still fail. Use a trusted checkout with exclusive write access. A malicious change to both the script and the manifest is outside this check. Independent review of the revision is required.

Each invocation that passes preflight opens a new local JSONL journal in `mlruns/reviews/`. The first entry records Python, development lock digest, pins and sandbox scope. The final entry records verified transitions or an exception class. A missing terminal entry means interrupted or unknown state. Inspect the isolated database before discarding a failed sandbox. Preflight rejection creates no registry. The journal is locally mutable and carries no operational approval.

For a release, retain reviewed build provenance outside the working tree. An independently managed signing identity and verified owner policy would be needed before treating a signature as authorization. No such identity is configured. Never sign on a reviewer's behalf.
