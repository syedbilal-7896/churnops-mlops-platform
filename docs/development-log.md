# Development log

## 2027-01-02 · Day 6 · Public lab verification

Verified the redesigned browser scoring lab from commit 12df680. Scenario pinning, percentage-point comparison, signed log-odds contributions, invalid-input handling, desktop/mobile Chromium flows and 1,003 seeded parity cases passed. The Browser Lab workflow and both CI workflows passed. The Pages artifact was retrieved and all five HTTPS assets matched the reviewed build. A disposable Git repository exercised a failed delivery followed by rollback and a successful delivery.

The full platform Assurance workflow remains intentionally failed for the development LightGBM/Pillow advisories, the dashboard Pillow advisory and Grafana findings. The static lab is isolated from those environments. PR #5 remains open, Issue #6 remains a release blocker, and the historical holdout stays sealed.

## 2027-01-01 · Public scoring lab

Verified [Pages](https://syedbilal-7896.github.io/churnops-mlops-platform/) at a834600. Added scenario pinning, signed contribution explanations and [operator-triggered delivery with a rollback drill](browser-lab.md). Full-platform Assurance and independent cohort requirements remain open.

## 2026-12-28 · Day 1

Verified UCI download, pinned CSV checksum and exercised atomic replacement. Python 3.12 locally passed Ruff and 7 tests with 44 of 45 statements covered. Real intake returned 3,150 rows and 300 repeats. See issue #1. GitHub Actions is tracked on the PR.

## Accelerated benchmark · December 28, 2026

Reproduced Day 1. Verified 2,785 core groups, 18 conflicting groups and zero cross-partition matches. Ran 40 validation comparisons, six tuning trials, 500 bootstrap draws and one calibrated demo. Local suite passed 27 tests at 97.63% package coverage. Exercised dashboard and localhost API. Holdout sealed.

Local SQLite MLflow registered version 1. Repeated registration, bundle contents and override rejection passed. Expanded suite passed 28 tests with 96.85% package coverage.

## December 28 · issue 4 review

Reproduced 28 tests and demo AP .74836. Compared calibrated LightGBM on the same 568 validation groups, verified parity on 640 rows, rehearsed MLflow rollback and ran 40 tests with 96.58% package coverage. Checked local DVC reproduction, a blocked Prefect cohort and simulated drift. Release blocked by dependency findings and independent review.

## Offline freeze and isolation

Verified 40 tests at 96.58% before edits. Recorded rank audit and protocol 3 in 6930a7f. Matched source, split and both model digests. Scored the reserved cohort once and archived aggregate results. No live promotion. Split the shared image into independent API and dashboard builds. The first Alpine scan reported four high package entries with fixes. Added package upgrade and retained both dependency and OS gates.

## 2026-12-28 · Runtime and review controls

Reproduced 42 tests at 96.58%. At 9343bbd, 64 tests passed at 96.12%, with one Starlette adapter deprecation. Raised the package threshold to 95%. Chromium exercised synthetic input, score changes, explanations, downloads, malformed CSV rejection and batch parity at desktop and mobile widths. A Prefect fixture reached human review only. No historical scoring was repeated. See the security audit for the seven-environment matrix. Follow-up hardening includes a Grafana OS rebuild, pinned monitoring inputs and protected container smoke checks.

## Security rebuild and recovery exercises

Baseline reproduced with telemetry disabled (64 tests, 96.12%). Both CI events passed at 0efc75e and Prometheus cleared its image scan. The other unresolved environments remain release blockers. Added a disposable outage exercise, Grafana query verification, alert fixtures and guarded API rollout logic. See [deployment](deployment.md) before configuring anything. A local Prefect rehearsal with synthetic records blocked 199 and routed 200 to human review. No retraining or deployment occurred. The consumed holdout and artifact history are unchanged.

## Evidence preservation and prospective study planning

Reproduced the 91-test baseline. Added frozen manifest checks, an isolated registry review journal, monitoring restart probes and a [prospective sample-size analysis](external-validation.md). A local rehearsal verified eight frozen inputs and restored champion version 1 after a sandbox transition to version 2. The three external alternatives lacked evidence of comparable independent outcomes. The 200-record intake floor remains a review filter. See PR 5 for revision-specific CI and recovery results.

## 2026-12-29 · Day 2 · Assurance coverage

Reviewed 3bae5c5 on PR #5. [Push](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52364146742) and [PR](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52364153640) CI each passed 111 tests and verified eight frozen files, sandbox alias restoration and fresh scrapes after restarts. The PR runner measured 14.39 seconds for Prometheus and 14.44 seconds for Grafana. These single-run timings include waiting for a scrape.

Reproduced the baseline locally. The seven Assurance artifacts still showed three failing roles. Added strict audit collection, comparisons to the lock files and independent Docker ID capture. [Audit procedure](security-audit.md) explains replay and trust boundaries. No training, historical scoring, alias change outside rehearsal or deployment.

### Docker identity correction

The first live [Assurance check](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52445592280) rejected the API image despite a clean vulnerability scan. BuildKit's index digest matched Docker's top-level ID, while Trivy reported the Linux configuration digest. Compare the [OCI image configuration](https://github.com/opencontainers/image-spec/blob/main/config.md) from the same exported tar with both reports. Reject mismatched layer order, ambiguous platform selection and unexpected configuration digests. Seven archive fixtures cover both supported naming layouts and rejection paths.

## Serving identity and test adapter

At 0b0f263 the rollout checked the revision, model label, threshold and a synthetic score. Those values cannot uniquely identify an artifact. Added a startup snapshot digest and required the frozen linear model pin for both deployment directions. Test cases cover a changed file across a restart and two rejected probe responses. The serving artifact and historical evidence are unchanged.

Installed httpx2, httpcore2 and truststore only in development. The 21 previous API and rollout tests passed with this adapter. All 24 focused tests now pass with Starlette deprecations treated as errors. Keep the existing httpx dependency for independent asynchronous tests. No hosting was enabled.

## 2026-12-30 · Day 3 · Model availability

Reviewed PR #5 at 23def61. Both functional runs passed and Assurance still blocked development, dashboard and Grafana. The package registries and Grafana plugin catalog offered no newer compatible release during review. The model and closed study remain unchanged.

Added a readiness gauge, Grafana panel, missing-target and model alerts, and same-instance readiness checks during recovery. Protected synthetic API fixtures cover missing files, malformed JSON schema and digest rejection. The local Prometheus 3.17.0 rule suite passed. A separate promtool replay of the exact Grafana and timestamp queries returned a healthy sample only when both worker signals were present and one. These exercises use controlled data with no live alert routing.

### OpenTelemetry follow-up

The first Day 3 inventories revealed seven medium entries in the standalone Prometheus server and 23 additional ones across Grafana and its signed plugin. Verified all three upstream trace exporter module versions in the Go proxy. Updated the source build and added checks against the compiled binary. Require fresh runner evidence before concluding remediation.

## 2026-12-31 · Day 4 · Checking the monitors

Reviewed PR #5 at 578bc21. Both functional runs passed. [Assurance](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/52677807645) cleared the rebuilt Prometheus image. Development, dashboard and Grafana remained blocked. PyPI still listed LightGBM 4.7.0 and Pillow 13.0.0 with no fixed version for the flagged advisories. The Grafana release and signed plugin catalogs still returned 13.4.1 and 13.3.2. Keep #6 open.

Added a read-only host check and required explicit outage observations in the disposable Compose drill. A synthetic promtool fixture reproduced a stale ready gauge alongside a fresh up sample. The query rejects this pair and accepts a later synchronized scrape. All 26 focused checks passed locally. Use the PR runs for actual container evidence. No changes to models, evaluation or deployment.

## 2027-01-01 · Day 5 · Notification delivery and study controls

Starting at 5915a27, reproduced 161 tests and verified all eight frozen files. Reconciled seven inventories, checked the signed plugin and package catalogs and retained the existing release gates. The new [security review](security-remediation.md) covers upstream dependencies and unresolved risks.

Added 21 tests for alert delivery, rollout verification and study reservations. The local suite passed with 182 tests. Browser navigation covered all 12 pages, malformed CSV rejection and a synthetic download round trip. The [protected benchmark](performance-report.md) completed 624 requests without errors. In a disposable copy DVC reproduced the exact split manifest and skipped unchanged ingest and validate stages on repeat. Evidently reproduced the training-only control and shifted report byte for byte. No evaluation or challenger training was run. Check PR #5 for real container delivery timings before claiming end-to-end recovery. Next address approved external routing, cohort evidence and upstream package remediation.

Prefect timed out during initial temporary server startup. Retried with the isolated tool environment first on PATH, loopback excluded from proxies and a 120-second startup allowance. The 199-row synthetic cohort was blocked and 200 rows went to review only.

### 1 January 2027 · Restore and independent checks

Reviewed 25ed1b6, seven inventories and the open register. PyPI still listed LightGBM 4.7.0 and Pillow 13.0.0 without fixed versions for their advisories. Grafana 13.4.1 and its signed plugin 13.3.2 remained current in the checked catalogs. No scanner exceptions or dependency substitutions.

The isolated API restore passed through a new process and verified scoring parity. SQLite receipts survived a receiver restart. A conflicting replay was rejected. The customer study precheck used synthetic fixtures only. Existing reservations without total enrollment must remain archived. Chromium keyboard checks found missing focus styling and hover-only counts. Added focus outlines and text alternatives. All eight frozen hashes matched. Next require independent backup storage and notification routing before hosted exercises. Issues #4 and #6 remain open.

### 1 January 2027 · Portfolio boundary

The 21 commits after main combined research, monitoring, demo code and security decisions. Prior iterations tested operational failures without producing a self-contained demonstration. At 605146f the earlier CI passed, but the seven-role inventory still blocked three roles. Selected a separate educational browser artifact with read-only build permissions. No changes to the archived evaluation, service model, research dependencies or release authority.

The API-only build passed 1,003 synthetic comparisons and five rejection cases. Chromium opened the local file at 1440 and 390 pixels, rendered nine terms, switched risk classes, rejected an invalid value and reset with no unexpected requests. See PR #5 for workflow conclusions. The test scope audit explains why 96.15% package coverage cannot describe the whole project.
