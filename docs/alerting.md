# Watchdog notification drill

The [host check](observability.md#checking-the-monitors-from-the-host) can detect an unavailable collector. The [CI recovery drill](../scripts/recovery.py) now exercises the notification path while the collector itself is stopped. The standard-library [receiver](../scripts/alerts.py) listens on an ephemeral loopback port only during this drill. It has no customer payloads, credentials or external destinations. A plain watchdog command remains read-only and sends nothing.

Run the disposable delivery tests from the repository root in the development environment.

```sh
python -m pytest -q tests/test_alerts.py tests/test_receiver.py tests/test_watchdog.py tests/test_recovery.py
```

## What must happen

1. CI stops the API, Prometheus and Grafana separately in the guarded Compose project. Each observed outage must match the expected failure pattern. Newly failed probes share one firing notification. The same snapshot is submitted twice to check duplicate suppression.
2. The receiver returns HTTP 204 after committing a valid event to SQLite. This acknowledges delivery only. No human acknowledgement is implied. Replaying the same ID and body is safe. A conflicting body returns 409.
3. The sender makes up to three attempts on transport errors, 429 or server errors. Backoff intervals are 100 and 200 milliseconds. A rejected message or exhausted retries fail the drill. The pending event remains available for retry on the next update in the same process. The service still gets a restart attempt in a finally block.
4. CI checks authenticated recovery and a complete healthy snapshot before sending a resolved notification. Exactly six unique acknowledgements must be recorded with no remaining failures. Logs report detection through receipt from the stop request, including any wait for a scrape.

A failed delivery calls for checking receiver availability and the HTTP response code before assuming a service is healthy. Repeat the isolated test with a fresh receiver. For failures in the monitored stack follow the [incident guide](incident-response.md).

## Limits and proposed service objectives

These immediate events exercise host checks. Prometheus alert rules have separate timing and synthetic rule tests. A stopped Prometheus cannot route alerts through Alertmanager. A hosted installation still needs remote supervision, durable incident state, authenticated routing and a tested on-call destination. The local receiver is single-publisher, limited to 128 IDs per session and uses a temporary receipt file by default. Never expose it publicly.

For a future continuously supervised service, propose 99.9% successful scheduled readiness checks over 30 days, counting missing checks as failures. At one check every 15 seconds, the budget is 172 missed or unsuccessful checks out of 172,800. Track delivery separately as acknowledged unique transitions divided by attempted unique transitions, with no transitions reported as unavailable. Investigate every missing acknowledgement. The CI drill cannot establish either long-term indicator.


## Restart and replay

The receiver runs in its own child process. It commits with SQLite synchronous mode FULL before acknowledging each event. The sender reads committed receipts through a separate read-only connection. If a write fails, the receiver responds with HTTP 503 and the existing retry policy applies.

For the restart rehearsal, run `python -m pytest -q tests/test_receiver.py`. It passes an explicit database path in a private temporary directory, stops the receiver, starts a fresh process on the same database and replays an acknowledged firing event. The stored ID accepts identical bytes once, rejects a conflicting replay and retains the subsequent resolution. Keep one database per publisher session. The publisher stays alive and reconnects to the newly assigned port. Its in-memory pending queue cannot survive a publisher crash. No system service, cross-host redundancy or production retention is implied.
