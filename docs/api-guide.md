# Local prediction API

Run from the repository root with the environment activated and a valid
`artifacts/model.json` available. For localhost development only, run

```bash
python -m uvicorn churnops.api:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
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
- Invalid fields return 422. Use the X-Request-ID response header for
  correlation. The churnops.api logger records route, status, duration
  and request ID without raw features. The Prometheus endpoint exposes
  request totals, latency and prediction histograms per process.
- Before any public exposure require TLS, an edge request limit, managed
  secrets, restricted documentation and monitoring access, and a shared
  gateway with per-client quotas. Keep this local service behind that gateway.

## Hardening and operational limits

The API schema version is 0.2.0. `GET /version` reports API version,
model version and effective threshold. Existing prediction routes retain
their original field names. Freeze the artifact digest separately for
reproducibility. The process reads the model once at startup.

For a protected local rehearsal, export these variables through your
secret manager before starting Uvicorn.

| Setting | Required value |
| --- | --- |
| CHURNOPS_MODE | `protected` |
| CHURNOPS_API_KEY | Random high-entropy API key of at least 32 characters |
| CHURNOPS_SHA256 | Approved SHA-256 of the artifact from release metadata |
| CHURNOPS_THRESHOLD | Unset |

Protected startup rejects missing credentials, missing digest or a threshold
override. A wrong digest leaves readiness down. Protected mode disables
interactive docs and the OpenAPI schema. Use the key for inference and
metrics. Never put it in a query string. Health, readiness, version and the
service index remain public. Explicitly pass the environment into the server
process. Compose forwards the mode and key to the API. The image pins the expected digest. Keep local mode on loopback only.

The middleware limits POST requests to 65,536 bytes. It checks declared
length and counts received bytes before JSON decoding, including chunked
requests. Oversized payloads return 413. This is separate from the 100-row
batch cap. Responses include a generated request ID, cache prevention and
MIME sniffing protection. Quota exhaustion includes Retry-After in seconds.
Only requests that reach the inference guard count toward this budget.
No forwarded address influences authorization or quota. Run Uvicorn with
`--no-proxy-headers` and disable access logging. Configure the
`churnops.api` logger at INFO to capture JSON request metadata. Keep
proxy logs free of credentials, request bodies and query strings.

Do not expose this worker directly to the Internet. A trusted edge should
enforce TLS, connection timeouts and rate limits on all requests before
parsing, including malformed and unauthenticated payloads. Use external
secret rotation and a private network for metrics. The worker provides
neither distributed quotas nor per-client identities.

See the [local performance study](performance-report.md) for reproducible
synthetic requests and measurement limitations.

### Serving identity

`GET /version` includes `artifact_sha256`, the SHA-256 of the exact JSON bytes parsed at worker startup. An on-disk replacement does not change the loaded snapshot. Restart workers after a reviewed update and verify the expected digest on every instance. A local threshold override changes the decision policy without changing those bytes, so check the threshold separately. Protected mode forbids overrides. A checksum is not a signature.
