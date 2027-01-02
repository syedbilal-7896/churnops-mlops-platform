# Open risks

1. Release blocker. No independent time cohort or confirmed capture timestamps. The historical holdout has been consumed. Require a fresh dated cohort.
2. Release blocker. Public serving needs gateway limits, protected metrics, hosting authorization, image and dependency scans and rollback drills. The local API throttle is process-wide.
3. High. Local registry only. No automatic promotion. Rebuilding locally replaces the demo. Retain the last verified Git version.
4. Test client migration completed. Keep httpx2 in the development lock for Starlette TestClient and retain httpx for the asynchronous transport and benchmark. Verify both paths on dependency updates.
5. Medium. Simulated drift only. No longitudinal labels, retraining scheduler or hosted Grafana. No DVC remote. The immutable small UCI source currently uses pinned digest plus split manifest.

## Release gate

pip-audit flagged LightGBM 4.7.0 (CVE-2026-92786) and Pillow 13.0.0 (CVE-2026-137940) with no fix versions listed in the local scan. Keep artifacts trusted, reject external models and avoid public deployment pending remediation and repeat scans.

CI assurance on 4533da0 found 53 high Debian package findings across 16 distinct vulnerability IDs, no critical image findings and two Python advisories in the development lock. No fixed versions were listed. See issue #6. The first Grafana probe hit a startup connection reset, so readiness now retries transient transport errors and checks database status.

## Runtime separation · issue 6

The API lock contains neither LightGBM nor Pillow. The dashboard still requires Pillow via Streamlit. Matplotlib also requires Pillow in development. A different classifier would invalidate the frozen study and would not repair the original benchmark. Keep the research lock visible to scanners. No dashboard or training dependencies may enter the API image.

At cce644b Alpine package updates cleared the four high API entries. The API and dashboard inherited pip 25.0.1 with available fixes, so both builds now install pip 26.3.1. The dashboard Debian inventory retained 53 high package findings with no listed fix. Do not deploy any service until integrated assurance passes. See issue #6 for current job links.

The pip upgrade removed the six direct installer findings but exposed three more in the bundled pkg_resources implementation (setuptools 70.3.0). Both runtime builds now remove the entire installer after installation and dependency checks. Runtime upgrades must rebuild the image. Verify removal and rescan the final filesystems.

## Active status · supersedes earlier image counts

See [post-rebuild evidence](security-audit.md). Outstanding items are the Python advisories, Go dependencies in the Grafana Prometheus plugin, independent cohort evidence and hosted verification. Avoid serving unreviewed artifacts. The historical study is closed.
