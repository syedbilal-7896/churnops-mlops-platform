# Dependency matrix · 1 January 2027

Rechecked the seven [Assurance artifacts](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52899016968) from [5915a27](https://github.com/syedbilal-7896/churnops-mlops-platform/commit/5915a27f10ee34c2d27269a66476f282bd354dec). Each was unpacked separately. All five Python inventories matched their exact pins. All four Trivy reports matched their CycloneDX image identities and Docker layer lists. The image columns count package entries. A dash indicates an inapplicable check.

| Role | Input | Pins | pip-audit findings | Critical | High | Medium | Gate |
|---|---|---:|---:|---:|---:|---:|---|
| API | [Runtime](../locks/api.txt) | 15 | 0 | 0 | 0 | 0 | Pass |
| Dashboard | [Runtime](../locks/dashboard.txt) | 43 | 1 | 0 | 0 | 1 | Block |
| Research and development | [Shared lock](../requirements-dev.txt) | 124 | 2 | — | — | — | Block |
| Drift | [Evidently](../locks/drift.txt) | 80 | 0 | — | — | — | Pass |
| Orchestration | [DVC and Prefect](../locks/orchestration.txt) | 171 | 0 | — | — | — | Pass |
| Collector | [Prometheus derivative](../monitoring/Dockerfile.prometheus) | — | — | 0 | 0 | 0 | Pass |
| Visualization | [Grafana derivative](../monitoring/Dockerfile.grafana) | — | — | 0 | 6 | 26 | Block |

Pillow appears in both dashboard scans. Count that exposure once. Research uses the same lock as development. Neither Python service image contains LightGBM. Final-image inventories do not cover every intermediate builder, CI tool or host package.

## Advisory ledger

Fix targets below are the reported versions for the installed release line. Reassess against the current advisory feed before a rebuild. For each OTLP row the three IDs are CVE-2026-162186, CVE-2026-162188 and CVE-2026-162195, except shared trace modules which have only CVE-2026-162188.

| Location and version | Advisory | Severity and entries | Fix target |
|---|---|---|---|
| Development LightGBM 4.7.0 | [CVE-2026-92786](https://osv.dev/vulnerability/GHSA-fhjh-xqqj-cjf5) | High, 1 | None listed |
| Development and dashboard Pillow 13.0.0 | [CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) | Moderate, 1 per lock | None listed |
| Signed plugin Go 1.27.3 | CVE-2026-97044, CVE-2026-97048, CVE-2026-97049, CVE-2026-97050, CVE-2026-97053 | High, 5 | 1.27.5 |
| Signed plugin x/net 0.63.0 | CVE-2026-97044 | High, 1 | 0.64.0 |
| Signed plugin Go 1.27.3 | CVE-2026-97047 and CVE-2026-97054 | Medium, 2 | 1.27.5 and 1.27.4 respectively |
| Signed plugin x/net 0.63.0 | CVE-2026-97047 | Medium, 1 | 0.64.0 |
| Server OTLP log gRPC and HTTP 0.22.0 | OTLP trio | Medium, 6 | 0.24.0 |
| Server OTLP metric gRPC and HTTP 1.46.0 | OTLP trio | Medium, 6 | 1.48.0 |
| Server OTLP trace gRPC and HTTP 1.47.0 | OTLP trio | Medium, 6 | 1.48.0 |
| Plugin OTLP trace gRPC 1.47.0 | OTLP trio | Medium, 3 | 1.48.0 |
| Server and plugin shared OTLP trace 1.47.0 | CVE-2026-162188 | Medium, 2 | 1.48.0 |

All six high entries come from the signed data source. CVE-2026-97044 affects two components, leaving five distinct high IDs. No Tempo entry appeared in this build. See [remediation decisions](security-remediation.md).
