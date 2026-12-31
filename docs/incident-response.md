# Local incident response and recovery

1. Stop routing on failed readiness, unexplained scoring changes, suspected exposure or a failed release. Use `docker compose stop api dashboard` locally. Record time, image digest, model version, status and request IDs. Exclude headers, bodies and raw cohort files.
2. Compare process health with readiness. On a model failure compare `sha256sum artifacts/model.json` against the approved revision and inspect the mounted path. Restore from a trusted checkout. Never lower digest checks or accept an uploaded replacement.
3. On latency or 429 spikes compare batch size, quota, worker RSS and request histograms with the local benchmark. On a score shift stop automated decisions and compare schema, missing values, timing and tariff mix. Drift alone cannot justify retraining. Require mature labels and a prospective review.
4. For a failed promotion verify the saved previous alias and artifact hash. The rehearsal restores the prior version even on verification failure. A live registry requires separate approval. For an advisory isolate the affected image, rotate exposed credentials, rebuild, scan, and keep issue 6 open until verified.

## Disaster recovery drill

Preserve a read-only copy of the last approved source, image digests, locks, model JSON, split manifest and local registry database with its artifact directory. Stop writers before copying SQLite. Keep secrets separate and restore only to a clean isolated host. The current sandbox and telemetry storage are disposable. No backup service or recovery objective has been verified.

Use a separate worktree at the approved commit. Verify checksums, run intake and validation, then rebuild the local stack following the deployment guide. Restore prior image digests when available. Check /health, /ready and /version. With protected mode and the matching environment key run `python scripts/smoke.py`. Require successful synthetic single, batch and explanation parity plus rejection of unauthorized requests. Verify the Prometheus target and Grafana database after a scrape interval. If any step fails keep routing disabled. Document times, impact and corrective tests before reopening.

### ModelNotReady with a successful scrape

Stop routing to the affected instance. If /ready returns 503, check the configured path and approved digest without logging the key or the artifact. Restore the reviewed file and restart the worker. If /ready returns 200 but the gauge is missing, check the deployed API revision and Prometheus metric filtering. Confirm the same instance reports both up and churnops_model_ready equal to one, then verify /version and the protected scoring canary. A missing target instead calls for checking the scrape configuration before touching the model.

### Monitoring unavailable

Run the [host check](observability.md#checking-the-monitors-from-the-host) before restarting anything. Record its JSON, UTC time and deployed revision. If direct API checks succeed but monitoring fails, pause rollouts and check the affected service first. With the original Compose environment and secrets available, run `docker compose -f compose.yaml -f monitoring/compose.yaml ps -a`. Check the failed service's startup diagnostics privately. Once the cause is resolved, use the same Compose files with `start prometheus` or `start grafana` for an existing stopped container. Avoid restarting the worker to fix a monitoring failure.

Wait for a new scrape, rerun the host check and confirm a current value through Grafana. Complete the protected scoring smoke test before resuming rollouts. Escalate persistent or mixed failures. A missing host check needs independent investigation from another machine.
