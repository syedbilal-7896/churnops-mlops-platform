# Independent test scope audit

Review of [605146f](https://github.com/syedbilal-7896/churnops-mlops-platform/commit/605146f8e3ba4a542a8ac044af48a74a1409e3bb) on Linux with Python 3.12.16 and Coverage.py 7.18.1. The separate local run passed 210 tests across 23 test modules. This code review and measurement are AI-assisted. Human release approval remains outstanding.

## Statement execution by component

| Scope | Statements | Executed | Missed | Coverage |
|---|---:|---:|---:|---:|
| Core package | 571 | 549 | 22 | 96.15% |
| API subset of core | 169 | 164 | 5 | 97.04% |
| Dashboard | 213 | 193 | 20 | 90.61% |
| Operational scripts | 797 | 498 | 299 | 62.48% |
| Orchestration | 176 | 142 | 34 | 80.68% |
| Monitoring Python | 23 | 0 | 23 | 0.00% |
| Combined, counting API once | 1780 | 1382 | 398 | 77.64% |

The table counts files tracked at the linked revision. During collection a separate workstream added scripts/lab.py (33 unexecuted statements). Including this in-progress file, the raw script total was 498/830 (60.00%) and the combined result was 1,382/1,813 (76.23%).

The 95% CI threshold applies only to the core package. The other measurements expose blind spots outside that gate. These are statement counts, with no branch or mutation testing. This process does not trace child interpreters, disposable containers or separately installed drift tools. Workflow YAML, Grafana panels, alert rules, notebooks and research programs are outside the denominator.

## Reproduce

Use the repository root, the development lock and a validated snapshot from `make data validate`. The archive guard reads the existing report and checks that the preflight refuses an overwrite. No historical evaluation is performed. The training regression works in temporary storage with test observations excluded.

```sh
export MLFLOW_DISABLE_TELEMETRY=true DO_NOT_TRACK=1 STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export COVERAGE_FILE="$(mktemp -d)/.coverage-independent"
python -m coverage run --source=src/churnops,dashboard,scripts,orchestration,monitoring -m pytest -q -W error::starlette.exceptions.StarletteDeprecationWarning tests
python -m coverage report --precision=2 -m
```

## Priority gaps
1. **Release safety.** Require separate CI evidence for live HTTP probes, controlled rollback and SQLite receipt replay. The run covers 8 of 38 smoke-test statements, and the spawned receiver operates outside the tracer. No provider authentication or public rollback can be inferred from these tests.
2. **API.** Add focused cases for malformed Content-Length, invalid mode and out-of-range request quota. Use a controlled monotonic clock to verify quota recovery after 60 seconds.
3. **Dashboard.** Streamlit AppTest exercises navigation and synthetic input changes. CSV parser tests cannot establish that the upload widget reports errors or that the downloaded predictions match the submitted rows. Exercise valid and malformed files in a browser.
4. **Orchestration and drift.** The review entry point and drift program each have zero traced statements. Verify these in their isolated environments with synthetic eligibility data and the controlled training-only drift experiment. Treat previous reports separately from current execution.
5. **Performance.** The loopback benchmark has 87 unexecuted statements. Keep performance measurements separate from coverage instrumentation to avoid timing distortion. Test percentile and error accounting with deterministic fixtures.
