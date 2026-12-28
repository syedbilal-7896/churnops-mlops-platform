# Open risks

1. Release blocker. No independent time cohort or confirmed capture timestamps. The historical holdout has been consumed. Require a fresh dated cohort.
2. Release blocker. Public serving needs gateway limits, protected metrics, hosting authorization, image and dependency scans and rollback drills. The local API throttle is process-wide.
3. High. Local registry only. No automatic promotion. Rebuilding locally replaces the demo. Retain the last verified Git version.
4. Medium. Replace deprecated Starlette httpx test adapter when compatible. Retain static typing checks.
5. Medium. Simulated drift only. No longitudinal labels, retraining scheduler or hosted Grafana. No DVC remote. The immutable small UCI source currently uses pinned digest plus split manifest.

## Release gate

pip-audit flagged LightGBM 4.7.0 (CVE-2026-92786) and Pillow 13.0.0 (CVE-2026-137940) with no fix versions listed in the local scan. Keep artifacts trusted, reject external models and avoid public deployment pending remediation and repeat scans.

CI assurance on 4533da0 found 53 high Debian package findings across 16 distinct vulnerability IDs, no critical image findings and two Python advisories in the development lock. No fixed versions were listed. See issue #6. The first Grafana probe hit a startup connection reset, so readiness now retries transient transport errors and checks database status.
