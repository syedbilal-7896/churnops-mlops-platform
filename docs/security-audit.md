# Security decision · public release blocked

See the [inventory by component](dependency-matrix.md) and [1 January release decisions](security-remediation.md) for the rechecked 5915a27 baseline. Earlier results below are historical.

Scope covers five Python environments and four final images. A failing inventory or an incomplete scan blocks approval. Run IDs link to exact inventories including the machine-readable evidence. Count Trivy entries by affected package or binary. A repeated CVE can occur in several binaries. Count pip-audit separately. Do not sum the tools.

| Component | Initial inventory | Evidence at 9343bbd | Action |
|---|---|---|---|
| FastAPI | No findings | 0 pip, 0 image | Keep isolated on Alpine |
| Dashboard | 53 high Debian entries across 16 IDs, 84 medium, 68 low, 29 unknown | 0 OS findings, one medium Pillow finding also present in pip | Alpine removed affected OS packages. Keep blocked |
| Development | 2 pip | 2 pip | Preserve study and audit lock |
| DVC and Prefect | Previously outside CI inventory | 0 pip | Retain isolated lock |
| Evidently | Previously outside CI inventory | 0 pip | Keep pandas 2.3.3 here |
| Grafana | 12.1.1 had 16 critical and 212 high | 13.4.1 had 0 critical, 98 high across 12 IDs, 58 medium and 13 low | Apply Alpine updates in derivative and rescan. Embedded Go dependencies need upstream rebuilds |
| Prometheus | 3.5.0 had 5 critical and 120 high | 3.17.0 had 0 critical, 12 high across five IDs and 4 medium | Require updated official binaries |

[Original three inventories](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52242448692) · [Expanded baseline](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52244699678) · [Upgraded monitoring](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52275636732) · [All entries at 9343bbd](../reports/security-9343bbd.csv). Blank fixed versions mean the scanner supplied none. The CSV is a point-in-time inventory. Use the latest Assurance artifacts for subsequent changes.

## Remaining dependency decisions

