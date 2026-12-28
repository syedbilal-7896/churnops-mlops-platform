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
