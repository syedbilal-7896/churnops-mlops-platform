# Sandbox promotion drill

After generating both JSON bundles and their trusted validation report, run
`python -m churnops.promotion`. Every run creates a separate local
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