- [LightGBM 4.7.0](https://pypi.org/project/lightgbm/) has a [high severity model-loading advisory](https://osv.dev/vulnerability/GHSA-fhjh-xqqj-cjf5), CVE-2026-92786. Verify expected digests from reviewed source before parsing. Never accept external model uploads. Neither serving image includes this library. The development environment remains affected. No patched PyPI release was identified during review. Treat a rebuilt model as a separate candidate.
- [Pillow 13.0.0](https://pypi.org/project/pillow/) has a [moderate ImageMath advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9), CVE-2026-137940. Streamlit 1.69 requires Pillow from 9.2 up to but excluding 14. Matplotlib requires at least 9 and also supports CatBoost diagnostics. Plotly, Altair, ContourPy and Optuna declare it for optional extras. CSV-only intake reduces exposure. No patched distribution was identified. Replacing the UI would still leave the research environment affected and cost functional parity. Recheck both advisories before the next lock update.
- [Prometheus](https://prometheus.io/download/) includes Go 1.27.4 and x/net 0.63.0. Look for toolchain 1.27.5 or newer and x/net 0.64.0 or newer, then rescan every binary. [Grafana](https://grafana.com/grafana/download) also bundles Go modules including Tempo. A package-manager upgrade cannot relink those binaries. Require vendor-supported updates and inspect the actual resulting SBOM.
- Alpine supports the locked numerical wheels on Linux x86-64. Watchdog requires a source build. The old Debian runtime had no fixed versions listed for its high entries. A distroless switch would require separate verification of native libraries, stream handling and health probes. The selected images at 9343bbd reported Docker sizes of 28,425,622 bytes for API and 189,773,907 for UI. Sizes are runner reports, not memory limits.

## Operational controls

Compose binds loopback. The app containers drop capabilities, limit processes and memory, and use bounded temporary storage. The protected API checks a trusted digest, disables schema routes and requires a strong key. A shared quota cannot provide tenant isolation. Use a gateway with identity, TLS, connection limits and private metrics before exposure. Keep secrets outside Git. Never upload a real cohort to CI.

Workflow tokens are read-only. Review action SHAs, base digests and scanner releases at each dependency refresh. Rebuild with fresh OS packages, check both Python and OS results and retain the CycloneDX files. Package pins alone do not make builds byte-identical. Require review of build inputs, wheel provenance and image digests before distribution. Never bypass a finding via an ignore file or by hiding metadata. No formal penetration test or external certification has occurred.

## Post-rebuild verification · 689da0d

[Assurance](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52276338517) and [package-level inventory](../reports/security-689da0d.csv) supersede the earlier monitoring counts. The Grafana derivative upgraded BusyBox, its shell and SSL client, libcrypto and libssl via Alpine. Grafana now has **85 high entries across seven IDs and 41 medium**. All remaining high entries are in Go standard libraries, x/net or Tempo. Prometheus still has **12 high entries across five IDs and four medium**. The four images have zero critical entries. Neither monitoring image passed the gate.

FastAPI, drift and orchestration passed their configured inventories. Dashboard retains one medium Pillow entry and the corresponding pip advisory. Both development advisories persist. The CI artifact for each image contains a CycloneDX inventory. Use the pinned upstream image plus the actual scanned derivative when comparing revisions. A Dockerfile alone cannot prove the OS patch level.

## Follow-up investigation · 28 December 2026

Inspected all seven [pre-change inventories](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52277083082). LightGBM 4.7.0 and Pillow 13.0.0 remained the latest PyPI versions checked. No compatible released fix appeared. Keep all dependency failures visible. The Makefile and CI explicitly disable MLflow telemetry. For direct Python invocation also export MLFLOW_DISABLE_TELEMETRY=true and DO_NOT_TRACK=1 before imports.

Prometheus 3.17.0 and Grafana 13.4.1 were the latest upstream releases reviewed. A standalone Tempo upgrade does not replace Grafana's embedded Go code. The public Alpine 3.25 community packages evaluated were older. The alternative Chainguard products require account access. No commercial registry, account or plan was activated.

The [Prometheus derivative](../monitoring/Dockerfile.prometheus) uses upstream commit 09044a3c117f4690a75518ae0ef591a9c7181939 with SHA-256 checked source, digest-pinned build environments, [Go 1.27.5](https://go.dev/doc/devel/release), x/net 0.64.0 and its x/crypto 0.60.0 dependency. Module checksums and the upstream UI locks remain in force. Both tools retain build metadata. This is a locally maintained derivative, not an upstream security release. Re-evaluate against the next official image. A successful compilation alone does not clear the image gate. Retain the scanner output and SBOM for the exact resulting image.

[Assurance 52358286603](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52358286603) found zero Prometheus entries after rebuilding both binaries (465 SBOM components). Its Grafana report attributed all 85 high entries to 14 bundled plugin backends. The metrics-only [Grafana build](../monitoring/Dockerfile.grafana) now uninstalls 13 unused data sources, including Tempo, from the runtime filesystem. These files remain in upstream image layers. This configuration cannot serve traces or those other data sources. Automatic plugin installation and update checks are off. Review new signed bundles on every image update, then repeat the full image scan and query test.

The [Prometheus plugin catalog](https://grafana.com/api/plugins/prometheus/versions) listed 13.3.2 at review. Retain the intact bundled plugin and signature checks. Its six high entries in the previous image remain blockers pending new scan evidence. Recompiling an unsigned substitute or removing the required integration is unacceptable.

## Runtime inventory after plugin removal

[Assurance 52360254583](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52360254583) produced four SBOMs. No critical entries remained. Grafana fell to six high and three medium entries in the required plugin. Dashboard retained a medium Pillow entry. API and Prometheus had no reported image findings. Python inventories failed for dashboard and development. See [issue 6](https://github.com/syedbilal-7896/churnops-mlops-platform/issues/6) for advisory IDs and fix targets.

The next registry check still returned LightGBM 4.7.0, Pillow 13.0.0, Grafana 13.4.1, signed catalog plugin 13.3.2 and Prometheus 3.17.0. No supported upgrade was identified. Removing Streamlit alone would leave Pillow in the research environment through Matplotlib. No framework migration or signature exception is justified by these results. Keep rechecking upstream. A future release must repeat inventories against its own revision.

## Day 2 · Verify what was scanned

A successful scanner process alone cannot prove that all intended packages were audited. [Assurance](../.github/workflows/assurance.yml) retains the dependency and high/critical gates and adds a separate [inventory check](../scripts/inventory.py) that runs even when a scanner reports findings.

- Five Python roles require exact pins. Compare normalized distribution names and exact versions, including multiplicity. Reject skips, missing results, extras, duplicates and malformed pins. Follow [PyPA name normalization](https://packaging.python.org/en/latest/specifications/name-normalization/) and use [pip-audit strict collection](https://github.com/pypa/pip-audit).
- Four image roles capture Docker’s ordered root filesystem layer IDs, export [the image archive](https://docs.docker.com/reference/cli/docker/image/save/) and [compute the configuration digest](../scripts/image_identity.py) from that archive. Require one Linux amd64 runtime with a matching configuration filename and the same layer order. Both Trivy JSON and CycloneDX metadata must match that ID. Require OS results and the expected application scanner targets. API and dashboard PyPI components must match their runtime locks. Prometheus, promtool, Grafana and the required Linux amd64 Prometheus plugin must appear in their respective Go scans and component lists.
- The image ID is a local configuration digest. It does not authenticate the publisher, establish a registry manifest digest or prove the absence of unrecognized components. Review the target paths and scanner schema when changing platforms or tools.

To reproduce, check out the audited revision, unpack each role's Assurance artifact into its own directory and run e.g. `python scripts/inventory.py api --directory /tmp/churnops-audit/api`. Never mix runs. A mismatch requires inspection and a fresh scan. Do not reconstruct missing IDs as release evidence.

The [prior run](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52364146734) covered 15 API, 43 dashboard, 121 development, 80 drift and 171 orchestration pins. For local parser testing only, its image report supplied a fixture ID to compare the paired SBOM. It lacked independent Docker ID capture. See PR #5 for the first live comparison.

## 30 December 2026 · OTLP exporters

[Assurance 52676456202](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52676456202) identified seven medium entries in Prometheus and 23 additional medium entries in Grafana across CVE-2026-162186, CVE-2026-162188 and CVE-2026-162195. These counts include multiple modules per advisory. Alpine packages were clear. The earlier clean Prometheus result describes only that earlier scan.

The second Prometheus derivative pins the [OpenTelemetry trace exporter release](https://github.com/open-telemetry/opentelemetry-go/releases/tag/v1.48.0) at v1.48.0 for the shared, gRPC and HTTP modules. Require module verification, compiled version checks, a fresh SBOM, a full vulnerability scan and the functional recovery run. See PR #5 for results. Revisit all three pins and the build assertions together at the next upgrade.

Grafana needs a compatible server build with updated trace and metric exporters (scanner fix target 1.48.0) and log exporters (0.24.0), plus an updated signed Prometheus data source plugin. The separate Prometheus server build cannot patch these. Preserve signature checks and keep issue #6 open.
