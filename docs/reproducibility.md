# Verification sequence

Use the README setup. Check reports/quality.json for source and split hashes and reports/demo.json for the artifact hash. The group assignments are label blind. Compare numeric outputs with tolerance across CPUs. Fit times will differ. The evaluation CLI checks the digest and applies the same scorer as the API on validation. Unset CHURNOPS_THRESHOLD and CHURNOPS_MODEL for reproduction.

The first of two notebooks consolidates EDA, feature comparisons, interpretation and a scenario. Its Python cells ran sequentially in one process with captured stdout because the kernel socket was unavailable. Run all cells in order after intake from either the root or notebooks directory. The notebook reads committed results. Training is separately executable.

The original seven tests ran before integration. The new suite adds data contracts, API failure paths, all-page navigation, JSON probability parity and digest checks. Coverage measures the churnops package, excluding the dashboard script.

## Frozen evidence

Use a clean Linux x86-64 checkout and Python 3.12. From the root, unset all CHURNOPS overrides, set OMP_NUM_THREADS=1 and OPENBLAS_NUM_THREADS=1, then run the README setup sequence. Check `sha256sum data/raw/churn.csv data/splits.csv artifacts/model.json artifacts/challenger.json` against the pins in reports/holdout.json. Keep the archived report immutable. Only run development experiments in a disposable copy. No retraining is necessary for the demo.

The second notebook describes the challenger review. See [pipeline](pipeline.md) for the optional tools. Use locks/orchestration.txt and locks/drift.txt in separate fresh environments for the exact observed dependency sets. The main Python coverage metric excludes orchestration, dashboard, scripts and infrastructure. Run `make lint` and `make test` from the project root. Run `python scripts/benchmark_api.py` for a controlled synthetic load test. Never use the historical outcomes for further tuning.

After `make data validate`, run `python scripts/evidence.py` to check the closed benchmark without evaluating it. Use `make drill` to [exercise the registry](promotion.md). Newly generated research reports can have different timings or fields. Keep them separate from this archive. Stop on any mismatch and review against a trusted revision. Do not refresh the pins to clear an error.
