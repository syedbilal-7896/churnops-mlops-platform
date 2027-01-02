# Release security decisions · 1 January 2027

**Keep [issue #6](https://github.com/syedbilal-7896/churnops-mlops-platform/issues/6) open.** The [dependency matrix](dependency-matrix.md) maps each finding to its affected runtime. The [earlier scans](security-audit.md) record how the team reduced image exposure. The dashboard moved from 53 high Debian entries to zero high entries. Grafana went from 16 critical and 212 high to zero critical and six high. Prometheus went from five critical and 120 high to no reported findings. These comparisons span different builds and scanner dates.

## What can be upgraded

- [LightGBM](https://pypi.org/pypi/lightgbm/json) still reports 4.7.0 with no fixed version for the flagged advisory. Keep external model uploads disabled. The [research loader](../src/churnops/challenger.py) checks the supplied digest before constructing a Booster. A digest from the same untrusted source cannot authorize a file. Compare with the approved archive. Keep linear JSON serving isolated. A new model requires separate review and fresh evaluation data.
- [Pillow](https://pypi.org/pypi/Pillow/json) still reports 13.0.0 with no listed fix. Installed metadata shows Streamlit 1.69.0 requires Pillow >=9.2.0 and <14. Matplotlib 3.11.2 requires >=9. Altair and Optuna documentation extras, Plotly development extras and ContourPy test extras reference Pillow optionally. Dropping these extras leaves both mandatory paths. A replacement frontend would leave research affected and require CSV, explanation, accessibility and rendering parity. Recheck both locks together when a supported fix ships.
- [Grafana](https://github.com/grafana/grafana/releases/latest) returned v13.4.1 and the [data source catalog](https://grafana.com/grafana/plugins/prometheus/) returned 13.3.2. [Go](https://go.dev/dl/), [x/net](https://proxy.golang.org/golang.org/x/net/@latest), [OTel](https://github.com/open-telemetry/opentelemetry-go/releases/latest) and the [log exporter](https://proxy.golang.org/go.opentelemetry.io/otel/exporters/otlp/otlplog/otlploggrpc/@latest) reported 1.27.5, 0.65.0, 1.48.0 and 0.24.0 respectively. The module fixes exist upstream. Installing them on the host leaves the embedded code unchanged. Require a supported Grafana build and [signed plugin](https://grafana.com/docs/grafana/latest/administration/plugin-management/plugin-sign/) incorporating fixes. A smaller base cannot relink the bundled binary. Keep signature enforcement and the authenticated data source check.
- [Prometheus](https://github.com/prometheus/prometheus/releases/latest) returned v3.17.0. The existing standalone build pins Go 1.27.5, x/net 0.64.0 and OTLP trace exporters 1.48.0. Its image passed. Updating its x/net alone cannot repair Grafana's separately compiled plugin.

## Verification after a supported update

1. Record the advisory, upstream release and digest. For Python, resolve all affected locks in isolated Python 3.12 environments. For Grafana, pin the reviewed image digest and confirm the signed plugin version. Never change frozen research evidence.
2. Run `make lint test` with intake prepared and `python scripts/evidence.py`. Require both functional CI runs including dashboard startup and authenticated monitoring recovery.
3. Inspect [Assurance](../.github/workflows/assurance.yml) at that same revision. Download every role, extract each into a new directory named for its role and run the following from the matching checkout, setting AUDIT_ROOT to the parent of those directories.

```sh
set -eu
for role in api dashboard development drift orchestration prometheus grafana
do
  python scripts/inventory.py "$role" --directory "${AUDIT_ROOT:?}/$role"
done
```

4. Inventory reconciliation only checks completeness. Require every pip-audit gate to pass, zero high and critical image findings, and documented review of residual risks. Preserve both scan reports and SBOMs with the release revision.

## Configuration review at 5915a27

CI and Assurance request read access to repository contents. The demo workflow additionally reads Actions results, checks main push conclusions and limits deployment secrets to the rollout step. Check actual repository environment protection rules independently before enabling delivery. The API and dashboard run as UID 10001 with dropped capabilities. Grafana and Prometheus run as 472 and 65534. All four published ports bind to loopback.

A targeted working-tree check of tracked files found no private-key headers, standard GitHub token patterns or AKIA access-key identifiers. This narrow check excludes history, provider settings, unrecognized credentials and logs. It does not certify secret safety.
