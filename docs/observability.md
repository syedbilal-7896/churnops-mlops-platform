# Local inference monitoring

This optional Compose overlay expects a recent Docker Compose v2 with environment-backed secrets. From the project root, prepare the base stack inputs. Export nonempty CHURNOPS_API_KEY and GRAFANA_ADMIN_PASSWORD in the current shell using a secret manager. Keep these values out of Git and logs.

```sh
docker compose -f compose.yaml -f monitoring/compose.yaml up --build -d
docker compose -f compose.yaml -f monitoring/compose.yaml exec prometheus promtool check config /etc/prometheus/prometheus.yml
```

Check Prometheus at http://127.0.0.1:9090/targets for a successful scrape. Sign in to http://127.0.0.1:3000 as admin and open **ChurnOps · Inference**. Send synthetic requests from the API guide across multiple 15-second scrapes. Expect empty rate charts without traffic. Scores count individual customers, responses count requests and histogram quantiles are estimates. Dashboard-local predictions bypass the API. No persistent storage or external notification routing is configured.

If ScrapeFailed fires, check service health and the shared key. A successful scrape does not guarantee a loaded model. For RepeatedInferenceErrors inspect readiness, version and request IDs, then restore the previously verified artifact and restart the API. Thresholds in monitoring/alerts.yml are initial examples. Review Prometheus Alerts locally. Validate readiness and a synthetic prediction before resuming service.

Stop with `docker compose -f compose.yaml -f monitoring/compose.yaml down`. Static tests check file and credential wiring only. Validate the stack and review image security updates before any deployment.

## Controlled Evidently experiment

Run after make data in an isolated Python 3.12 environment. Evidently 0.7.23 failed to import with pandas 3.1.2 during verification. Keep its pandas 2.3.3 pin separate from the main app.

```sh
python3.12 -m venv /tmp/churnops-drift
/tmp/churnops-drift/bin/python -m pip install -r monitoring/requirements.txt
EVIDENTLY_DO_NOT_TRACK=1 PYTHONPATH=src /tmp/churnops-drift/bin/python monitoring/drift.py
```

The script compares the same 1,909 training records against an unchanged control and a synthetic 50% increase in call seconds, rounded and capped at the training maximum. The normalized Wasserstein distance was zero for the control and 0.4263 for the intervention. Only the latter crossed the illustrative 0.1 threshold. See reports/drift.json. This checks detector wiring on a constructed shift. It establishes neither live drift nor model degradation and cannot authorize promotion or retraining.

## Recovery verification

The disposable Compose project churnops_ci runs [promtool test cases](../monitoring/rules.test.yml) with controlled samples for scrape failure, delayed firing, repeated errors and resolution. [The CI-only exercise](../scripts/recovery.py) requires an initial successful scrape, stops just the worker, observes a zero, restarts it in a finally block and requires a new successful scrape. The API smoke test runs again afterwards. The drill checks availability transitions. The short outage need not last long enough to fire a real alert. No notification receiver or public service is involved.

The Prometheus Dockerfile builds the two web interfaces, prometheus and promtool from source. Allow extra time, disk and memory on the first build. Start the API and Streamlit alone with make docker-up for a lighter local demonstration. Use docker compose with both files and --build to refresh the overlay.

The CI recovery exercise also submits an authenticated instant query through the provisioned Grafana data source. One healthy series must return after recovery. Grafana is restricted to the bundled Prometheus integration for this project. Changing the plugin set requires a new build, full inventory and functional verification.

After worker recovery, CI stops and starts Prometheus and then Grafana separately. Each stop must produce the expected watchdog signal. A finally block attempts to start the stopped service even if diagnosis fails. After **each** restart the probe requires a healthy API scrape timestamp newer than completion of the restart command, a healthy Grafana database and a successful authenticated query. This prevents the previous scrape from satisfying the check during replay. The runner and containers must share a clock. Each command has a 45-second timeout. The probe retries startup connection errors for up to 75 seconds plus the final bounded HTTP calls. A failed query or timeout fails CI before further restarts. Logs include elapsed time from restart request through verification, which includes waiting for the next 15-second scrape. This measures recovery on one disposable stack and does not establish a hosted availability guarantee.

## Distinguishing service and model failures

The authenticated metrics endpoint exports one unlabelled `churnops_model_ready` gauge per worker. It uses the same loaded model as /ready, so no customer request is needed. A worker keeps its startup snapshot until restart. The gauge says nothing about accuracy, permission to promote or the current contents of the disk.

| Prometheus observation | Alert after one continuous minute | First action |
|---|---|---|
| API target has no up series | ScrapeTargetMissing | Confirm the api:8000 target and job name in the loaded configuration |
| up is zero | ScrapeFailed | Check network, worker and scrape credentials |
| up is one but readiness is absent or differs from one | ModelNotReady | Check /ready, then inspect worker version, artifact and telemetry contract |
| Both values are one for the same worker | None of the above | Verify the protected scoring canary before routing |

The Grafana readiness chart leaves gaps for missing samples. The recovery query joins both signals on job and instance. A different worker cannot establish recovery. Keep the static target selector aligned with Compose if the address changes. [Prometheus absent](https://prometheus.io/docs/prometheus/latest/querying/functions/#absent) takes effect after a series disappears from the query. Staleness, scrape cadence and rule evaluation add delay. These rules require a running Prometheus server. The host check below can detect a stopped collector. External monitoring and notification delivery are still outstanding.

Run `promtool test rules rules.test.yml` from monitoring/ using the matching tool version. The [rule fixtures](rules.test.yml) use [synthetic time series](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/) including a stale target, a worker with an unavailable model and an unrelated healthy worker.

## Checking the monitors from the host

Run `python scripts/watchdog.py` from the project root on the Compose host after the first healthy scrape. This [one-shot probe](../scripts/watchdog.py) uses Python's standard library. It needs neither the Docker socket nor an API key. It issues fixed loopback GET requests with a three-second socket timeout and a 16 KiB body limit. It prints five booleans and exits 0 only when all pass. Use an outer deadline when scheduling it. No scheduler or notification channel is installed.

| Failed fields during a controlled stop | What still works | First check |
|---|---|---|
| api, model, scrape | Both monitors | API process and port 8000 |
| prometheus, scrape | API, model and Grafana database | Collector startup and port 9090 |
| grafana | API, model and collector | Grafana process and database |
| scrape alone | All direct probes | Target, scrape key, sample ages and model gauge |

The API probes check /health and /ready. The Grafana check requires database status ok. The collector check uses [Prometheus readiness](https://prometheus.io/docs/prometheus/latest/management_api/). The independent query requires one healthy api:8000 series with both signals from the same scrape. It reads the [sample timestamp](https://prometheus.io/docs/prometheus/latest/querying/functions/#timestamp) from the query value and accepts ages from zero through 45 seconds, three scrape intervals. Keep clocks synchronized. Missing fields, stale values, partial results or multiple series fail the check.

The table describes isolated faults on one machine. A successful database check cannot prove Grafana can query Prometheus. CI separately tests that authenticated path after recovery. The host check cannot report a failure of its own host. See the [incident procedure](incident-response.md) for follow-up.
