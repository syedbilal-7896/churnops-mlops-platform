# Open risks

1. Release blocker. No independent time cohort or confirmed capture timestamps. Keep test sealed until model choice, data policy and digest are reviewed.
2. Release blocker. Public serving needs gateway limits, protected metrics, hosting authorization, image and dependency scans and rollback drills. The local API throttle is process-wide.
3. High. Local registry only. No automatic promotion. Rebuilding locally replaces the demo. Retain the last verified Git version.
4. Medium. Replace deprecated Starlette httpx test adapter when compatible. Add static typing checks.
5. Medium. Simulated drift only. No longitudinal labels, retraining scheduler or live Grafana. No DVC remote. The immutable small UCI source currently uses pinned digest plus split manifest.

## Release gate

pip-audit flagged LightGBM 4.7.0 (CVE-2026-92786) and Pillow 13.0.0 (CVE-2026-137940) with no fix versions listed in the local scan. Keep artifacts trusted, reject external models and avoid public deployment pending remediation and repeat scans.
