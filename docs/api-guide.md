# Local prediction API

Run from the repository root with the environment activated and a valid
`artifacts/model.json` available. For localhost development only, run

```bash
python -m uvicorn churnops.api:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open [Swagger](http://127.0.0.1:8000/docs) for the input schema. Each field
is a strict integer within the reference snapshot bounds. Unknown fields,
missing values, strings and booleans fail validation. The service expects
nine-month aggregates. Do not send customer identifiers.

## Example requests with a synthetic subscriber

```bash
url=http://127.0.0.1:8000
row='{"call_failure":1,"complains":0,"subscription_length":15,"charge_amount":2,"seconds_of_use":500,"frequency_of_use":35,"frequency_of_sms":20,"distinct_called_numbers":7,"tariff_plan":1}'
curl -fsS "$url/health"
curl -fsS "$url/ready"
curl -fsS "$url/version"
curl -fsS "$url/predict" --json "$row"
curl -fsS "$url/explain" --json "$row"
curl -fsS "$url/predict/batch" --json "[$row,$row]"
curl -fsS "$url/metrics"
```

Predictions return the model version, probability, threshold and risk.
High risk includes equality with the cutoff. Batch accepts 1–100 records
and preserves order. Each explanation adds an intercept and nine contributions
in log-odds space. Each term equals the raw feature times its fitted coefficient.
The logistic function of their sum including the intercept gives the probability.
These terms depend on the input coding. They have no causal interpretation.

## Configuration and troubleshooting

- Set CHURNOPS_MODEL to select another trusted JSON file and CHURNOPS_SHA256
  to pin its digest from an independent release record. Restart after changes.
  The loader checks feature order, coefficient count, numerical bounds,
  threshold and version. A missing or incompatible artifact leaves /health
  live while /ready, /version and inference return 503.
- CHURNOPS_THRESHOLD overrides the artifact cutoff in the open interval (0, 1).
  Changing this requires separate policy evaluation.
- Set a nonempty CHURNOPS_API_KEY to protect inference and metrics.
  Clients then send X-API-Key. A missing or wrong key returns 401.
  Authentication is disabled by default for local examples.
- CHURNOPS_RPM sets the process-wide rolling minute budget for inference
  requests (default 120). A batch consumes one request. A full window
  returns 429. This is a local throttle, shared by every caller.
- Invalid payloads return 422. Use the X-Request-ID response header for
  correlation. The churnops.api logger records route, status, duration
  and request ID without raw features. The Prometheus endpoint exposes
  request totals, latency and prediction histograms per process.
- Before any public exposure require TLS, a request body limit, managed
  secrets, restricted documentation and monitoring access, and a shared
  gateway with per-client quotas. Keep this local service behind that gateway.
