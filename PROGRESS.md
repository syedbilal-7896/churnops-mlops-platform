# Release checkpoint

## 2027-01-02 · Day 6 · Public lab verification

Verified the redesigned browser scoring lab from commit 12df680. Scenario pinning, percentage-point comparison, signed log-odds contributions, invalid-input handling, desktop/mobile Chromium flows and 1,003 seeded parity cases passed. The Browser Lab workflow and both CI workflows passed. The Pages artifact was retrieved and all five HTTPS assets matched the reviewed build. A disposable Git repository exercised a failed delivery followed by rollback and a successful delivery.

The full platform Assurance workflow remains intentionally failed for the development LightGBM/Pillow advisories, the dashboard Pillow advisory and Grafana findings. The static lab is isolated from those environments. PR #5 remains open, Issue #6 remains a release blocker, and the historical holdout stays sealed.

## 2027-01-01 · Public scoring lab

Verified [Pages](https://syedbilal-7896.github.io/churnops-mlops-platform/) at a834600. Added scenario pinning, signed contribution explanations and [operator-triggered delivery with a rollback drill](docs/browser-lab.md). Full-platform Assurance and independent cohort requirements remain open.

PR #5 is blocked by issue #6. The historical test was consumed under protocol 3. Never rerun it. See docs/final-evaluation.md. Resolve dependency and OS advisories, verify clean assurance and CI, then review the PR. No public deployment or release until all gates pass. Future research requires fresh data.

The 9343bbd checkpoint added 64 passing tests in total, the prospective evidence gate and UI captures. See [release review](docs/release-readiness.md) for acceptance criteria. Check current Assurance artifacts against [the inventory](reports/security-9343bbd.csv) and recheck supported upstream builds. Do not use the archived cohort for new model decisions.

At 689da0d the [push CI](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52276338829) passed the protected API rehearsal, Grafana database health and Prometheus scrape. [Assurance](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52276338517) blocked deployment. See [post-upgrade findings](reports/security-689da0d.csv). Review upstream Go builds as well as the Python packages before the next candidate.

## Recovery and prospective intake

91 local tests passed at 96.13% package statement coverage. Prometheus passed [Assurance](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52358286603) at 0efc75e. Check the latest PR workflow evidence for Grafana and the end-to-end recovery drill. Keep the API deployment switch disabled. Next steps are signed plugin and Python dependency fixes, clean inventories, independent review and a supervised free-host rehearsal.

Frozen input verification and isolated registry journaling are now part of CI. Monitoring probes require a new scrape after restarting each collector or dashboard. See [cohort design](docs/external-validation.md) before requesting independent outcomes. Keep #4 and #6 open pending independent evidence, security fixes and review.

## 2026-12-29 · Day 2

The [inventory check](scripts/inventory.py) and 26 regression tests now cover lock reconciliation, image identity and missing scanner targets. Local Ruff and 137 tests passed with 96.13% package statement coverage. Coverage measures src/churnops and excludes standalone scripts. [PR #5](https://github.com/syedbilal-7896/churnops-mlops-platform/pull/5) tracks CI evidence. Keep #6 open until patched dependencies and all scanner gates pass. No independent cohort or operational approval yet.

## Protected rollout preflight

The loaded artifact now identifies itself by SHA-256. Both rollout directions and the protected smoke test require the reviewed linear artifact. Local checks passed with 140 tests, 96.14% package coverage, Ruff and mypy. Starlette TestClient uses the new development-only adapter. The deployment switch remains off pending #6 and independent review.

## 2026-12-30 · Day 3

[Readiness monitoring](docs/observability.md) now distinguishes a missing target, failed scrape and unavailable model even before predictions arrive. Local checks passed with 144 tests, 96.15% package statement coverage, Ruff, mypy and promtool. See PR #5 for container recovery and the current Assurance run. Deployment remains blocked under #6. A watchdog independent of the monitored stack and a tested notification receiver are still needed for hosted operations.

The [first Day 3 scan](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52676456202) identified new OpenTelemetry findings. The follow-up source build targets v1.48.0 for the Prometheus trace exporters. Check [PR #5](https://github.com/syedbilal-7896/churnops-mlops-platform/pull/5) for the resulting SBOM and gate decisions. Grafana and its signed plugin need separate upstream fixes.

## 2026-12-31 · Day 4

The [host watchdog](docs/observability.md#checking-the-monitors-from-the-host) checks API and monitoring health independently. Local verification passed with 161 tests, 96.15% coverage of 571 package statements, Ruff, mypy, promtool and eight frozen file checks. The coverage figure excludes scripts. See [PR #5](https://github.com/syedbilal-7896/churnops-mlops-platform/pull/5) for the three outage exercises and Assurance. Keep release and deployment blocked. Next verify notification delivery and recovery with a local receiver before considering any external routing. Independent cohort evidence and review remain open under #4.

## 2027-01-01 · Day 5

Added a [local notification drill](docs/alerting.md), stricter rollout verification and a private prospective study reservation command. Local checks passed with 182 tests, 96.15% package coverage, Ruff and mypy. Scripts are outside the coverage figure. The [open requirements](reports/acceptance.csv) separate local exercises from hosted evidence. See [PR #5](https://github.com/syedbilal-7896/churnops-mlops-platform/pull/5) for the commit-specific CI and inventory results. No model or serving change. Keep #4 and #6 open.

### Day 5 follow-up · Recovery, access and prospective intake

210 tests passed locally with 96.15% statement coverage of src/churnops. Ruff and mypy passed. The [restore exercise](docs/incident-response.md) launched the protected scorer with only the 15 API pins. The [receiver](docs/alerting.md) retained receipts across a process restart. Keyboard navigation covered all twelve sections. The [study precheck](docs/external-validation.md) now binds both enrollment minima to an independently pinned receipt. External sign-off remains outstanding. Check [PR #5](https://github.com/syedbilal-7896/churnops-mlops-platform/pull/5) for fresh scans and container checks. Neither release nor deployment is approved.

### Day 5 · Separate the educational demo

[Architecture decision](docs/decisions/002-portfolio.md) and [browser lab](docs/browser-lab.md). Verified browser and Python agreement on 1,003 synthetic profiles. The full dashboard remains local. The educational demo needs no independent customer outcomes to show arithmetic. [External validation](docs/external-validation.md) remains mandatory for prospective claims and operational promotion. Keep #6 and all release checks intact. Next decide the exact scope of any Pages approval before activating hosting.
