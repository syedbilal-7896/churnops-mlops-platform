# Verification sequence

Use the README setup. Check reports/quality.json for source and split hashes and reports/demo.json for the artifact hash. The group assignments are label blind. Compare numeric outputs with tolerance across CPUs. Fit times will differ. The evaluation CLI checks the digest and applies the same scorer as the API on validation. Unset CHURNOPS_THRESHOLD and CHURNOPS_MODEL for reproduction.

The single notebook consolidates EDA, feature comparisons, interpretation and a scenario. Its Python cells ran sequentially in one process with captured stdout because the kernel socket was unavailable. Run all cells in order after intake from either the root or notebooks directory. The notebook reads committed results. Training is separately executable.

The original seven tests ran before integration. The new suite adds data contracts, API failure paths, all-page navigation, JSON probability parity and digest checks. Coverage measures the churnops package, excluding the dashboard script.
