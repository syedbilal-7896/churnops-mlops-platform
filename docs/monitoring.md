# Local diagnostics

Check /health for process liveness, /ready for model availability and /version for artifact identification. Inspect /metrics using the configured key. Compare changes in churnops_requests_total by route and status to churnops_latency_seconds buckets. A process restart resets counters. Do not infer demand from local tests.

If readiness fails, stop routing, inspect artifact path and CHURNOPS_SHA256 against the approved digest, restore a verified bundle and restart. For 429s check shared quota and batch sizes. For a score shift isolate schema changes and population mix first. Pause automated decisions and wait for mature labels before judging accuracy. The dashboard drift example is simulated. The optional local collector is tested with Compose. No external alert delivery or hosted monitoring is configured.
